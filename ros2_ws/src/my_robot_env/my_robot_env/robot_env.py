from __future__ import annotations

import math
import os
import time
from typing import Optional, Tuple

import gymnasium as gym
import numpy as np
import rclpy
from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import Twist, Pose, Point, Quaternion
from gazebo_msgs.srv import SetEntityState, SpawnEntity, DeleteEntity
from nav_msgs.msg import Odometry
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from gymnasium import spaces


def yaw_from_q(x, y, z, w):
    siny_cosp = 2.0 * (w * z + x * y)
    cosy_cosp = 1.0 - 2.0 * (y * y + z * z)
    return math.atan2(siny_cosp, cosy_cosp)


class RosNode(Node):

    def __init__(self) -> None:
        super().__init__('my_robot_env')
        self.scan: Optional[LaserScan] = None
        self.odom: Optional[Odometry] = None

        self.cmd_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.create_subscription(LaserScan, '/scan', self._scan_cb, 10)
        self.create_subscription(Odometry, '/odom', self._odom_cb, 10)
        self.state_srvs = [
            self.create_client(SetEntityState, '/gazebo/set_entity_state'),
            self.create_client(SetEntityState, '/set_entity_state'),
        ]
        self.del_cli = self.create_client(DeleteEntity, '/delete_entity')
        self.spawn_cli = self.create_client(SpawnEntity, '/spawn_entity')
        self.model_path = os.path.join(
            get_package_share_directory('turtlebot3_gazebo'),
            'models', 'turtlebot3_burger', 'model.sdf',
        )
        self._warned = False

    def _scan_cb(self, msg: LaserScan) -> None:
        self.scan = msg

    def _odom_cb(self, msg: Odometry) -> None:
        self.odom = msg

    def publish_cmd(self, lin, ang):
        msg = Twist()
        msg.linear.x = float(lin)
        msg.angular.z = float(ang)
        self.cmd_pub.publish(msg)

    def stop(self):
        self.publish_cmd(0.0, 0.0)

    def wait_for_sensors(self, timeout_sec=10.0):
        t_end = time.time() + timeout_sec
        while time.time() < t_end:
            rclpy.spin_once(self, timeout_sec=0.1)
            if self.scan is not None and self.odom is not None:
                return True
        return False

    def set_robot_pose(self, x, y, yaw):
        self.stop()
        if self._set_state(x, y, yaw):
            return
        if self._respawn(x, y, yaw):
            time.sleep(0.5)
            return
        if not self._warned:
            self.get_logger().warn('reset failed')
            self._warned = True

    def _make_pose(self, x, y, yaw):
        return Pose(
            position=Point(x=x, y=y, z=0.01),
            orientation=Quaternion(x=0.0, y=0.0, z=math.sin(yaw / 2.0), w=math.cos(yaw / 2.0)),
        )

    def _set_state(self, x, y, yaw):
        for srv in self.state_srvs:
            if not srv.wait_for_service(timeout_sec=0.2):
                continue
            req = SetEntityState.Request()
            req.state.name = 'burger'
            req.state.reference_frame = 'world'
            req.state.pose = self._make_pose(x, y, yaw)
            fut = srv.call_async(req)
            rclpy.spin_until_future_complete(self, fut, timeout_sec=2.0)
            return fut.result() is not None
        return False

    def _respawn(self, x, y, yaw):
        if self.del_cli.wait_for_service(timeout_sec=0.5):
            req = DeleteEntity.Request()
            req.name = 'burger'
            fut = self.del_cli.call_async(req)
            rclpy.spin_until_future_complete(self, fut, timeout_sec=2.0)

        if not self.spawn_cli.wait_for_service(timeout_sec=2.0):
            return False

        with open(self.model_path, 'r', encoding='utf-8') as f:
            sdf_xml = f.read()
        req = SpawnEntity.Request()
        req.name = 'burger'
        req.xml = sdf_xml
        req.initial_pose = self._make_pose(x, y, yaw)
        fut = self.spawn_cli.call_async(req)
        rclpy.spin_until_future_complete(self, fut, timeout_sec=5.0)
        if fut.result() is None:
            return False
        return bool(fut.result().success)


class TurtleBotNavEnv(gym.Env):

    metadata = {'render_modes': []}

    def __init__(
        self,
        max_episode_steps=500,
        goal_tolerance=0.25,
        step_duration_sec=0.1,
        arena_half_size=2.0,
    ):
        super().__init__()
        self.max_episode_steps = max_episode_steps
        self.goal_tolerance = goal_tolerance
        self.step_duration_sec = step_duration_sec
        self.arena_half_size = arena_half_size

        self.lidar_bins = 20
        self.action_space = spaces.Box(
            low=np.array([-0.22, -2.0], dtype=np.float32),
            high=np.array([0.22, 2.0], dtype=np.float32),
            dtype=np.float32,
        )
        obs_n = self.lidar_bins + 4
        self.observation_space = spaces.Box(
            low=-np.inf,
            high=np.inf,
            shape=(obs_n,),
            dtype=np.float32,
        )

        if not rclpy.ok():
            rclpy.init()
        self.ros = RosNode()

        self.goal = np.zeros(2, dtype=np.float32)
        self.prev_action = np.zeros(2, dtype=np.float32)
        self.steps = 0
        self.prev_dist = 0.0

    def _get_pose(self):
        assert self.ros.odom is not None
        p = self.ros.odom.pose.pose.position
        q = self.ros.odom.pose.pose.orientation
        yaw = yaw_from_q(q.x, q.y, q.z, q.w)
        return p.x, p.y, yaw

    def _process_lidar(self):
        assert self.ros.scan is not None
        raw = np.array(self.ros.scan.ranges, dtype=np.float32)
        raw = np.nan_to_num(raw, nan=self.ros.scan.range_max, posinf=self.ros.scan.range_max)
        raw = np.clip(raw, 0.0, self.ros.scan.range_max)

        bin_sz = max(1, len(raw) // self.lidar_bins)
        out = []
        for i in range(self.lidar_bins):
            seg = raw[i * bin_sz:(i + 1) * bin_sz]
            out.append(float(np.min(seg)) if len(seg) else self.ros.scan.range_max)
        return np.array(out, dtype=np.float32)

    def _observation(self):
        x, y, _ = self._get_pose()
        dx = self.goal[0] - x
        dy = self.goal[1] - y
        lid = self._process_lidar()
        return np.concatenate([
            lid,
            np.array([dx, dy, self.prev_action[0], self.prev_action[1]], dtype=np.float32),
        ])

    def _dist_to_goal(self):
        x, y, _ = self._get_pose()
        return float(np.linalg.norm(self.goal - np.array([x, y], dtype=np.float32)))

    def _sample_goal(self):
        m = 0.5
        lim = self.arena_half_size - m
        while True:
            gx = np.random.uniform(-lim, lim)
            gy = np.random.uniform(-lim, lim)
            if math.hypot(gx, gy) > 0.8:
                return np.array([gx, gy], dtype=np.float32)

    def reset(self, *, seed: Optional[int] = None, options: Optional[dict] = None):
        super().reset(seed=seed)
        if seed is not None:
            np.random.seed(seed)

        if not self.ros.wait_for_sensors(timeout_sec=15.0):
            raise RuntimeError('/scan or /odom timeout')

        sx = np.random.uniform(-1.0, 1.0)
        sy = np.random.uniform(-1.0, 1.0)
        syaw = np.random.uniform(-math.pi, math.pi)
        self.ros.set_robot_pose(sx, sy, syaw)

        for _ in range(5):
            rclpy.spin_once(self.ros, timeout_sec=0.1)

        self.goal = self._sample_goal()
        self.steps = 0
        self.prev_action = np.zeros(2, dtype=np.float32)
        self.prev_dist = self._dist_to_goal()

        obs = self._observation()
        info = {'goal': self.goal.copy()}
        return obs, info

    def step(self, action):
        action = np.clip(action, self.action_space.low, self.action_space.high)
        self.prev_action = action.astype(np.float32)
        self.ros.publish_cmd(float(action[0]), float(action[1]))

        t_stop = time.time() + self.step_duration_sec
        while time.time() < t_stop:
            rclpy.spin_once(self.ros, timeout_sec=0.01)

        self.steps += 1
        obs = self._observation()
        dist = self._dist_to_goal()
        lid_min = float(np.min(self._process_lidar()))

        rew = (self.prev_dist - dist) * 2.0
        rew -= 0.01
        rew -= 0.05 * float(np.linalg.norm(action))

        done = False
        trunc = False

        if dist < self.goal_tolerance:
            rew += 10.0
            done = True

        if lid_min < 0.18:
            rew -= 5.0
            done = True

        if self.steps >= self.max_episode_steps:
            trunc = True

        self.prev_dist = dist
        info = {'distance': dist, 'min_lidar': lid_min}
        return obs, rew, done, trunc, info

    def close(self):
        try:
            if rclpy.ok():
                self.ros.stop()
                self.ros.destroy_node()
                rclpy.shutdown()
        except Exception:
            pass

import argparse
import time
from pathlib import Path
from typing import Sequence

import numpy as np
import rclpy
from geometry_msgs.msg import PoseStamped
from rclpy.node import Node
from stable_baselines3 import SAC
from std_msgs.msg import ColorRGBA
from visualization_msgs.msg import Marker

from my_robot_env.robot_env import TurtleBotNavEnv


class GoalViz(Node):

    def __init__(self):
        super().__init__('eval_goal_viz')
        self.pub_goal = self.create_publisher(PoseStamped, '/rl_goal', 10)
        self.pub_mk = self.create_publisher(Marker, '/rl_goal_marker', 10)

    def show(self, tgt: Sequence[float]):
        ts = self.get_clock().now().to_msg()

        ps = PoseStamped()
        ps.header.stamp = ts
        ps.header.frame_id = 'odom'
        ps.pose.position.x = float(tgt[0])
        ps.pose.position.y = float(tgt[1])
        ps.pose.position.z = 0.05
        ps.pose.orientation.w = 1.0
        self.pub_goal.publish(ps)

        mk = Marker()
        mk.header = ps.header
        mk.ns = 'rl_goal'
        mk.id = 0
        mk.type = Marker.SPHERE
        mk.action = Marker.ADD
        mk.pose = ps.pose
        mk.scale.x = 0.25
        mk.scale.y = 0.25
        mk.scale.z = 0.25
        mk.color = ColorRGBA(r=0.1, g=1.0, b=0.1, a=0.9)
        self.pub_mk.publish(mk)

        for _ in range(3):
            rclpy.spin_once(self, timeout_sec=0.05)


def find_model(p):
    opts = []
    raw = Path(p)
    if raw.suffix == '.zip':
        opts.append(raw)
    else:
        opts.append(raw.with_suffix('.zip'))

    opts.extend([
        Path('/workspace/models/sac_turtlebot.zip'),
        Path('/workspace/ros2_ws/models/sac_turtlebot.zip'),
    ])

    cps = sorted(Path('/workspace/models/checkpoints').glob('sac_turtlebot_*.zip'))
    if cps:
        opts.append(cps[-1])

    seen = set()
    for fp in opts:
        if fp in seen:
            continue
        seen.add(fp)
        if fp.is_file():
            return fp

    raise FileNotFoundError('model not found')


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument('--model', type=str, default='/workspace/models/sac_turtlebot')
    p.add_argument('--episodes', type=int, default=5)
    return p.parse_args()


def end_state(done, trunc, info):
    d = float(info.get('distance', float('inf')))
    lid = float(info.get('min_lidar', float('inf')))
    if done and d < 0.25:
        return 'GOAL'
    if done and lid < 0.18:
        return 'COLLISION'
    if trunc:
        return 'TIMEOUT'
    return 'STOPPED'


def main():
    args = parse_args()
    mpath = find_model(args.model)
    print(mpath)

    env = TurtleBotNavEnv()
    viz = GoalViz()
    agent = SAC.load(str(mpath.with_suffix('')), env=env)

    n_ok = 0
    try:
        for i in range(args.episodes):
            obs, info = env.reset()
            tgt = info.get('goal')
            if tgt is not None:
                viz.show(tgt)

            rew_sum = 0.0
            n_steps = 0
            print(f'ep {i + 1}/{args.episodes} goal={np.round(tgt, 2) if tgt is not None else tgt}')

            done = False
            trunc = False
            info2 = {}

            while True:
                act, _ = agent.predict(obs, deterministic=True)
                obs, r, done, trunc, info2 = env.step(act)
                rew_sum += float(r)
                n_steps += 1

                if done or trunc:
                    break

            st = end_state(done, trunc, info2)
            if st == 'GOAL':
                n_ok += 1
            print(f'{st} steps={n_steps} reward={rew_sum:.2f} dist={info2.get("distance", "?")}')
            time.sleep(1.0)
    finally:
        viz.destroy_node()
        env.close()

    print(f'{n_ok}/{args.episodes}')


if __name__ == '__main__':
    main()

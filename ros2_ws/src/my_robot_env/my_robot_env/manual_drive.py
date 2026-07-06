import time

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node


class ManualDrive(Node):
    def __init__(self):
        super().__init__('manual_drive')
        self.vel_pub = self.create_publisher(Twist, '/cmd_vel', 10)

    def run(self):
        cmd = Twist()
        cmd.linear.x = 0.1
        t_done = time.time() + 3.0
        while time.time() < t_done:
            self.vel_pub.publish(cmd)
            rclpy.spin_once(self, timeout_sec=0.1)

        z = Twist()
        self.vel_pub.publish(z)


def main():
    rclpy.init()
    n = ManualDrive()
    try:
        n.run()
    finally:
        n.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

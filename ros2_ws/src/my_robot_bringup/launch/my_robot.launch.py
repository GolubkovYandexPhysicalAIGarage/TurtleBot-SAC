import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    pkg_dir = get_package_share_directory('my_robot_bringup')
    tb3_pkg = get_package_share_directory('turtlebot3_gazebo')

    w = os.path.join(pkg_dir, 'worlds', 'rl_world.world')
    use_sim_time = LaunchConfiguration('use_sim_time')
    gui = LaunchConfiguration('gui')

    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='true'),
        DeclareLaunchArgument('gui', default_value='false'),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(tb3_pkg, 'launch', 'turtlebot3_world.launch.py')
            ),
            launch_arguments={
                'world': w,
                'use_sim_time': use_sim_time,
                'gui': gui,
            }.items(),
        ),
    ])

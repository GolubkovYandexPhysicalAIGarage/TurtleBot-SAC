import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch.actions import IncludeLaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    pkg_dir = get_package_share_directory('my_robot_bringup')
    tb3_pkg = get_package_share_directory('turtlebot3_gazebo')

    world_file = os.path.join(pkg_dir, 'worlds', 'rl_world.world')
    burger_sdf = os.path.join(
        tb3_pkg, 'models', 'turtlebot3_burger', 'model.sdf'
    )

    use_sim_time = LaunchConfiguration('use_sim_time')

    gz = ExecuteProcess(
        cmd=[
            'gzserver',
            '-s', 'libgazebo_ros_init.so',
            '-s', 'libgazebo_ros_factory.so',
            '-s', 'libgazebo_ros_state.so',
            world_file,
        ],
        output='screen',
    )

    rsp = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(tb3_pkg, 'launch', 'robot_state_publisher.launch.py')
        ),
        launch_arguments={'use_sim_time': use_sim_time}.items(),
    )

    spawn = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=[
            '-entity', 'burger',
            '-file', burger_sdf,
            '-x', '-2.0', '-y', '-0.5', '-z', '0.01',
        ],
        output='screen',
    )

    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='true'),
        gz,
        rsp,
        TimerAction(period=5.0, actions=[spawn]),
    ])

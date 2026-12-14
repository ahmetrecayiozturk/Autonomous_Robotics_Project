"""Run the fixed competition arena."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    world = Path(get_package_share_directory('pushing_simulation')) / 'worlds/competition.sdf'
    return LaunchDescription([
        DeclareLaunchArgument('gui', default_value='false'),
        ExecuteProcess(
            cmd=['gz', 'sim', '-s', '-r', '--headless-rendering', '--seed', '412', '-v', '3', str(world)],
            output='screen',
        ),
        ExecuteProcess(
            cmd=['gz', 'sim', '-g', '-v', '3', str(world)],
            condition=IfCondition(LaunchConfiguration('gui')),
            output='screen',
        ),
    ])

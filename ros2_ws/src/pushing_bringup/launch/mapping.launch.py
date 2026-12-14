"""Run the simulator, online SLAM Toolbox, and optionally RViz."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    bringup = Path(get_package_share_directory('pushing_bringup'))
    navigation = Path(get_package_share_directory('pushing_navigation'))
    slam = Path(get_package_share_directory('slam_toolbox'))
    return LaunchDescription([
        DeclareLaunchArgument('gui', default_value='false'),
        DeclareLaunchArgument('rviz', default_value='false'),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(bringup / 'launch/simulation.launch.py')),
            launch_arguments={'gui': LaunchConfiguration('gui')}.items(),
        ),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(slam / 'launch/online_async_launch.py')),
            launch_arguments={
                'slam_params_file': str(navigation / 'config/slam.yaml'),
                'use_sim_time': 'true',
            }.items(),
        ),
        Node(
            package='rviz2', executable='rviz2', name='pushing_mapping_view',
            arguments=['-d', str(navigation / 'rviz/competition.rviz')],
            parameters=[{'use_sim_time': True}],
            condition=IfCondition(LaunchConfiguration('rviz')),
            output='screen',
        ),
    ])

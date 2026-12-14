"""Run Nav2 and AMCL against the saved competition map."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

MANAGED_NODES = [
    ('nav2_map_server', 'map_server', 'map_server'),
    ('nav2_amcl', 'amcl', 'amcl'),
    ('nav2_planner', 'planner_server', 'planner_server'),
    ('nav2_controller', 'controller_server', 'controller_server'),
    ('nav2_behaviors', 'behavior_server', 'behavior_server'),
    ('nav2_bt_navigator', 'bt_navigator', 'bt_navigator'),
]


def generate_launch_description():
    bringup = Path(get_package_share_directory('pushing_bringup'))
    navigation = Path(get_package_share_directory('pushing_navigation'))
    params = LaunchConfiguration('params_file')
    map_file = LaunchConfiguration('map')
    entries = [
        DeclareLaunchArgument('gui', default_value='false'),
        DeclareLaunchArgument('rviz', default_value='false'),
        DeclareLaunchArgument('vision', default_value='false'),
        DeclareLaunchArgument('command_topic', default_value='/cmd_vel'),
        DeclareLaunchArgument('map', default_value=str(navigation / 'maps/competition.yaml')),
        DeclareLaunchArgument('params_file', default_value=str(navigation / 'config/nav2.yaml')),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(bringup / 'launch/simulation.launch.py')),
            launch_arguments={'gui': LaunchConfiguration('gui')}.items(),
        ),
    ]
    for package, executable, name in MANAGED_NODES:
        overrides = {'yaml_filename': map_file} if name == 'map_server' else {}
        entries.append(Node(package=package, executable=executable, name=name,
                            parameters=[params, overrides],
                            remappings=[('cmd_vel', LaunchConfiguration('command_topic'))], output='screen'))
    entries.extend([
        Node(package='pushing_perception', executable='cube_vision',
             condition=IfCondition(LaunchConfiguration('vision')),
             parameters=[{'use_sim_time': True}], output='screen'),
        Node(
            package='nav2_lifecycle_manager', executable='lifecycle_manager',
            name='lifecycle_manager_navigation', output='screen',
            parameters=[{'use_sim_time': True, 'autostart': True,
                         'node_names': [name for _, _, name in MANAGED_NODES]}],
        ),
        Node(
            package='rviz2', executable='rviz2', name='pushing_navigation_view',
            arguments=['-d', str(navigation / 'rviz/competition.rviz')],
            parameters=[{'use_sim_time': True}],
            condition=IfCondition(LaunchConfiguration('rviz')),
            output='screen',
        ),
    ])
    return LaunchDescription(entries)

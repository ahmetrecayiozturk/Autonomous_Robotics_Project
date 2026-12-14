"""Spawn the official robot and bridge its Gazebo interfaces."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, IncludeLaunchDescription, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    simulation = Path(get_package_share_directory('pushing_simulation'))
    model = Path(get_package_share_directory('pushing_description')) / 'urdf/pusher.urdf.xacro'
    sim_time = {'use_sim_time': True}
    description = ParameterValue(Command(['xacro ', str(model)]), value_type=str)
    spawn = Node(
        package='ros_gz_sim', executable='create', name='spawn_pusher', output='screen',
        arguments=['-world', 'competition', '-topic', 'robot_description', '-name', 'pusher',
                   '-x', '-2.4', '-y', '-1.4', '-z', '0.001', '-Y', '0.0'],
    )

    def check_spawn(event, _context):
        if event.returncode != 0:
            return [EmitEvent(event=Shutdown(reason=f'Robot spawn failed with code {event.returncode}'))]
        return []

    return LaunchDescription([
        DeclareLaunchArgument('gui', default_value='false'),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(simulation / 'launch/arena.launch.py')),
            launch_arguments={'gui': LaunchConfiguration('gui')}.items(),
        ),
        Node(
            package='robot_state_publisher', executable='robot_state_publisher', output='screen',
            parameters=[sim_time, {'robot_description': description}],
        ),
        Node(
            package='ros_gz_bridge', executable='parameter_bridge', name='simulation_bridge', output='screen',
            parameters=[sim_time, {'config_file': str(simulation / 'config/bridge.yaml')}],
        ),
        Node(package='pushing_simulation', executable='velocity_guard', output='screen', parameters=[sim_time]),
        RegisterEventHandler(OnProcessExit(target_action=spawn, on_exit=check_spawn)),
        spawn,
    ])

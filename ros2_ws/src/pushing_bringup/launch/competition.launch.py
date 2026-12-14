"""Launch the official layout, isolated drive arbitration, vision and mission."""

from pathlib import Path
import tempfile

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction, RegisterEventHandler
from launch.event_handlers import OnShutdown
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
import yaml


def setup(context):
    nav = Path(get_package_share_directory('pushing_navigation'))
    bringup = Path(get_package_share_directory('pushing_bringup'))
    config = yaml.safe_load((nav / 'config/nav2.yaml').read_text())
    config['bt_navigator']['ros__parameters']['default_nav_to_pose_bt_xml'] = str(
        nav / 'config/push_navigate.xml')
    controller = config['controller_server']['ros__parameters']
    controller['goal_checker'].update(xy_goal_tolerance=.052, yaw_goal_tolerance=.085)
    controller['goal_checker_plugins'] = ['goal_checker', 'position_goal_checker']
    controller['position_goal_checker'] = {
        'plugin': 'nav2_controller::PositionGoalChecker', 'xy_goal_tolerance': .050, 'stateful': True,
    }
    for scope in ('global', 'local'):
        name = f'{scope}_costmap'
        params = config[name][name]['ros__parameters']
        params['filters'] = ['cube_keepout']
        params['cube_keepout'] = {
            'plugin': 'nav2_costmap_2d::KeepoutFilter',
            'enabled': True,
            'filter_info_topic': f'/pushing/{scope}_cube_filter',
            'transform_tolerance': .3,
        }
    with tempfile.NamedTemporaryFile(mode='w', prefix='pushing-nav-', suffix='.yaml', delete=False) as output:
        yaml.safe_dump(config, output, sort_keys=False)
        path = Path(output.name)

    def clean(_context):
        path.unlink(missing_ok=True)

    return [
        RegisterEventHandler(OnShutdown(on_shutdown=[OpaqueFunction(function=clean)])),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(bringup / 'launch/navigation.launch.py')),
            launch_arguments={'gui': LaunchConfiguration('gui'), 'rviz': LaunchConfiguration('rviz'),
                              'vision': 'true', 'params_file': str(path),
                              'command_topic': '/pushing/nav_cmd'}.items(),
        ),
        Node(package='pushing_mission', executable='command_mux', output='screen',
             parameters=[{'use_sim_time': True}]),
        Node(package='pushing_mission', executable='cube_mission', output='screen',
             parameters=[{'use_sim_time': True,
                          'approach_tree': str(nav / 'config/push_approach.xml'),
                          'order': ParameterValue(LaunchConfiguration('order'), value_type=str),
                          'time_limit': ParameterValue(LaunchConfiguration('time_limit'), value_type=float)}]),
    ]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('gui', default_value='false'),
        DeclareLaunchArgument('rviz', default_value='false'),
        DeclareLaunchArgument('order', default_value='green,red,blue'),
        DeclareLaunchArgument('time_limit', default_value='480.0'),
        OpaqueFunction(function=setup),
    ])

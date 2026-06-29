"""Gazebo Sim launch helpers — macOS needs separate server (-s) and GUI (-g) processes."""

import os
import platform
import shutil

from launch.actions import (
    DeclareLaunchArgument,
    ExecuteProcess,
    IncludeLaunchDescription,
    SetEnvironmentVariable,
    TimerAction,
)
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from ament_index_python.packages import get_package_share_directory

IS_MACOS = platform.system() == 'Darwin'


def _gz_executable():
    path = shutil.which('gz')
    if path and path.lower().endswith('.bat'):
        return path[:-4]
    return path or 'gz'


def gz_sim_include(world, gz_version, on_exit_shutdown='true'):
    """Include ros_gz_sim launch; server-only on macOS."""
    gz_args = ['-s -r -v4 ', world] if IS_MACOS else ['-r -v4 ', world]
    return IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            os.path.join(
                get_package_share_directory('ros_gz_sim'),
                'launch',
                'gz_sim.launch.py',
            )
        ]),
        launch_arguments={
            'gz_version': gz_version,
            'gz_args': gz_args,
            'on_exit_shutdown': on_exit_shutdown,
        }.items(),
    )


def gz_gui_process(gz_version):
    """Separate Gazebo GUI process required on macOS."""
    if not IS_MACOS:
        return None
    return ExecuteProcess(
        cmd=['ruby', _gz_executable(), 'sim', '-g', '--force-version', gz_version],
        name='gazebo_gui',
        output='screen',
        condition=IfCondition(LaunchConfiguration('gz_gui')),
    )


def gz_gui_arg():
    return DeclareLaunchArgument(
        'gz_gui',
        default_value='true' if IS_MACOS else 'false',
        description='Launch Gazebo GUI (macOS runs server and GUI separately)',
    )


def delay_for_gazebo(action, extra_delay=0.0):
    """Give the Gazebo server time to start before spawning the robot."""
    if not IS_MACOS:
        return action
    return TimerAction(period=8.0 + extra_delay, actions=[action])


def gz_ros2_control_env_actions():
    """Ensure Gazebo can find the gz_ros2_control system plugin."""
    actions = []
    try:
        from ament_index_python.packages import get_package_prefix
        prefix = get_package_prefix('gz_ros2_control')
        lib_dir = os.path.join(prefix, 'lib')
        ext = 'dylib' if IS_MACOS else 'so'
        plugin = os.path.join(lib_dir, f'libgz_ros2_control-system.{ext}')
        if os.path.exists(plugin):
            existing = os.environ.get('GZ_SIM_SYSTEM_PLUGIN_PATH', '')
            new_path = lib_dir + (':' + existing if existing else '')
            actions.append(SetEnvironmentVariable('GZ_SIM_SYSTEM_PLUGIN_PATH', new_path))
    except Exception:
        pass
    return actions


def gz_ros2_control_plugin_filename():
    return (
        'libgz_ros2_control-system.dylib'
        if IS_MACOS
        else 'libgz_ros2_control-system.so'
    )


def process_robot_xacro(urdf_path):
    """Process mobRob.urdf.xacro with platform-specific Gazebo plugin mapping."""
    import xacro
    return xacro.process_file(
        urdf_path,
        mappings={'gz_ros2_control_plugin_filename': gz_ros2_control_plugin_filename()},
    ).toxml()

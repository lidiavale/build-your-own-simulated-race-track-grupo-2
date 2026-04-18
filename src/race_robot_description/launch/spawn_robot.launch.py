# Copyright 2024 Grupo 2
# Licensed under the Apache License, Version 2.0

"""Launch file to spawn the race robot into Gazebo Sim."""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    pkg_dir = get_package_share_directory('race_robot_description')
    xacro_file = os.path.join(pkg_dir, 'urdf', 'race_robot.urdf.xacro')

    # Process xacro to URDF
    robot_description = ParameterValue(
        Command(['xacro ', xacro_file]), value_type=str
    )

    # Robot spawn position (on the track, west side, heading east)
    x_pos = DeclareLaunchArgument('x', default_value='-4.5')
    y_pos = DeclareLaunchArgument('y', default_value='4.5')
    z_pos = DeclareLaunchArgument('z', default_value='0.1')
    yaw = DeclareLaunchArgument('yaw', default_value='0.0')

    # Robot State Publisher
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{
            'robot_description': robot_description,
            'use_sim_time': True,
        }],
        output='screen',
    )

    # Spawn the robot in Gazebo Sim
    spawn_robot = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=[
            '-name', 'race_robot',
            '-topic', 'robot_description',
            '-x', LaunchConfiguration('x'),
            '-y', LaunchConfiguration('y'),
            '-z', LaunchConfiguration('z'),
            '-Y', LaunchConfiguration('yaw'),
        ],
        output='screen',
    )

    return LaunchDescription([
        x_pos,
        y_pos,
        z_pos,
        yaw,
        robot_state_publisher,
        spawn_robot,
    ])

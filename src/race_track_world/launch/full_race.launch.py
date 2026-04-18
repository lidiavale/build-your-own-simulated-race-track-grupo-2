# Copyright 2024 Grupo 2
# Licensed under the Apache License, Version 2.0

"""
Full race launch file.

Launches:
  1. Gazebo Sim with the race track world
  2. The race robot (spawn + robot_state_publisher)
  3. gz-bridge to forward /scan, /cmd_vel, /odom to ROS2
  4. The wall_follower autonomous navigation node
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    IncludeLaunchDescription,
    SetEnvironmentVariable,
    TimerAction,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description():
    # Package directories
    pkg_track = get_package_share_directory('race_track_world')
    pkg_robot = get_package_share_directory('race_robot_description')
    pkg_ros_gz_sim = get_package_share_directory('ros_gz_sim')

    world_file = os.path.join(pkg_track, 'worlds', 'race_track.sdf')

    # 1. Launch Gazebo Sim with the race track world
    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_ros_gz_sim, 'launch', 'gz_sim.launch.py')
        ),
        launch_arguments={
            'gz_args': f'-r {world_file}',
        }.items(),
    )

    # 2. Spawn the robot (delayed to let Gazebo start)
    spawn_robot = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_robot, 'launch', 'spawn_robot.launch.py')
        ),
        launch_arguments={
            'x': '-4.5',
            'y': '4.5',
            'z': '0.1',
            'yaw': '0.0',
        }.items(),
    )

    spawn_robot_delayed = TimerAction(
        period=4.0,
        actions=[spawn_robot],
    )

    # 3. gz-bridge: forward topics between Gazebo and ROS2
    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan',
            '/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist',
            '/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry',
        ],
        parameters=[{'use_sim_time': True}],
        output='screen',
    )

    bridge_delayed = TimerAction(
        period=5.0,
        actions=[bridge],
    )

    # 4. Wall follower node (delayed to let robot spawn)
    wall_follower = Node(
        package='race_robot_nav',
        executable='wall_follower',
        name='wall_follower',
        parameters=[{
            'use_sim_time': True,
            'desired_wall_distance': 1.0,
            'max_linear_speed': 0.5,
            'max_angular_speed': 1.5,
            'front_obstacle_distance': 1.2,
            'kp': 2.0,
        }],
        output='screen',
    )

    wall_follower_delayed = TimerAction(
        period=8.0,
        actions=[wall_follower],
    )

    # 5. RViz2 for visualization (replaces Gazebo GUI since we run server-only)
    rviz_config = os.path.join(pkg_track, 'rviz', 'race_track.rviz')
    rviz = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', rviz_config],
        parameters=[{'use_sim_time': True}],
        output='screen',
    )

    rviz_delayed = TimerAction(
        period=6.0,
        actions=[rviz],
    )

    return LaunchDescription([
        SetEnvironmentVariable('DISPLAY', ':1'),
        SetEnvironmentVariable('GZ_SIM_RESOURCE_PATH', pkg_track),
        gz_sim,
        spawn_robot_delayed,
        bridge_delayed,
        rviz_delayed,
        wall_follower_delayed,
    ])

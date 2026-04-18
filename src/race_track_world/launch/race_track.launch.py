# Copyright 2024 Grupo 2
# Licensed under the Apache License, Version 2.0

"""Launch Gazebo Sim with the race track world."""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.actions import SetEnvironmentVariable


def generate_launch_description():
    pkg_dir = get_package_share_directory('race_track_world')
    world_file = os.path.join(pkg_dir, 'worlds', 'race_track.sdf')

    # Find gz_sim launch file
    pkg_ros_gz_sim = get_package_share_directory('ros_gz_sim')

    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_ros_gz_sim, 'launch', 'gz_sim.launch.py')
        ),
        launch_arguments={
            'gz_args': f'-r {world_file}',
        }.items(),
    )

    return LaunchDescription([
        SetEnvironmentVariable('GZ_SIM_RESOURCE_PATH', pkg_dir),
        gz_sim,
    ])

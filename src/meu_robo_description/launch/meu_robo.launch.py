import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

def generate_launch_description():

    pkg_description = get_package_share_directory('meu_robo_description')

    xacro_file = os.path.join(pkg_description, 'urdf', 'meu_robo.urdf.xacro')
    rviz_config_file = os.path.join(pkg_description, 'rviz', 'urdf.rviz')

    # Usando ParameterValue para forçar o robot_description como string (necessário no Jazzy)
    robot_description_content = ParameterValue(Command(['xacro ', xacro_file]), value_type=str)

    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{
            'robot_description': robot_description_content
        }]
    )

    robot_controller_node = Node(
        package='meu_robo_description',
        executable='robot_controller.py',
        output='screen'
    )

    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', rviz_config_file],
        output='screen'
    )

    return LaunchDescription([
        robot_state_publisher_node,
        robot_controller_node,
        rviz_node
    ])

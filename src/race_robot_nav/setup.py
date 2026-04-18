from setuptools import find_packages, setup

package_name = 'race_robot_nav'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Grupo 2',
    maintainer_email='grupo2@example.com',
    description='Autonomous wall-following navigation for the race robot',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'wall_follower = race_robot_nav.wall_follower:main',
        ],
    },
)

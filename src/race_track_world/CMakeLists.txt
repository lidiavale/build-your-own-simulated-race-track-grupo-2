cmake_minimum_required(VERSION 3.8)
project(race_track_world)

find_package(ament_cmake REQUIRED)

# Install world files
install(DIRECTORY
  worlds
  launch
  rviz
  DESTINATION share/${PROJECT_NAME}/
)

ament_package()

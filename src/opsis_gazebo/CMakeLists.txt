cmake_minimum_required(VERSION 3.8)
project(opsis_gazebo)

find_package(ament_cmake REQUIRED)

# Install files in the given directories
install(DIRECTORY config launch models rviz
  DESTINATION share/${PROJECT_NAME})

ament_package()
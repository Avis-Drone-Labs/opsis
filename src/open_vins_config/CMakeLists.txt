cmake_minimum_required(VERSION 3.8)
project(open_vins_config)

# find dependencies
find_package(ament_cmake REQUIRED)

# Install files in the given directories
install(DIRECTORY simulation
  DESTINATION share/${PROJECT_NAME})

ament_package()

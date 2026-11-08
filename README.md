# Project Opsis

This project...

## Development Setup

> [!WARNING]
> For Nvidia GPUs, the `compose.yml` must be edited, uncommenting the "NVIDIA" section and commenting out the "AMD OR INTEL" section.
> Please avoid pushing this updated file!

To initialise all sub-repositories our project uses, run the following:

```bash
git submodule update --init --recursive
```

Docker is used for development, using the official ROS2 Jazzy Docker container as a base. 
Our custom container is pre-built and hosted on GitHub, so you don't need to built it yourself! When running Docker
Compose, it pulls this image onto your laptop if it's not already downloaded.
To install docker within WSL/Ubuntu (and Nvidia drivers, if required) run the helper script (only once):

```bash
./scripts/install-docker.sh
```

To start the container (in the background) and pull the Docker image if necessary, run the following:

```bash
docker compose up -d
```

You can now connect a terminal inside the Docker container, allowing you to run commands and programs such as Ardupilot.
Typically, you will have multiple terminals connected to the container. To do so, in each terminal run:

```bash
docker compose exec ros2 /bin/bash
```

Stopping the container is done with `docker compose exec down`. Changes made from within the container's `~/ros2_ws/` 
and its subdirectories will be saved to your computer; changes elsewhere will _not_. You can now connect VS Code to the 
container using the dev-containers extension. If the team build and push a new Docker container, you can update your
copy by running `docker compose down && docker compose update`.

## Compiling our Packages

> [!NOTE]
> Don't forget to re-source your environment with `source install/setup.bash` every time you recompile something!

The `Micro-XRCE-DDS-Gen` Java package is required by Ardupilot, but it must be compiled separately by Gradle.
You only need to do this once! To do so, connect into the Docker container and run:

```bash
pushd ~/ros2_ws/src/ardupilot_dev_stack/Micro-XRCE-DDS-Gen && \
./gradlew assemble && \
popd
```

To compile all source code, including our own code other dependencies, you will need to run the commands below.
You will get very familiar with these commands! The `--symlink-install` option _may_ mean you don't have to re-build
a package is you edit it, but it's not always reliable!

```bash
cd ~/ros2_ws && \
colcon build --symlink-install && \
source install/setup.bash
```

Usually, you will only edit one or two specific packages. To quickly recompile _only_ those packages you can pass
`colcon build` a list of packages (of any length). To do this, run the following, replacing `PACKAGE_1` and `PACKAGE_2`
with the names of the desired packages:

```bash
cd ~/ros2_ws && \
colcon build --symlink-install --packages-select PACKAGE_1 PACKAGE_2 && \
source install/setup.bash
```

## Ardupilot Simulation

Ardupilot and Gazebo can be used to simulate the drone. To run a generic example execute:

```bash
ros2 launch ardupilot_gz_bringup iris_maze.launch.py
```

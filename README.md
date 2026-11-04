# Project Opsis

This project...

## Development Setup

> [!WARNING]
> For Nvidia GPUs, the `compose.yml` be must edited, uncommenting the "NVIDIA" section and commenting out the "AMD OR INTEL" section

Docker is used for development, using the official ROS2 Docker container as a base. To install docker within WSL/Ubuntu (and Nvidia drivers, if required) run the helper script:

```bash
./scripts/install-docker.sh
```

The container must be built before it can be used, but it only needs to be built once. To do so, run:

```bash
docker compose build
```

To start the container (in the background) and connect a terminal to it, run the following:

```bash
docker compose up -d # starts the container
docker compose exec ros2 /bin/bash # launches a terminal inside it
```

Stopping the container is done with `docker compose exec down`. Changes made from within the container's `~/ros2_ws/` and its subdirectories will be saved to your computer; changes elsewhere will _not_. You can now connect VS Code to the container using the dev-container extension.

To set up the development environment (including building all dependencies), from the project's root directory run the helper script:

```bash
./scripts/setup.sh
```

## Ardupilot Simulation

Ardupilot and Gazebo can be used to simulate the drone. To run a generic example execute:

```bash
ros2 launch ardupilot_gz_bringup iris_maze.launch.py
```

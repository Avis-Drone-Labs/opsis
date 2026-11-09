# Project Opsis

This project...

## Development Setup

> [!WARNING]
> For Nvidia GPUs, the `compose.yml` must be edited, uncommenting the code underneath the "NVIDIA" heading and commenting out the code under the "AMD OR INTEL" header.
> Please avoid pushing this updated file!

> [!NOTE]
> You will need to set up WSL (any distribution), Visual Studio Code and install its Dev Containers extension, and 
> [generate](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/generating-a-new-ssh-key-and-adding-it-to-the-ssh-agent)
> and [add](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/adding-a-new-ssh-key-to-your-github-account)
> SSH keys to your GitHub account so you clone our repository with `git clone git@github.com:Avis-Drone-Labs/opsis.git`

To initialise all sub-repositories our project uses, run the following:

```bash
git submodule update --init --recursive
```

Docker is used for development, using the official ROS2 Jazzy Docker container as a base. 
Our custom container is pre-built and hosted on GitHub, so you don't need to built it yourself! When running Docker
Compose, it pulls this image onto your laptop if it's not already downloaded.
To install docker within WSL/Ubuntu (and Nvidia drivers, if required) run the helper script (only once). You need to
restart WSL so you can be added to the `docker` group:

```bash
./scripts/install-docker.sh && \
wsl --shutdown
```

To be able to pull our Docker image, you must be logged in using the `docker` CLI tool. To do so, follow
[GitHub's Guide](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry#authenticating-with-a-personal-access-token-classic) 
to create a token and login.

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
and its subdirectories will be saved to your computer; changes elsewhere will _not_. If the team build and push a new 
Docker container, you can update your copy by running `docker compose pull` when your current container is stopped.

## Initial Compilation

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

## Compiling when Editing Code

> [!NOTE]
> Don't forget to re-source your environment with `source install/setup.bash` every time you recompile something!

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

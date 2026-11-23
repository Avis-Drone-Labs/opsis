# Project Opsis

This project...

## Development Setup

### Prerequisites

* **WSL (Windows Subsystem for Linux):** Install any Linux distribution. To enable Linux GUI applications, update WSL from a **Windows terminal** (not inside WSL):
  ```powershell
  wsl --update
  ```  
  ```powershell
  wsl --shutdown
  ```

* **IDE:** Install Visual Studio Code and the **Dev Containers** extension.
* **GitHub SSH Access:** [Generate an SSH key](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/generating-a-new-ssh-key-and-adding-it-to-the-ssh-agent) and [add it to your GitHub account](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/adding-a-new-ssh-key-to-your-github-account).

### 1. Clone the Repository

Clone the repository and initialize all required submodules:

```bash
git clone git@github.com:Avis-Drone-Labs/opsis.git
cd opsis
git submodule update --init --recursive
```

### 2. Configure GPU Support (NVIDIA Only)

> [!WARNING]
> If you use an **NVIDIA GPU**, edit `compose.yml` before starting the container: uncomment the lines under the `NVIDIA` heading and comment out the lines under the `AMD OR INTEL` heading. **Do not commit or push this modified file.**

### 3. Install and Authenticate Docker

Development uses a pre-built custom Docker container based on the official **ROS 2 Jazzy** image and hosted on GitHub Container Registry, therefore you do not need to build the image locally.

1. **Install Docker** (and NVIDIA drivers, if applicable) inside WSL/Ubuntu by running the setup script once, then restart WSL to apply `docker` group permissions:
   ```bash
   ./scripts/install-docker.sh
   ```
   To restart, from a **Windows Terminal** run:
   ```bash
   wsl --shutdown
   ```
2. **Authenticate with GitHub Container Registry** using the `docker` CLI so you can pull the image. Follow [GitHub's guide on authenticating with a Personal Access Token (classic)](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry#authenticating-with-a-personal-access-token-classic).

### 4. Manage the Development Container

* **Start the container** in the background (pulls the image automatically if not already downloaded):
  ```bash
  docker compose up -d
  ```
* **Connect a terminal** inside the container (run in each terminal window you want to attach). You will notice your terminal will be red:wq:
  ```bash
  docker compose exec ros2 /bin/bash
  ```
* **Stop the container:**
  ```bash
  docker compose down
  ```
* **Update the container image** when a new build is pushed (ensure the container is stopped first):
  ```bash
  docker compose pull
  ```

> [!NOTE]
> **File Persistence:** Only changes made inside `~/ros2_ws/` (and its subdirectories) are saved to your host machine. Changes made anywhere else inside the container will be lost when the container is recreated.

---

## Initial Compilation

1. **Build `Micro-XRCE-DDS-Gen` (One-Time Setup):**
   ArduPilot requires the `Micro-XRCE-DDS-Gen` Java package, which must be compiled separately with Gradle inside the container:
   ```bash
   pushd ~/ros2_ws/src/ardupilot_dev_stack/Micro-XRCE-DDS-Gen && \
   ./gradlew assemble && \
   popd
   ```

2. **Build the ROS 2 Workspace:**
   Compile all project source code and dependencies:
   ```bash
   cd ~/ros2_ws && \
   colcon build --symlink-install && \
   source install/setup.bash
   ```
   > [!TIP]
   > While `--symlink-install` often lets you edit files without rebuilding, it is not always reliable—re-run `colcon build` if your changes do not take effect.

---

## Compiling When Editing Code

To speed up builds when modifying only one or two packages, pass `--packages-select` with the target package names:

```bash
cd ~/ros2_ws && \
colcon build --symlink-install --packages-select PACKAGE_1 PACKAGE_2 && \
source install/setup.bash
```

> [!IMPORTANT]
> Always re-run `source install/setup.bash` in your active terminals after recompiling packages.

---

## ArduPilot Simulation

Run our drone (with stereo cameras) in a simulation using ArduPilot and Gazebo:

```bash
ros2 launch opsis_gazebo runway.launch.py
```

To test the view from a camera, start the GUI app, click the refresh icon, and select a camera topic:

```bash
ros2 run rqt_image_view rqt_image_view
```

To accept commands published to `/ap/v1/cmd_vel`, Ardupilot needs to be in guided mode and the drone armed. To do that:

```bash
ros2 service call /ap/v1/mode_switch ardupilot_msgs/srv/ModeSwitch "{mode: 4}"
ros2 service call /ap/v1/arm_motors ardupilot_msgs/srv/ArmMotors "{arm: true}"
ros2 service call /ap/v1/experimental/takeoff ardupilot_msgs/srv/Takeoff "{alt: 5.0}"
```

To "start" open_vins, start Gazebo/Ardupilot (as above), and then in a new terminal run:

```bash
ros2 launch ov_msckf subscribe.launch.py config_path:=/home/ros2user/ros2_ws/src/openvins_config/simulation/estimator_config.yaml
```
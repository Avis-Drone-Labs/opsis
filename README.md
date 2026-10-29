# Project Opsis

This project...

## Development Setup

Linux or WSL and [ROS2 Lyrical](https://docs.ros.org/en/lyrical/Get-Started/Installation.html) must be installed first.

To set up both a Python virtual environment and ROS2 workspace then source both run the following:

```bash
python3 -m venv .venv &&\
source .venv/bin/activate &&\
source /opt/ros/lyrical/setup.bash &&\
colcon build --symlink-install &&\
source install/setup.bash &&\
echo 'ROS2 workspace setup successfully!'
```

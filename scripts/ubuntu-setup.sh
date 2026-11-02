#! /bin/bash
source /opt/ros/jazzy/setup.bash

# install apt packages
sudo apt install -y \
    default-jre \
    wget \
    openjdk-17-jdk openjdk-17-jre \
    libfastcdr-dev \
    python3-pexpect

# setup Ardupilot and all of its dependencies
cd src/ardupilot_dev_stack/Micro-XRCE-DDS-Gen && \
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 && \
./gradlew assemble && \
echo "export PATH=\$PATH:$PWD/scripts" >> ~/.bashrc && \
source ~/.bashrc && \
cd ../ardupilot && \
./Tools/environment_install/install-prereqs-ubuntu.sh -y # this command "fails" on purpose
export GZ_VERSION=harmonic && \
sudo wget https://packages.osrfoundation.org/gazebo.gpg -O /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg && \
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] http://packages.osrfoundation.org/gazebo/ubuntu-stable $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/gazebo-stable.list > /dev/null && \
sudo apt update && \
sudo wget https://raw.githubusercontent.com/osrf/osrf-rosdep/master/gz/00-gazebo.list -O /etc/ros/rosdep/sources.list.d/00-gazebo.list && \
cd ../../.. && \
source /opt/ros/jazzy/setup.bash && \
rosdep update && \
rosdep install --from-paths src --ignore-src -y && \

# build everything and source
colcon build && \
source install/setup.bash
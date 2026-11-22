FROM ros:jazzy
LABEL org.opencontainers.image.source=https://github.com/Avis-Drone-Labs/opsis
LABEL org.opencontainers.image.description="Docker development environment for the opsis project"

ARG USERNAME=ros2user
ARG USER_UID=1000
ARG USER_GID=1000

# Delete user if it exists in container (e.g Ubuntu Noble: ubuntu)
RUN if id -u $USER_UID ; then userdel `id -un $USER_UID` ; fi

# Create the user and mount directory
RUN groupadd --gid $USER_GID $USERNAME \
    && useradd --uid $USER_UID --gid $USER_GID -m $USERNAME
RUN mkdir -p /home/$USERNAME/ros2_ws && chown -R $USER_UID:$USER_GID /home/$USERNAME/ros2_ws

# Add sudo support
RUN apt update && apt install -y sudo \
    && echo $USERNAME ALL=\(root\) NOPASSWD:ALL > /etc/sudoers.d/$USERNAME \
    && chmod 0440 /etc/sudoers.d/$USERNAME \
    && apt-get upgrade -y

# Install dependencies
RUN apt install -y \
    ros-jazzy-ament-cmake \
    ccls \
    python3-colcon-common-extensions \
    python3-pip \
    vim \
    clang \
    clang-format \
    clang-tidy \
    ros-jazzy-ros-gz \
    openjdk-17-jdk \
    openjdk-17-jre \
    libfastcdr-dev \
    python3-pexpect \
    wget \
    ros-dev-tools \
    libboost-all-dev \
    libceres-dev

# install various dependencies
RUN wget https://packages.osrfoundation.org/gazebo.gpg -O /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg
RUN echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] http://packages.osrfoundation.org/gazebo/ubuntu-stable $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/gazebo-stable.list > /dev/null
RUN apt update
RUN wget https://raw.githubusercontent.com/osrf/osrf-rosdep/master/gz/00-gazebo.list -O /etc/ros/rosdep/sources.list.d/00-gazebo.list

USER $USERNAME

# setup ~/.bashrc
RUN touch /home/$USERNAME/.bashrc
RUN echo \
    "\nsource /opt/ros/jazzy/setup.bash" \
    "\nsource ../venv-ardupilot/bin/activate" \
    "\nsource ./install/setup.bash" \
    "\nexport JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64" \
    "\nexport GZ_VERSION=harmonic" \
    "\nexport GZ_SIM_RESOURCE_PATH=/home/$USERNAME/ros2_ws/install/opsis_gazebo/share:/home/$USERNAME/ros2_ws/install/ardupilot_gazebo/share:/home/$USERNAME/ros2_ws/install/ardupilot_gz_description/share:\$GZ_SIM_RESOURCE_PATH" \
    "\nexport SDF_PATH=\$GZ_SIM_RESOURCE_PATH" \
    "\nexport PATH=\$PATH:/home/$USERNAME/ros2_ws/src/ardupilot_dev_stack/Micro-XRCE-DDS-Gen/scripts:/home/$USERNAME/ros2_ws/src/ardupilot_dev_stack/ardupilot/Tools/autotest" \
    "\nexport PS1='\e[0;31m\u@opsis-docker: \e[0;34m\w\e[m\$ '" \
    "\nexport USER=${USERNAME}" >> /home/$USERNAME/.bashrc

# install ros package dependencies
WORKDIR /home/$USERNAME/ros2_ws
COPY --parents src/ardupilot_dev_stack/*/package.xml ./src/ardupilot_dev_stack/
COPY --parents src/ardupilot_dev_stack/*/*/package.xml ./src/ardupilot_dev_stack/*/*/package.xml
COPY --parents src/ardupilot_dev_stack/*/*/*/*/package.xml ./src/ardupilot_dev_stack/*/*/*/*/package.xml
RUN rosdep update && \
    rosdep install --from-paths src --ignore-src -y

COPY src/ardupilot_dev_stack/ardupilot/Tools/ ./src/ardupilot_dev_stack/ardupilot/Tools/
RUN USER=$USERNAME src/ardupilot_dev_stack/ardupilot/Tools/environment_install/install-prereqs-ubuntu.sh -y

ENV SHELL=/bin/bash

# Set the default user
USER $USERNAME
CMD ["/bin/bash"]

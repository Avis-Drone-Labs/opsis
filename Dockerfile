FROM ros:jazzy

ARG USERNAME=ros2user
ARG USER_UID=$USER_UID
ARG USER_GID=$USER_UID
ARG USER=$USERNAME

# Delete user if it exists in container (e.g Ubuntu Noble: ubuntu)
RUN if id -u $USER_UID ; then userdel `id -un $USER_UID` ; fi

# Create the user and mount directory
RUN groupadd --gid $USER_GID $USERNAME \
    && useradd --uid $USER_UID --gid $USER_GID -m $USERNAME
RUN mkdir -p /home/$USERNAME/ros2_ws && chown -R $USER_UID:$USER_GID /home/$USERNAME/ros2_ws
RUN usermod -aG dialout $USERNAME

# Add sudo support
RUN apt-get -y update \
    && apt-get install -y sudo \
    && echo $USERNAME ALL=\(root\) NOPASSWD:ALL > /etc/sudoers.d/$USERNAME \
    && chmod 0440 /etc/sudoers.d/$USERNAME \
    && apt-get upgrade -y

# Install dependencies
RUN apt-get update && apt-get install -y \
    ros-jazzy-ament-cmake \
    ccls \
    python3-colcon-common-extensions \
    python3-pip \
    vim \
    clang \
    clang-format \
    clang-tidy \
    ros-jazzy-ros-gz \
    openjdk-17-jdk openjdk-17-jre \
    libfastcdr-dev \
    python3-pexpect \
    wget \
    ros-dev-tools \
    ros-jazzy-ament-cmake

# install various dependencies
RUN wget https://packages.osrfoundation.org/gazebo.gpg -O /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg
RUN echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] http://packages.osrfoundation.org/gazebo/ubuntu-stable $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/gazebo-stable.list > /dev/null
RUN apt update
RUN wget https://raw.githubusercontent.com/osrf/osrf-rosdep/master/gz/00-gazebo.list -O /etc/ros/rosdep/sources.list.d/00-gazebo.list

USER $USERNAME

# setup ~/.bashrc
RUN touch /home/$USERNAME/.bashrc
RUN echo "source /opt/ros/jazzy/setup.bash" >> /home/$USERNAME/.bashrc
RUN echo "source ./install/setup.bash" >> /home/$USERNAME/.bashrc
RUN echo "JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64" >> /home/$USERNAME/.bashrc
RUN echo "GZ_VERSION=harmonic" >> /home/$USERNAME/.bashrc
RUN echo "GZ_SIM_RESOURCE_PATH=$GZ_SIM_RESOURCE_PATH:~/ros2_ws/install/ardupilot_gazebo/share:~/ros2_ws/install/ardupilot_gz_description/share" >> /home/$USERNAME/.bashrc
RUN echo "SDF_PATH=$GZ_SIM_RESOURCE_PATH" >> /home/$USERNAME/.bashrc
RUN echo "/home/acp26fot/ros2_ws/src/ardupilot_dev_stack/Micro-XRCE-DDS-Gen/scripts" >> /home/$USERNAME/.bashrc

# install ros package dependencies
WORKDIR /home/$USERNAME/ros2_ws
COPY --parents src/ardupilot_dev_stack/*/package.xml ./src/ardupilot_dev_stack/
COPY --parents src/ardupilot_dev_stack/*/*/package.xml ./src/ardupilot_dev_stack/*/*/package.xml
COPY --parents src/ardupilot_dev_stack/*/*/*/*/package.xml ./src/ardupilot_dev_stack/*/*/*/*/package.xml
RUN rosdep update && \
    rosdep install --from-paths src --ignore-src -y

COPY src/ardupilot_dev_stack/ardupilot/Tools/ ./src/ardupilot_dev_stack/ardupilot/Tools/
RUN src/ardupilot_dev_stack/ardupilot/Tools/environment_install/install-prereqs-ubuntu.sh -y

# compile MICRO-XRCE-DDS-Gen
COPY --chown=$USERNAME src/ardupilot_dev_stack/Micro-XRCE-DDS-Gen/ ./src/ardupilot_dev_stack/Micro-XRCE-DDS-Gen/
RUN cd src/ardupilot_dev_stack/Micro-XRCE-DDS-Gen/ && \
    ./gradlew assemble -x submodulesUpdate

ENV SHELL /bin/bash

# Set the default user
USER $USERNAME
CMD ["/bin/bash"]

FROM ros:jazzy

ARG USERNAME=ros2user
ARG USER_UID=$USER_UID
ARG USER_GID=$USER_UID

# Delete user if it exists in container (e.g Ubuntu Noble: ubuntu)
RUN if id -u $USER_UID ; then userdel `id -un $USER_UID` ; fi

# Create the user and mount directory
RUN groupadd --gid $USER_GID $USERNAME \
    && useradd --uid $USER_UID --gid $USER_GID -m $USERNAME
RUN mkdir -p /home/$USERNAME/ros2_ws && chown -R $USER_UID:$USER_GID /home/$USERNAME/ros2_ws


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
    ros-dev-tools

RUN echo "source /opt/ros/jazzy/setup.bash" >> /home/$USERNAME/.bashrc
ENV SHELL /bin/bash

# Set the default user
USER $USERNAME
CMD ["/bin/bash"]

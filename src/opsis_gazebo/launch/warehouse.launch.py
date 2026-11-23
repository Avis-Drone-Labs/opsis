"""Launch an opsis iris quadcopter in Gazebo and Rviz."""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.actions import IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch.substitutions import PathJoinSubstitution

from launch_ros.actions import Node


def generate_launch_description():
    """Generate a launch description for a iris quadcopter."""
    pkg_project_gazebo = get_package_share_directory("ardupilot_gz_gazebo")
    pkg_ros_gz_sim = get_package_share_directory("ros_gz_sim")
    pkg_opsis_gazebo = get_package_share_directory("opsis_gazebo")

    # Iris.
    robot = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            [
                PathJoinSubstitution(
                    [
                        pkg_opsis_gazebo,
                        "launch",
                        "robots",
                        "iris_stereo.launch.py",
                    ]
                ),
            ]
        ),
        launch_arguments={
            "world_name": LaunchConfiguration("world_name"),
            "robot_name": LaunchConfiguration("robot_name"),
        }.items(),
        condition=IfCondition(LaunchConfiguration("spawn_robot")),
    )

    # Gazebo.
    gz_sim_server = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            f'{Path(pkg_ros_gz_sim) / "launch" / "gz_sim.launch.py"}'
        ),
        launch_arguments={
            "gz_args": "-v4 -s -r "
            + f'{Path(pkg_project_gazebo) / "worlds" / "warehouse.sdf"}'
        }.items(),
        condition=IfCondition(LaunchConfiguration("use_gz_sim_server")),
    )

    gz_sim_gui = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            f'{Path(pkg_ros_gz_sim) / "launch" / "gz_sim.launch.py"}'
        ),
        launch_arguments={"gz_args": "-v4 -g"}.items(),
        condition=IfCondition(LaunchConfiguration("use_gz_sim_gui")),
    )

    # RViz.
    rviz = Node(
        package="rviz2",
        executable="rviz2",
        namespace=LaunchConfiguration("namespace"),
        arguments=[
            "-d",
            f'{Path(pkg_opsis_gazebo) / "rviz" / "iris_stereo_cams.rviz"}',
        ],
        condition=IfCondition(LaunchConfiguration("rviz")),
        remappings=[
            ("/tf", "tf"),
            ("/tf_static", "tf_static"),
        ],
    )

    # bridge open_vins' global thing to AP's odom
    global_to_odom = Node(
        package="tf2_ros",
        executable="static_transform_publisher",
        name="global_to_odom_static_tf",
        arguments=["--frame-id", "global", "--child-frame-id", "odom"],
    )

    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "namespace",
                default_value="",
                description="Robot namespace.",
            ),
            DeclareLaunchArgument(
                "world_name",
                default_value="warehouse",
                description="Name for the world instance.",
            ),
            DeclareLaunchArgument(
                "robot_name",
                default_value="iris",
                description="Name for the model instance.",
            ),
            DeclareLaunchArgument(
                "use_gz_sim_server",
                default_value="true",
                description="Run the Gazebo server.",
            ),
            DeclareLaunchArgument(
                "use_gz_sim_gui",
                default_value="true",
                description="Run the Gazebo GUI.",
            ),
            DeclareLaunchArgument(
                "spawn_robot",
                default_value="true",
                description="Spawn the robot and start SITL+ROS.",
            ),
            DeclareLaunchArgument(
                "rviz", default_value="true", description="Open RViz."
            ),
            gz_sim_server,
            gz_sim_gui,
            robot,
            rviz,
            global_to_odom,
        ]
    )

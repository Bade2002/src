# Robomapper: Autonomous 2D SLAM & Navigation Robot



A ROS Noetic differential-drive mobile robot stack configured for 2D mapping (Hector SLAM), localization (AMCL), and autonomous navigation (`move_base` with DWA Local Planner).

---

## 1. Hardware Specifications & Kinematic Setup

* **Drive Type:** 2-Wheel Differential Drive with 1 Front Passive Caster Wheel.


* **Wheel Diameter:** 0.10 m (Radius = 0.05 m).


* **Wheel Base (Track Width):** 0.34 m.


* **Encoder Resolution:** 375 Pulses Per Revolution (PPR).


* **LiDAR Sensor:** RPLiDAR (Default Port: `/dev/ttyUSB0`).


* **Microcontroller:** Arduino running `rosserial` (Default Port: `/dev/ttyUSB1`, Baud Rate: 57600/115200).



---

## 2. Workspace Tree

```text
catkin_ws/src/
├── rplidar_ros/              # Official RPLiDAR ROS Driver
├── hector_slam/              # Hector SLAM Mapping Package (noetic-devel)
├── robot_desc/               # Robot URDF, Meshes & Joint Definitions
│   ├── URDF/robot.urdf       # Kinematic Links (base_link, wheels, rplidar)
│   └── launch/
└── robot_nav/                # Navigation Stack & Hardware Interfacing
    ├── config/               # Navigation & Costmap YAML Parameters
    │   ├── amcl_config.yaml
    │   ├── costmap_common_params.yaml
    │   ├── global_costmap_params.yaml
    │   ├── local_costmap_params.yaml
    │   └── base_local_planner_params.yaml
    ├── launch/               # nav.launch, navv1.launch, only_odom.launch
    ├── maps/                 # Saved 2D Maps (.yaml & .pgm)
    └── scripts/
        ├── teleop_keyboard.py    # Dynamic Keyboard Drive Script
        └── encoder_to_odom.py    # Odometry Computation & TF Broadcaster

```

---

## 3. Installation & Prerequisites

1. **Install System ROS Dependencies:**
```bash
sudo apt update
sudo apt install -y ros-noetic-navigation \
                    ros-noetic-gmapping \
                    ros-noetic-hector-slam \
                    ros-noetic-rosserial \
                    ros-noetic-rosserial-python \
                    ros-noetic-dwa-local-planner \
                    ros-noetic-map-server \
                    ros-noetic-amcl

```


2. **Build Workspace:**
```bash
cd ~/catkin_ws
catkin_make
source devel/setup.bash

```


3. **Configure USB Serial Ports:**
```bash
sudo chmod 666 /dev/ttyUSB0
sudo chmod 666 /dev/ttyUSB1

```


4. **Make Python Scripts Executable:**
```bash
chmod +x ~/catkin_ws/src/robot_nav/scripts/teleop_keyboard.py
chmod +x ~/catkin_ws/src/robot_nav/scripts/encoder_to_odom.py

```



---

## 4. Standard Operating Procedure (SOP)

### Workflow A: Environment Mapping (Hector SLAM)

1. **Launch Robot Base & LiDAR Nodes:**
```bash
roslaunch robot_nav only_odom.launch

```


2. **Start Hector SLAM Mapping:**
```bash
roslaunch hector_slam_launch tutorial.launch

```


3. **Drive the Robot via Keyboard:**
```bash
rosrun robot_nav teleop_keyboard.py

```


*Drive slowly around the area until walls and obstacles form complete boundaries.*
4. **Save the Built Map:**
```bash
rosrun map_server map_saver -f ~/catkin_ws/src/robot_nav/maps/map11

```



---

### Workflow B: Autonomous Navigation & Path Planning

1. **Launch Navigation Stack:**
```bash
roslaunch robot_nav nav.launch map_file:=$(find robot_nav)/maps/map11.yaml

```


2. **Set Initial Robot Location:**
* Open RViz, click the **2D Pose Estimate** button on the top toolbar.


* Click and drag the green arrow on the map to match the robot's physical starting position and orientation.




3. **Dispatch Navigation Goal:**
* Click the **2D Nav Goal** button on the top toolbar in RViz.


* Click and drag the arrow at the desired target coordinate to trigger autonomous path planning.





---

## 5. Configuration Parameter Tuning Guide

All configuration files reside in `catkin_ws/src/robot_nav/config/`. Adjust these files to optimize robot performance.

### File 1: `costmap_common_params.yaml`

Configures obstacle footprint and laser sensor behavior for both global and local maps.

```yaml
# Robot physical footprint boundary (x, y coordinates around base_link)
footprint: [[-0.15, -0.17], [-0.15, 0.17], [0.15, 0.17], [0.15, -0.17]]
footprint_padding: 0.02

# Costmap obstacle and inflation layers
robot_radius: 0.18                 # Alternative to footprint if using circular radius
inflation_radius: 0.35             # Distance from obstacles where cost drops to zero
cost_scaling_factor: 5.0           # Higher values decay obstacle avoidance cost faster

# Sensor source configuration
observation_sources: laser_scan_sensor
laser_scan_sensor:
  sensor_frame: rplidar
  data_type: LaserScan
  topic: /scan
  marking: true
  clearing: true
  min_obstacle_height: 0.0
  max_obstacle_height: 0.5
  obstacle_range: 2.5              # Max range to insert obstacles into the map
  raytrace_range: 3.0              # Max range to clear obstacles using laser rays

```

### File 2: `global_costmap_params.yaml`

Configures the global static map layer used for calculating full trajectories.

```yaml
global_costmap:
  global_frame: map
  robot_base_frame: base_link
  update_frequency: 2.0            # Frequency to refresh costmap (Hz)
  publish_frequency: 1.0           # Frequency to publish display data
  static_map: true                 # Reads map from map_server
  rolling_window: false            # Keep false for global map
  resolution: 0.05                 # Map grid resolution (m/cell)
  transform_tolerance: 0.5
  plugins:
    - {name: static_layer,    type: "costmap_2d::StaticLayer"}
    - {name: obstacle_layer,  type: "costmap_2d::ObstacleLayer"}
    - {name: inflation_layer, type: "costmap_2d::InflationLayer"}

```

### File 3: `local_costmap_params.yaml`

Defines the dynamic, real-time rolling window costmap around the robot for obstacle avoidance.

```yaml
local_costmap:
  global_frame: odom
  robot_base_frame: base_link
  update_frequency: 5.0            # High frequency for real-time avoidance
  publish_frequency: 2.0
  static_map: false
  rolling_window: true             # Local map moves with the robot
  width: 3.0                       # Local costmap width (meters)
  height: 3.0                      # Local costmap height (meters)
  resolution: 0.05
  transform_tolerance: 0.5
  plugins:
    - {name: obstacle_layer,  type: "costmap_2d::ObstacleLayer"}
    - {name: inflation_layer, type: "costmap_2d::InflationLayer"}

```

### File 4: `base_local_planner_params.yaml`

Defines velocity limits, acceleration limits, and trajectory scoring for the DWA Local Planner.

```yaml
DWAPlannerROS:
  # Robot Velocity Limits
  max_vel_x: 0.35                  # Max forward linear velocity (m/s)
  min_vel_x: -0.10                 # Set negative for backing out of tight spots
  max_vel_trans: 0.35              # Maximum translational velocity
  min_vel_trans: 0.05
  max_vel_theta: 1.0               # Max rotational velocity (rad/s)
  min_vel_theta: 0.2

  # Robot Acceleration Limits
  acc_lim_x: 1.5                   # Linear acceleration limit (m/s^2)
  acc_lim_theta: 2.5               # Angular acceleration limit (rad/s^2)

  # Goal Tolerance Parameters
  xy_goal_tolerance: 0.10          # Target distance accuracy (meters)
  yaw_goal_tolerance: 0.15         # Target orientation accuracy (radians)
  latch_xy_goal_tolerance: false

  # Trajectory Simulation & Scoring Parameters
  sim_time: 1.7                    # Lookahead time for evaluating trajectories (seconds)
  sim_granularity: 0.025
  path_distance_bias: 32.0         # Weight for staying close to global path
  goal_distance_bias: 24.0         # Weight for moving towards target goal
  occdist_scale: 0.01              # Weight for obstacle avoidance
  stop_time_buffer: 0.2
  oscillation_reset_dist: 0.05

```

### File 5: `amcl_config.yaml`

Tunes particle filter parameters for 2D LiDAR localization.

```yaml
# Overall Filter Parameters
min_particles: 500
max_particles: 2000
kld_err: 0.05
kld_z: 0.99
update_min_d: 0.10                 # Translational movement required before update (m)
update_min_a: 0.20                 # Rotational movement required before update (rad)
resample_interval: 1
transform_tolerance: 0.5

# Laser Model Parameters (Likelihood Field)
laser_min_range: 0.15
laser_max_range: 12.0
laser_max_beams: 60
laser_z_hit: 0.95
laser_z_rand: 0.05
laser_sigma_hit: 0.2
laser_model_type: likelihood_field

# Odometry Motion Model (Differential Drive)
odom_model_type: diff
odom_alpha1: 0.2                   # Rotation noise from rotation
odom_alpha2: 0.2                   # Rotation noise from translation
odom_alpha3: 0.2                   # Translation noise from translation
odom_alpha4: 0.2                   # Translation noise from rotation

```

---

## 6. Teleoperation Reference

| Key | Function | Key | Function |
| --- | --- | --- | --- |
| **W** | Move Forward

 | **U / J** | Adjust Max Speed ($\pm 10\%$)

 |
| **S** | Move Backward

 | **I / K** | Adjust Linear Speed ($\pm 10\%$)

 |
| **A** | Rotate Left

 | **H / L** | Adjust Angular Speed ($\pm 10\%$)

 |
| **D** | Rotate Right

 | **Space / Q** | Emergency Stop / Exit Node

 |

---

## 7. Troubleshooting & Common Fixes

* **Conflicting TF Frame Broadcasts:** If `encoder_to_odom.py` is running, it publishes the dynamic `odom` $\rightarrow$ `base_link` transform. Ensure the static transform node in `nav.launch` (`<node pkg="tf" type="static_transform_publisher" name="odom_to_base_link" .../>`) is commented out or disabled to avoid TF tree jitter.


* **Port Permission Denied:** If serial connection drops or reports `Permission Denied` on launch, reapply permissions:
```bash
sudo chmod 666 /dev/ttyUSB0 /dev/ttyUSB1

```


* **Robot Rotates In Place or Fails Goal:** If `DWAPlannerROS` cannot find valid trajectories, increase `sim_time` in `base_local_planner_params.yaml` or reduce `inflation_radius` in `costmap_common_params.yaml`.

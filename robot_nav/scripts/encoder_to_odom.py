#!/usr/bin/env python3
import rospy
import math
from std_msgs.msg import Int32MultiArray
from nav_msgs.msg import Odometry
from geometry_msgs.msg import Quaternion, TransformStamped
import tf
import tf2_ros

# ---- Constants (same as in Arduino) ----
WHEEL_RADIUS = 0.05  # meters
WHEEL_BASE = 0.34    # meters
PPR = 375            # Pulses per revolution

# ---- Odometry State ----
x = 0.0
y = 0.0
theta = 0.0

prev_time = None
prev_left = 0
prev_right = 0
initialized = False

def encoder_callback(msg):
    global x, y, theta, prev_time, prev_left, prev_right, initialized

    current_time = rospy.Time.now()
    left_ticks = msg.data[0]
    right_ticks = msg.data[1]

    if not initialized:
        prev_time = current_time
        prev_left = left_ticks
        prev_right = right_ticks
        initialized = True
        return

    # Time difference
    dt = (current_time - prev_time).to_sec()
    if dt == 0:
        return

    # Tick difference
    
    delta_left = left_ticks-prev_left
    delta_right = right_ticks-prev_right

    prev_left = left_ticks
    prev_right = right_ticks

    # Wheel angular velocity (rad/s)
    omega_l = (2 * math.pi * delta_left) / (PPR * dt)
    omega_r = (2 * math.pi * delta_right) / (PPR * dt)

    # Wheel linear velocity
    v_l = omega_l * WHEEL_RADIUS
    v_r = omega_r * WHEEL_RADIUS

    # Robot velocity
    v = (v_r + v_l) / 2.0
    omega = (v_r - v_l) / WHEEL_BASE

    # Update pose
    delta_theta = omega * dt
    delta_x = v * math.cos(theta + delta_theta / 2.0) * dt
    delta_y = v * math.sin(theta + delta_theta / 2.0) * dt

    x += delta_x
    y += delta_y
    theta += delta_theta
    theta = math.atan2(math.sin(theta), math.cos(theta))  # wrap [-pi, pi]

    # Publish odometry
    odom = Odometry()
    odom.header.stamp = current_time
    odom.header.frame_id = "odom"
    odom.child_frame_id = "base_link"
    odom.pose.pose.position.x = x
    odom.pose.pose.position.y = y
    odom.pose.pose.orientation = Quaternion(*tf.transformations.quaternion_from_euler(0, 0, theta))
    odom.twist.twist.linear.x = v
    odom.twist.twist.angular.z = omega
    odom_pub.publish(odom)

    # Broadcast TF
    t = TransformStamped()
    t.header.stamp = current_time
    t.header.frame_id = "odom"
    t.child_frame_id = "base_link"
    t.transform.translation.x = x
    t.transform.translation.y = y
    t.transform.translation.z = 0.0
    q = tf.transformations.quaternion_from_euler(0, 0, theta)
    t.transform.rotation.x = q[0]
    t.transform.rotation.y = q[1]
    t.transform.rotation.z = q[2]
    t.transform.rotation.w = q[3]
    tf_broadcaster.sendTransform(t)

    # Update state
    prev_time = current_time

if __name__ == "__main__":
    rospy.init_node("encoder_odom_node")
    odom_pub = rospy.Publisher("/odom", Odometry, queue_size=10)
    tf_broadcaster = tf2_ros.TransformBroadcaster()
    rospy.Subscriber("/encoder_ticks", Int32MultiArray, encoder_callback)
    rospy.spin()


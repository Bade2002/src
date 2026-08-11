#!/usr/bin/env python
import rospy
from geometry_msgs.msg import Twist
import sys
import select
import tty
import termios

class TeleopKeyboard:
    def __init__(self):
        # Speed settings with dynamic adjustment
        self.max_linear = 0.5  # m/s
        self.max_angular = 0.5 # rad/s
        self.linear_step = 0.1 # 10% of initial speed
        self.angular_step = 0.1
        
        # Key bindings
        self.move_bindings = {
            'w': (-1, 0),    # Forward
            's': (1, 0),   # Backward
            'a': (0, -1),    # Turn Left
            'd': (0, 1),   # Turn Right
        }
        
        # Speed adjustment bindings
        self.speed_bindings = {
            'u': ('max', 1.1),
            'j': ('max', 0.9),
            'i': ('linear', 1.1),
            'k': ('linear', 0.9),
            'h': ('angular', 1.1),
            'l': ('angular', 0.9)
        }

    def getKey(self):
        tty.setraw(sys.stdin.fileno())
        rlist, _, _ = select.select([sys.stdin], [], [], 0.1)
        key = sys.stdin.read(1) if rlist else ''
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, self.settings)
        return key

    def run(self):
        rospy.init_node('teleop_keyboard')
        pub = rospy.Publisher('cmd_vel', Twist, queue_size=1)
        rate = rospy.Rate(10)  # 10Hz
        
        msg = Twist()
        print("Teleop Controls:\n"
              "W/S: Forward/Backward\n"
              "A/D: Turn Left/Right\n"
              "U/J: ±10% Max Speed\n"
              "I/K: ±10% Linear Speed\n"
              "H/L: ±10% Angular Speed\n"
              "Space: Emergency Stop\n"
              "Q: Quit")

        while not rospy.is_shutdown():
            key = self.getKey().lower()
            
            # Speed adjustments
            if key in self.speed_bindings:
                adj_type, factor = self.speed_bindings[key]
                if adj_type == 'max':
                    self.max_linear *= factor
                    self.max_angular *= factor
                elif adj_type == 'linear':
                    self.max_linear *= factor
                elif adj_type == 'angular':
                    self.max_angular *= factor
                
                # Clamp values
                self.max_linear = max(0.01, min(2.0, self.max_linear))
                self.max_angular = max(0.01, min(3.0, self.max_angular))
                print(f"New speeds: Linear={self.max_linear:.2f} m/s | Angular={self.max_angular:.2f} rad/s")

            # Movement handling
            linear = 0
            angular = 0
            
            if key == ' ':
                linear = 0
                angular = 0
            elif key in self.move_bindings:
                linear, angular = self.move_bindings[key]
            
            # Auto-stop when key released
            msg.linear.x = linear * self.max_linear
            msg.angular.z = angular * self.max_angular
            pub.publish(msg)
            
            if key == 'q':
                msg.linear.x = 0
                msg.angular.z = 0
                pub.publish(msg)
                print("Exiting...")
                break

            rate.sleep()

if __name__ == "__main__":
    settings = termios.tcgetattr(sys.stdin)
    try:
        teleop = TeleopKeyboard()
        teleop.settings = settings
        teleop.run()
    finally:
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, settings)


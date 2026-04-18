# Copyright 2024 Grupo 2
# Licensed under the Apache License, Version 2.0

"""
Reactive wall-following node for autonomous track navigation.

The robot follows the RIGHT wall at a desired distance.
This works on ANY closed-loop track without intersections:
the robot simply keeps the right wall at a fixed distance
and drives forward, naturally completing the circuit.

Algorithm:
  1. Read LiDAR scan ranges
  2. Compute distances: front, front-right, right, rear-right
  3. If obstacle too close in front → turn left sharply
  4. If too close to right wall → steer left gently
  5. If too far from right wall → steer right gently
  6. Otherwise → drive straight
"""

import math
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from geometry_msgs.msg import Twist


class WallFollower(Node):
    """A reactive wall-following controller using LiDAR."""

    def __init__(self):
        super().__init__('wall_follower')

        # Declare parameters with defaults
        self.declare_parameter('desired_wall_distance', 1.0)
        self.declare_parameter('max_linear_speed', 0.5)
        self.declare_parameter('max_angular_speed', 1.5)
        self.declare_parameter('front_obstacle_distance', 1.2)
        self.declare_parameter('kp', 2.0)

        # Read parameters
        self.desired_dist = self.get_parameter(
            'desired_wall_distance').get_parameter_value().double_value
        self.max_linear = self.get_parameter(
            'max_linear_speed').get_parameter_value().double_value
        self.max_angular = self.get_parameter(
            'max_angular_speed').get_parameter_value().double_value
        self.front_dist_threshold = self.get_parameter(
            'front_obstacle_distance').get_parameter_value().double_value
        self.kp = self.get_parameter(
            'kp').get_parameter_value().double_value

        # Publishers & Subscribers
        self.cmd_pub = self.create_publisher(Twist, 'cmd_vel', 10)
        self.scan_sub = self.create_subscription(
            LaserScan, 'scan', self.scan_callback, 10)

        self.get_logger().info(
            f'WallFollower started — desired_dist={self.desired_dist:.2f}, '
            f'max_linear={self.max_linear:.2f}, kp={self.kp:.2f}'
        )

    def get_range_at_angle(self, scan: LaserScan, angle_deg: float) -> float:
        """Get the range reading at a specific angle (degrees).

        0° = front, 90° = left, -90° = right, 180° = back.
        Returns inf if out of range.
        """
        angle_rad = math.radians(angle_deg)
        # Normalize to scan range
        if angle_rad < scan.angle_min:
            angle_rad += 2 * math.pi
        if angle_rad > scan.angle_max:
            angle_rad -= 2 * math.pi

        index = int((angle_rad - scan.angle_min) / scan.angle_increment)
        index = max(0, min(index, len(scan.ranges) - 1))

        # Window of samples for robustness; wrap around at ±180° boundary
        window = 5
        n = len(scan.ranges)
        indices = [(index + d) % n for d in range(-window, window + 1)]
        valid = [scan.ranges[i] for i in indices
                 if scan.range_min < scan.ranges[i] < scan.range_max]

        if valid:
            return min(valid)
        return float('inf')

    def scan_callback(self, scan: LaserScan):
        """Process LiDAR scan and compute velocity commands."""
        # Lidar is rotated +45° CCW around z in the URDF.
        # Sensor-to-robot angle mapping (sensor_angle = robot_angle - 45°):
        #   robot  0°  (front)      = sensor  -45°
        #   robot -45° (front-right)= sensor  -90°
        #   robot -90° (right)      = sensor -135°
        #   robot -105°(rear-right) = sensor -150°
        #
        # GPU lidar has a rendering artifact at robot forward (sensor -45°)
        # that reads ~0.51m regardless of actual geometry. To bypass this and
        # allow a larger detection distance, we sample slightly off-center:
        front_leftish = self.get_range_at_angle(scan, -30.0)  # Robot +15°
        front_rightish = self.get_range_at_angle(scan, -60.0) # Robot -15°
        front_right = self.get_range_at_angle(scan, -90.0)    # Robot -45°
        
        # Filtros de robustez específicos por ângulo (projeção do pitch no chão)
        # Frente (~0.53m):
        if 0.45 < front_leftish < 0.65: front_leftish = float('inf')
        if 0.45 < front_rightish < 0.65: front_rightish = float('inf')
        # Diagonal (~0.72m):
        if 0.65 < front_right < 0.82: front_right = float('inf')
        
        front = min(front_leftish, front_rightish)
        
        right = self.get_range_at_angle(scan, -135.0) # Robot -90°
        rear_right = self.get_range_at_angle(scan, -150.0) # Robot -105°

        cmd = Twist()

        # State machine
        if front < 0.45:
            # EMERGÊNCIA: Parede muito próxima à frente!
            cmd.linear.x = self.max_linear * 0.2
            cmd.angular.z = self.max_angular * 0.9
            state = 'EMERGENCY_AVOID'

        elif front < self.front_dist_threshold * 0.8:
            # OBSTACLE IN FRONT — vira esquerda
            cmd.linear.x = self.max_linear * 0.5
            cmd.angular.z = self.max_angular * 0.7
            state = 'TURN_LEFT'

        elif front_right < self.desired_dist * 0.75:
            # TOO CLOSE on front-right — steer left smoothly
            cmd.linear.x = self.max_linear * 0.7
            cmd.angular.z = self.max_angular * 0.5
            state = 'AVOID_FRONT_RIGHT'

        elif right < self.desired_dist * 0.5:
            # WAY TOO CLOSE to right wall
            cmd.linear.x = self.max_linear * 0.7
            cmd.angular.z = self.max_angular * 0.5
            state = 'TOO_CLOSE'

        elif right > self.desired_dist * 1.6:
            # PERDEU a parede da direita (Curva para a direita ou quina)
            # Se ele está procurando a parede, ele não deve se assustar com obstáculos frontais
            # a menos que estejam MUITO próximos, caso contrário ele entra em loop infinito.
            if front < 0.7:
                cmd.linear.x = self.max_linear * 0.3
                cmd.angular.z = self.max_angular * 0.8
                state = 'TURN_LEFT_EMERGENCY'
            else:
                cmd.linear.x = self.max_linear * 0.7
                cmd.angular.z = -self.max_angular * 0.6
                state = 'FIND_WALL'

        else:
            # FOLLOW the right wall with a robust PD control
            # Usando front_right e right para estimar alinhamento com a parede,
            # sem usar arctan, evitando saltos ruidosos e giros indesejados.
            
            raw_error_d = self.desired_dist - right
            error_d = max(-0.8, min(0.8, raw_error_d))

            if right < float('inf') and front_right < float('inf'):
                # Se estamos paralelos à parede, front_right (45 graus a frente do right) 
                # deveria ser right / cos(45) = right * 1.414
                expected_fr = right * 1.414
                heading_error = expected_fr - front_right
                heading_error = max(-1.0, min(1.0, heading_error))
                
                # Se heading_error > 0, front_right é menor que o esperado -> estamos virados pra parede -> virar esquerda (+)
                # Se heading_error < 0, estamos virados para longe da parede -> virar direita (-)
                angular_correction = self.kp * error_d + (self.kp * 1.5) * heading_error
            else:
                angular_correction = self.kp * error_d

            cmd.linear.x = self.max_linear
            # Reduce speed in curves to maintain stability
            if abs(angular_correction) > 0.4:
                cmd.linear.x *= 0.7

            # O segredo para não andar em círculos:
            # Limitar agressivamente a capacidade de virar para a direita (negativo).
            # Assim, ele fará curvas abertas para a direita, mas curvas fechadas para a esquerda (fugir da parede).
            cmd.angular.z = max(-self.max_angular * 0.45,
                                min(self.max_angular, angular_correction))
            state = 'FOLLOW'

        self.cmd_pub.publish(cmd)
        self.get_logger().info(
            f'[{state}] front={front:.2f} fr={front_right:.2f} '
            f'right={right:.2f} rr={rear_right:.2f} → '
            f'v={cmd.linear.x:.2f} w={cmd.angular.z:.2f}'
        )


def main(args=None):
    rclpy.init(args=args)
    node = WallFollower()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

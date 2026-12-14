import math
from typing import TYPE_CHECKING

from ..flight_state import FlightState
from .handler import FlightStateHandler

if TYPE_CHECKING:
    from ..flight_test_node import FlightTestNode


class MovingToTargetHandler(FlightStateHandler):

    def handle(self, node: "FlightTestNode") -> None:
        if not node.check_armed():
            return

        if node.odometry is None:
            return

        x_curr = node.odometry.pose.pose.position.x
        y_curr = node.odometry.pose.pose.position.y

        if not node.target_initialized:
            node.start_x = x_curr
            node.start_y = y_curr
            node.target_x = node.start_x - node.TARGET_DX
            node.target_y = node.start_y - node.TARGET_DY
            node.target_initialized = True
            node.get_logger().info(f"Start position: ({node.start_x:.2f}, {node.start_y:.2f})")
            node.get_logger().info(f"Target position: ({node.target_x:.2f}, {node.target_y:.2f})")

        dx = node.target_x - x_curr
        dy = node.target_y - y_curr
        distance = math.hypot(dx, dy)

        if distance <= node.GOAL_TOLERANCE:
            node.publish_cmd_vel(0.0, 0.0, 0.0)
            error = math.hypot(x_curr - node.target_x, y_curr - node.target_y)
            node.get_logger().info(f"Target reached. Actual position before landing: ({x_curr:.2f}, {y_curr:.2f})")
            node.get_logger().info(f"Positioning error: {error:.3f} m")
            node.get_logger().info("Starting landing")
            node.state = FlightState.LANDING
            return

        if distance <= node.SLOWDOWN_RADIUS:
            speed = max(node.MIN_SPEED, min(node.MAX_SPEED, distance * node.KP_VEL))
        else:
            speed = node.MAX_SPEED

        dir_x = dx / distance
        dir_y = dy / distance
        vx = dir_x * speed
        vy = dir_y * speed

        node.publish_cmd_vel(vx, vy, 0.0)
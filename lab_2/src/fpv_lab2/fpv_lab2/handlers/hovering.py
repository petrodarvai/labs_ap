import time
from typing import TYPE_CHECKING

from ..flight_state import FlightState
from .handler import FlightStateHandler

if TYPE_CHECKING:
    from ..flight_test_node import FlightTestNode

class HoveringHandler(FlightStateHandler):

    def handle(self, node: "FlightTestNode") -> None:
        if not node.check_armed():
            return

        if node.odometry is None:
            return

        altitude = node.odometry.pose.pose.position.z
        node.get_logger().debug(
            f"Gazebo altitude: {altitude:.2f} m"
        )

        if node.hover_started_at is None:
            if altitude < 0.9 * node.TAKEOFF_ALTITUDE:
                return

            node.hover_started_at = time.monotonic()
            node.get_logger().info(
                f"Altitude {altitude:.2f} m reached, "
                f"hovering for {node.HOVER_DURATION:.1f} seconds"
            )

        elapsed = time.monotonic() - node.hover_started_at

        if elapsed >= node.HOVER_DURATION:
            node.get_logger().info("Hover completed, moving to target")
            node.state = FlightState.MOVING_TO_TARGET

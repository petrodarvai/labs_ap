import time

from pymavlink import mavutil

class VehicleWaiter:

    ADDRESS = "tcp:127.0.0.1:5762"
    GPS_3D_FIX = 3
    REQUEST_PERIOD = 5.0
    STANDBY = mavutil.mavlink.MAV_STATE_STANDBY

    def __init__(self):
        self.connection = None
        self.gps_ready = False
        self.system_ready = False
        self.requested_at = 0.0

    def connect(self) -> None:
        while self.connection is None:
            try:
                self.connection = mavutil.mavlink_connection(
                    self.ADDRESS,
                    source_system=254,
                )

            except OSError:
                time.sleep(2)

    def request_gps(self) -> None:
        if time.monotonic() - self.requested_at < self.REQUEST_PERIOD:
            return

        self.requested_at = time.monotonic()

        self.connection.mav.command_long_send(
            1,
            1,
            mavutil.mavlink.MAV_CMD_SET_MESSAGE_INTERVAL,
            0,
            mavutil.mavlink.MAVLINK_MSG_ID_GPS_RAW_INT,
            1000000,
            0,
            0,
            0,
            0,
            0,
        )

    def wait(self) -> None:
        self.connect()

        while not (self.gps_ready and self.system_ready):
            if not self.gps_ready:
                self.request_gps()

            message = self.connection.recv_match(
                type=["HEARTBEAT", "GPS_RAW_INT"],
                blocking=True,
                timeout=5,
            )

            if message is None:
                continue

            if message.get_type() == "GPS_RAW_INT":
                self.gps_ready = message.fix_type >= self.GPS_3D_FIX

            elif message.get_srcComponent() == 1:
                self.system_ready = message.system_status == self.STANDBY

        self.connection.close()

def main():
    VehicleWaiter().wait()

if __name__ == "__main__":
    main()

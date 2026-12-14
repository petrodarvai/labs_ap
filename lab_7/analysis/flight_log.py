import bisect
import csv
import sys
import time
from datetime import datetime, timezone

from pymavlink import mavutil

class FlightLog:

    VEHICLE_SYSTEM = 1
    VEHICLE_COMPONENT = 1
    ARMED_FLAG = 128

    TIME_MARGIN = 2

    def __init__(self, csv_path, tlog_path):
        self.csv_path = csv_path
        self.tlog_path = tlog_path

        self.flights = []
        self.modes = []
        self.states = []
        self.clock = []
        self.speed = None

        self.start = None
        self.end = None

        self.zone = time.strftime("%Z") or "UTC"
        self.rows = []

    def read(self) -> None:
        self.read_tlog()

        if not self.flights:
            sys.exit(f"No completed flight in {self.tlog_path.name}")

        self.start, self.end = self.flights[-1]

        self.rows = self.read_csv(utc=False)

        if not self.rows:
            self.zone = "UTC"
            self.rows = self.read_csv(utc=True)

        if not self.rows:
            sys.exit(
                f"{self.csv_path.name} and {self.tlog_path.name} "
                f"are from different flights"
            )

    def read_tlog(self) -> None:
        log = mavutil.mavlink_connection(str(self.tlog_path))
        armed = False

        while True:
            message = log.recv_match(
                type=["HEARTBEAT", "GLOBAL_POSITION_INT", "PARAM_VALUE"],
            )

            if message is None:
                break

            now = message._timestamp
            kind = message.get_type()

            if kind == "GLOBAL_POSITION_INT":
                self.clock.append((now, message.time_boot_ms / 1000))

            elif kind == "PARAM_VALUE":
                if message.param_id == "WP_SPD":
                    self.speed = message.param_value

            elif self.is_vehicle(message):
                is_armed = bool(message.base_mode & self.ARMED_FLAG)
                mode = mavutil.mode_string_v10(message)

                if not self.modes or self.modes[-1][1] != mode:
                    self.modes.append((now, mode))

                if is_armed and not armed:
                    self.flights.append([now, None])

                elif armed and not is_armed:
                    self.flights[-1][1] = now

                self.states.append((now, is_armed))
                armed = is_armed

        self.flights = [flight for flight in self.flights if flight[1]]

    def is_vehicle(self, message) -> bool:
        return (
            message.get_srcSystem() == self.VEHICLE_SYSTEM
            and message.get_srcComponent() == self.VEHICLE_COMPONENT
        )

    def read_csv(self, utc: bool) -> list:
        rows = []

        with open(self.csv_path, encoding="utf-8") as file:
            for row in csv.DictReader(file):
                moment = datetime.strptime(
                    row["Timestamp"],
                    "%Y-%m-%d %H:%M:%S.%f",
                )

                if utc:
                    moment = moment.replace(tzinfo=timezone.utc)

                wall = moment.timestamp()

                if not self.start - self.TIME_MARGIN <= wall <= self.end + self.TIME_MARGIN:
                    continue

                rows.append({
                    "clock": row["Timestamp"][11:19],
                    "t": self.sim_time(wall) - self.sim_time(self.start),
                    "alt": float(row["altitudeRelative"]),
                    "air": float(row["airSpeed"]),
                    "ground": float(row["groundSpeed"]),
                    "roll": float(row["roll"]),
                    "pos": (float(row["gps.lat"]), float(row["gps.lon"])),
                })

        return rows

    def sim_time(self, wall: float) -> float:
        index = bisect.bisect_left(self.clock, (wall, 0))
        index = min(max(index, 1), len(self.clock) - 1)

        (wall_0, sim_0), (wall_1, sim_1) = self.clock[index - 1], self.clock[index]

        if wall_1 == wall_0:
            return sim_0

        return sim_0 + (wall - wall_0) * (sim_1 - sim_0) / (wall_1 - wall_0)

    def duration(self) -> float:
        return self.sim_time(self.end) - self.sim_time(self.start)

    def flown_modes(self) -> list:
        before = [mode for moment, mode in self.modes if moment < self.start]
        flown = [
            mode
            for moment, mode in self.modes
            if self.start <= moment <= self.end
        ]

        return list(dict.fromkeys(before[-1:] + flown))

    def arm_state(self, moment: float, before: bool) -> str:
        if before:
            chosen = [armed for time_, armed in self.states if time_ < moment]

        else:
            chosen = [armed for time_, armed in self.states if time_ >= moment]

        if not chosen:
            return "-"

        return "armed" if chosen[-1] else "disarmed"

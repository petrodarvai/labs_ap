import json
import math
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import Reference, ScatterChart, Series
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.drawing.line import LineProperties
from openpyxl.styles import Alignment, Font

class FlightReport:

    LAB = Path(__file__).resolve().parent.parent
    PLAN = LAB / "missions" / "mission.plan"
    RESULTS = LAB / "analysis" / "results"

    TARGET_SPEED = 5.0
    TAKEOFF_ALTITUDE = 0.5
    EARTH_RADIUS = 6371000

    CHARTS = [
        (2, "Altitude vs time", "Altitude, m"),
        (3, "Airspeed vs time", "Speed, m/s"),
        (4, "Ground speed vs time", "Speed, m/s"),
    ]

    def __init__(self, flight_log):
        self.log = flight_log
        self.rows = flight_log.rows

        plan = json.loads(self.PLAN.read_text(encoding="utf-8"))
        items = plan["mission"]["items"]

        self.target_alt = items[0]["params"][6]
        self.target = tuple(items[1]["params"][4:6])

        self.max_alt = max(row["alt"] for row in self.rows)
        self.max_speed = max(row["ground"] for row in self.rows)
        self.max_roll = max(abs(row["roll"]) for row in self.rows)

        self.table = self.build_table()
        self.extra = self.build_extra()

        self.output = None

    def build_table(self) -> list:
        takeoff = next(
            (row for row in self.rows if row["alt"] > self.TAKEOFF_ALTITUDE),
            None,
        )

        if takeoff is None:
            sys.exit("The drone did not take off in the selected CSV interval")

        arm_before = self.log.arm_state(self.log.start, before=True)
        arm_after = self.log.arm_state(self.log.end, before=False)

        return [
            ("Takeoff time", f"{takeoff['clock']} ({self.log.zone})"),
            ("Maximum altitude", f"{self.max_alt:.1f} m"),
            ("Maximum speed", f"{self.max_speed:.1f} m/s"),
            ("Flight time", f"{self.log.duration():.0f} s"),
            ("Start position", self.position(self.rows[0]["pos"])),
            ("End position", self.position(self.rows[-1]["pos"])),
            ("Maximum roll", f"{self.max_roll:.1f} deg"),
            ("Flight modes", ", ".join(self.log.flown_modes())),
            ("Arm state before and after the mission", f"{arm_before} / {arm_after}"),
        ]

    def build_extra(self) -> list:
        wall_duration = self.log.end - self.log.start
        landing_error = self.distance(self.target, self.rows[-1]["pos"])

        if self.log.speed is not None:
            wp_speed = f"{self.log.speed:.1f} m/s"

        else:
            wp_speed = "-"

        return [
            ("Target altitude", f"{self.target_alt:.1f} m"),
            (
                "Maximum altitude deviation",
                f"{self.max_alt - self.target_alt:+.1f} m",
            ),
            ("Target speed", f"{self.TARGET_SPEED:.1f} m/s"),
            (
                "Maximum speed deviation",
                f"{self.max_speed - self.TARGET_SPEED:+.1f} m/s",
            ),
            ("WP_SPD in ArduPilot", wp_speed),
            ("Target point", self.position(self.target)),
            ("Distance from landing point to target", f"{landing_error:.2f} m"),
            ("Flight time by PC clock", f"{wall_duration:.0f} s"),
            (
                "Simulation speed relative to real time",
                f"{self.log.duration() / wall_duration:.2f}",
            ),
            ("CSV file", self.log.csv_path.name),
            ("tlog file", self.log.tlog_path.name),
        ]

    def save(self) -> None:
        book = Workbook()

        self.add_results(book)
        data = self.add_data(book)
        self.add_charts(book, data)

        self.RESULTS.mkdir(parents=True, exist_ok=True)

        name = self.log.tlog_path.stem.replace(" ", "_")
        self.output = self.RESULTS / f"flight_{name}.xlsx"

        book.save(self.output)

    def add_results(self, book) -> None:
        sheet = book.active
        sheet.title = "Results"

        sheet.append(["Metric", "Value"])

        for line in self.table:
            sheet.append(line)

        sheet.append([])
        sheet.append(["Comparison with the task", "Value"])

        for line in self.extra:
            sheet.append(line)

        for index in (1, len(self.table) + 3):
            for cell in sheet[index]:
                cell.font = Font(bold=True)

        sheet.column_dimensions["A"].width = 46
        sheet.column_dimensions["B"].width = 42

        for row in sheet.iter_rows():
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical="top")

    def add_data(self, book):
        data = book.create_sheet("Data")

        data.append([
            "Simulation time, s",
            "Altitude, m",
            "Airspeed, m/s",
            "Ground speed, m/s",
            "Roll, deg",
            "Latitude",
            "Longitude",
            f"Record time ({self.log.zone})",
        ])

        for row in self.rows:
            data.append([
                round(row["t"], 2),
                row["alt"],
                row["air"],
                row["ground"],
                row["roll"],
                *row["pos"],
                row["clock"],
            ])

        for cell in data[1]:
            cell.font = Font(bold=True)

        for letter in "ABCDEFGH":
            data.column_dimensions[letter].width = 24

        data.freeze_panes = "A2"

        return data

    def add_charts(self, book, data) -> None:
        sheet = book.create_sheet("Charts")
        last_row = len(self.rows) + 1

        for number, (column, title, unit) in enumerate(self.CHARTS):
            chart = ScatterChart(scatterStyle="lineMarker")
            chart.title = title
            chart.x_axis.title = "Time, s"
            chart.y_axis.title = unit

            chart.x_axis.delete = False
            chart.y_axis.delete = False

            chart.x_axis.number_format = "0"
            chart.y_axis.number_format = "0"

            chart.x_axis.scaling.min = 0
            chart.y_axis.scaling.min = 0

            for item in (chart, chart.x_axis, chart.y_axis):
                item.title.overlay = False

            for axis in (chart.x_axis, chart.y_axis):
                axis.majorGridlines.spPr = GraphicalProperties(
                    ln=LineProperties(solidFill="D9D9D9", w=9525),
                )

            chart.legend = None
            chart.width = 24
            chart.height = 10

            series = Series(
                Reference(data, min_col=column, min_row=2, max_row=last_row),
                Reference(data, min_col=1, min_row=2, max_row=last_row),
            )
            series.marker.symbol = "none"
            series.smooth = False
            series.graphicalProperties.line.solidFill = "1F5FA8"
            series.graphicalProperties.line.width = 22000

            chart.series.append(series)
            sheet.add_chart(chart, f"A{1 + number * 22}")

    def show(self) -> None:
        for name, value in self.table + self.extra:
            print(f"{name}: {value}")

        print(f"\nSaved: analysis/results/{self.output.name}")

    def position(self, point) -> str:
        return f"{point[0]:.7f}, {point[1]:.7f}"

    def distance(self, first, second) -> float:
        north = math.radians(second[0] - first[0]) * self.EARTH_RADIUS
        east = (
            math.radians(second[1] - first[1])
            * self.EARTH_RADIUS
            * math.cos(math.radians(first[0]))
        )

        return math.hypot(north, east)

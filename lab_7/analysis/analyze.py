import sys
from pathlib import Path

from flight_log import FlightLog
from flight_report import FlightReport

LOGS = Path("/logs/Telemetry")

def newest(pattern):
    files = sorted(
        LOGS.glob(pattern),
        key=lambda path: path.stat().st_mtime,
    )

    if not files:
        sys.exit(f"No {pattern} files in {LOGS}")

    return files[-1]

def main():
    if len(sys.argv) == 3:
        csv_path = Path(sys.argv[1])
        tlog_path = Path(sys.argv[2])

    else:
        csv_path = newest("*.csv")
        tlog_path = newest("*.tlog")

    flight_log = FlightLog(csv_path, tlog_path)
    flight_log.read()

    report = FlightReport(flight_log)
    report.save()
    report.show()

if __name__ == "__main__":
    main()

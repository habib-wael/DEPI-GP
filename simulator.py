"""
simulator.py
------------
Traffic data simulator for the Intelligent Traffic Management Dashboard.

It works in two ways:

1. Run it on its own:

       python simulator.py

2. Import its functions from another file, for example app.py:

       import simulator

       records = simulator.generate_all_records()
       simulator.append_records_to_csv(records)
       print(simulator.find_peak_traffic_hours())
       print(simulator.find_congested_roads())

Only the Python standard library is used.
"""

import csv
import logging
import os
import random
import time
from collections import defaultdict
from datetime import datetime

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Settings you may want to change
# ---------------------------------------------------------------------------

# The five roads that are simulated.
ROADS = [
    "Cairo Road",
    "Giza Road",
    "Nasr City Road",
    "October Road",
    "Haram Road",
]

# How often (in seconds) a new set of records is generated.
SAMPLE_INTERVAL_SECONDS = int(os.getenv("SAMPLE_INTERVAL_SECONDS", "5"))

# The file where records are stored.
CSV_FILE = os.getenv("CSV_FILE", "traffic_data.csv")

# Column order used in the CSV file and in every record dictionary.
FIELDS = [
    "timestamp",
    "road_name",
    "vehicle_count",
    "congestion_percentage",
    "status",
]

# How many vehicles a road can hold when traffic is completely jammed.
ROAD_CAPACITY = {
    "Cairo Road": 420,
    "Giza Road": 320,
    "Nasr City Road": 360,
    "October Road": 280,
    "Haram Road": 300,
}

# A congestion percentage above this value means "Heavy".
HEAVY_THRESHOLD = 80.0

# How far a single road may drift from the shared percentage of a cycle.
MAX_ROAD_VARIATION = 5.0

# Every congestion percentage stays inside this range.
MIN_CONGESTION = 10.0
MAX_CONGESTION = 95.0

# The shared percentage is kept in a narrower range, so that adding or
# subtracting MAX_ROAD_VARIATION still stays inside MIN/MAX_CONGESTION.
MIN_BASE_CONGESTION = MIN_CONGESTION + MAX_ROAD_VARIATION
MAX_BASE_CONGESTION = MAX_CONGESTION - MAX_ROAD_VARIATION

# Typical share of the road capacity used at each hour of the day (0-23).
# The morning rush (8-10) and the evening rush (17-20) are the busiest.
HOURLY_LOAD = {
    0: 0.12, 1: 0.08, 2: 0.06, 3: 0.06, 4: 0.08, 5: 0.14,
    6: 0.28, 7: 0.52, 8: 0.80, 9: 0.74, 10: 0.58, 11: 0.50,
    12: 0.56, 13: 0.54, 14: 0.50, 15: 0.58, 16: 0.70, 17: 0.88,
    18: 0.92, 19: 0.84, 20: 0.68, 21: 0.50, 22: 0.34, 23: 0.20,
}

TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"


# ---------------------------------------------------------------------------
# Generating traffic data
# ---------------------------------------------------------------------------

def get_status(congestion_percentage):
    """Return the traffic status for a congestion percentage.

    Below 40%  -> "Normal"
    40% to 80% -> "Moderate"
    Above 80%  -> "Heavy"
    """
    if congestion_percentage < 40:
        return "Normal"
    if congestion_percentage <= 80:
        return "Moderate"
    return "Heavy"


def clamp(value, lowest, highest):
    """Return ``value``, but never below ``lowest`` or above ``highest``."""
    return max(lowest, min(value, highest))


def generate_base_congestion(when=None):
    """Create the shared congestion percentage for one simulation cycle.

    All five roads of the same cycle start from this value, which is why they
    stay close to each other. It follows the typical load of that hour, with a
    little randomness so that two cycles are never exactly the same.
    """
    when = when or datetime.now()

    hourly_load = HOURLY_LOAD.get(when.hour, 0.5)
    base = hourly_load * 100 * random.uniform(0.9, 1.1)
    base = clamp(base, MIN_BASE_CONGESTION, MAX_BASE_CONGESTION)

    return round(base, 1)


def generate_record(road_name, when=None, base_congestion=None):
    """Create one traffic record for a single road.

    ``when`` is the moment the record belongs to; it defaults to now.

    ``base_congestion`` is the shared percentage of the current cycle. When it
    is not given, one is generated, so the function also works on its own.
    """
    when = when or datetime.now()
    if base_congestion is None:
        base_congestion = generate_base_congestion(when)

    capacity = ROAD_CAPACITY.get(road_name, 300)

    # Each road moves a little around the shared percentage, at most 5% away.
    variation = random.uniform(-MAX_ROAD_VARIATION, MAX_ROAD_VARIATION)
    congestion = clamp(base_congestion + variation, MIN_CONGESTION, MAX_CONGESTION)
    congestion = round(congestion, 1)

    # The number of cars is calculated from the final percentage, so the two
    # values always agree with each other.
    vehicle_count = int(round(capacity * congestion / 100))

    return {
        "timestamp": when.strftime(TIMESTAMP_FORMAT),
        "road_name": road_name,
        "vehicle_count": vehicle_count,
        "congestion_percentage": congestion,
        "status": get_status(congestion),
    }


def generate_all_records(when=None):
    """Create one traffic record for every road, for the same cycle.

    One shared base percentage is generated first, then every road varies a
    little around it, so the five roads stay close together.
    """
    when = when or datetime.now()
    base_congestion = generate_base_congestion(when)

    return [
        generate_record(road_name, when, base_congestion)
        for road_name in ROADS
    ]


# ---------------------------------------------------------------------------
# Saving and loading records
# ---------------------------------------------------------------------------

def validate_record(record):
    """Validate and normalize a single traffic record dictionary.

    Returns a normalized copy of the record, or ``None`` if the record is
    missing required fields or contains invalid values.
    """
    if not isinstance(record, dict):
        return None

    try:
        timestamp = str(record["timestamp"]).strip()
        datetime.strptime(timestamp, TIMESTAMP_FORMAT)

        road_name = str(record["road_name"]).strip()
        if not road_name:
            return None

        vehicle_count = int(record["vehicle_count"])
        congestion = round(float(record["congestion_percentage"]), 1)
        if vehicle_count < 0 or not (0.0 <= congestion <= 100.0):
            return None

        expected_status = get_status(congestion)
        status = str(record.get("status", expected_status)).strip()
        if status != expected_status:
            status = expected_status

        return {
            "timestamp": timestamp,
            "road_name": road_name,
            "vehicle_count": vehicle_count,
            "congestion_percentage": congestion,
            "status": status,
        }
    except (KeyError, TypeError, ValueError):
        return None


def _load_existing_keys(filename):
    """Return a set of ``(timestamp, road_name)`` pairs already in ``filename``."""
    keys = set()
    if not os.path.exists(filename) or os.path.getsize(filename) == 0:
        return keys

    try:
        with open(filename, mode="r", newline="", encoding="utf-8") as csv_file:
            reader = csv.DictReader(csv_file)
            for row in reader:
                ts = (row.get("timestamp") or "").strip()
                road = (row.get("road_name") or "").strip()
                if ts and road:
                    keys.add((ts, road))
    except OSError as error:
        logger.warning("Could not read existing keys from %s: %s", filename, error)

    return keys


def append_records_to_csv(records, filename=CSV_FILE):
    """Validate and append records to the CSV file, avoiding duplicates.

    Creates the file (and parent directory if needed) with a CSV header when
    missing or empty. Returns the number of records actually written.
    """
    if not records:
        return 0

    parent_dir = os.path.dirname(filename)
    if parent_dir:
        try:
            os.makedirs(parent_dir, exist_ok=True)
        except OSError as error:
            logger.error("Could not create directory %s: %s", parent_dir, error)
            return 0

    existing_keys = _load_existing_keys(filename)
    seen_in_batch = set()
    valid_records = []

    for raw_record in records:
        normalized = validate_record(raw_record)
        if normalized is None:
            logger.warning("Skipping invalid traffic record: %s", raw_record)
            continue

        key = (normalized["timestamp"], normalized["road_name"])
        if key in existing_keys or key in seen_in_batch:
            logger.debug("Skipping duplicate traffic record for %s", key)
            continue

        seen_in_batch.add(key)
        valid_records.append(normalized)

    if not valid_records:
        return 0

    try:
        # Write the header only when the file is new or empty.
        file_is_empty = not os.path.exists(filename) or os.path.getsize(filename) == 0
        with open(filename, mode="a", newline="", encoding="utf-8") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=FIELDS)
            if file_is_empty:
                writer.writeheader()
            writer.writerows(valid_records)
            csv_file.flush()
    except OSError as error:
        logger.error("Failed to write records to %s: %s", filename, error)
        return 0

    return len(valid_records)


def read_records_from_csv(filename=CSV_FILE):
    """Read all valid records from the CSV file as a list of dictionaries.

    Malformed rows are skipped safely so one bad line does not break callers.
    Numbers are converted from text to ``int`` / ``float``.
    """
    if not os.path.exists(filename) or os.path.getsize(filename) == 0:
        return []

    records = []
    try:
        with open(filename, mode="r", newline="", encoding="utf-8") as csv_file:
            reader = csv.DictReader(csv_file)
            if not reader.fieldnames or not set(FIELDS).issubset(set(reader.fieldnames)):
                logger.warning("CSV file %s has missing or invalid headers.", filename)
                return []
            for line_num, row in enumerate(reader, start=2):
                normalized = validate_record(row)
                if normalized is None:
                    logger.warning("Skipping malformed CSV row %d in %s", line_num, filename)
                    continue
                records.append(normalized)
    except OSError as error:
        logger.error("Failed to read %s: %s", filename, error)
        return []

    return records


# ---------------------------------------------------------------------------
# Analysis
# ---------------------------------------------------------------------------

def _hour_of(record):
    """Return the hour (0-23) of a record's timestamp."""
    return datetime.strptime(record["timestamp"], TIMESTAMP_FORMAT).hour


def find_peak_traffic_hours(records=None, filename=CSV_FILE, top_n=3):
    """Find the busiest hours of the day.

    The congestion of every record is averaged per hour, then the busiest
    hours are returned first, like this:

        [{"hour": 18, "label": "18:00 - 19:00",
          "average_congestion": 84.2, "average_vehicles": 265}, ...]
    """
    if records is None:
        records = read_records_from_csv(filename)

    if not records:
        return []

    congestion_by_hour = defaultdict(list)
    vehicles_by_hour = defaultdict(list)

    for record in records:
        hour = _hour_of(record)
        congestion_by_hour[hour].append(record["congestion_percentage"])
        vehicles_by_hour[hour].append(record["vehicle_count"])

    peaks = []
    for hour, congestion_values in congestion_by_hour.items():
        peaks.append({
            "hour": hour,
            "label": f"{hour:02d}:00 - {(hour + 1) % 24:02d}:00",
            "average_congestion": round(
                sum(congestion_values) / len(congestion_values), 1
            ),
            "average_vehicles": int(
                round(sum(vehicles_by_hour[hour]) / len(vehicles_by_hour[hour]))
            ),
        })

    peaks.sort(key=lambda peak: peak["average_congestion"], reverse=True)
    return peaks[:top_n]


def get_latest_records(records=None, filename=CSV_FILE):
    """Return only the most recent sample (one record per road)."""
    if records is None:
        records = read_records_from_csv(filename)

    if not records:
        return []

    latest_timestamp = max(record["timestamp"] for record in records)
    return [
        record for record in records if record["timestamp"] == latest_timestamp
    ]


def find_congested_roads(records=None, filename=CSV_FILE, threshold=HEAVY_THRESHOLD):
    """Return the roads whose congestion is above ``threshold`` (80% by default).

    By default this looks at the newest sample in the CSV file, so the result
    describes the current situation rather than the whole history.
    """
    if records is None:
        records = get_latest_records(filename=filename)

    # Keep only the worst record per road, so each road appears once.
    congested_by_road = {}
    for record in records:
        if record["congestion_percentage"] <= threshold:
            continue
        current = congested_by_road.get(record["road_name"])
        if current is None or record["congestion_percentage"] > current["congestion_percentage"]:
            congested_by_road[record["road_name"]] = record

    congested = sorted(
        congested_by_road.values(),
        key=lambda record: record["congestion_percentage"],
        reverse=True,
    )
    return congested


# ---------------------------------------------------------------------------
# Running the simulator
# ---------------------------------------------------------------------------

def run_simulator(interval_seconds=SAMPLE_INTERVAL_SECONDS, rounds=None, filename=CSV_FILE):
    """Generate a new set of records every ``interval_seconds`` seconds.

    ``rounds`` limits how many samples are produced. ``None`` means "keep
    going until you stop it with Ctrl+C", which is what the dashboard needs.
    """
    completed = 0
    try:
        while rounds is None or completed < rounds:
            records = generate_all_records()
            append_records_to_csv(records, filename=filename)

            print(f"\n{records[0]['timestamp']}")
            for record in records:
                print(
                    f"  {record['road_name']:<16}"
                    f"{record['vehicle_count']:>5} vehicles   "
                    f"{record['congestion_percentage']:>5}%   "
                    f"{record['status']}"
                )

            completed += 1
            if rounds is not None and completed >= rounds:
                break
            time.sleep(interval_seconds)
    except KeyboardInterrupt:
        print("\nSimulator stopped.")

    return completed


def main():
    """Entry point when the file is run directly with ``python simulator.py``."""
    print("Intelligent Traffic Management Dashboard - traffic simulator")
    print(f"Roads: {', '.join(ROADS)}")
    print(f"Saving records to: {os.path.abspath(CSV_FILE)}")
    print(f"A new sample every {SAMPLE_INTERVAL_SECONDS} seconds. Press Ctrl+C to stop.")

    run_simulator()

    peaks = find_peak_traffic_hours()
    if peaks:
        print("\nPeak traffic hours so far:")
        for peak in peaks:
            print(
                f"  {peak['label']}: "
                f"{peak['average_congestion']}% average congestion"
            )


if __name__ == "__main__":
    main()

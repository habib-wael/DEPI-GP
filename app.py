"""
app.py
------
Flask REST API for the Intelligent Traffic Management System.

It reads traffic records from the CSV file written by ``simulator.py``
(default: ``traffic_data.csv``) and exposes REST endpoints plus Prometheus
metrics at ``/metrics``.

Run locally with:

    python app.py

Or in production with Gunicorn:

    gunicorn --bind 0.0.0.0:5000 --workers 2 app:app
"""

import csv
import logging
import os
import time
from collections import defaultdict

from flask import Flask, Response, g, jsonify, request
from flask_cors import CORS
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

from simulator import (
    FIELDS,
    ROADS,
    TIMESTAMP_FORMAT,
    validate_record,
)
from datetime import datetime

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# The CSV file written by simulator.py (configurable via environment variable).
CSV_FILE = os.getenv("CSV_FILE", "traffic_data.csv")

# Minimum number of records required before reporting peak-hour analytics.
MIN_RECORDS_FOR_PEAK_ANALYSIS = int(os.getenv("MIN_RECORDS_FOR_PEAK_ANALYSIS", "5"))

# ---------------------------------------------------------------------------
# Flask application & CORS
# ---------------------------------------------------------------------------

app = Flask(__name__)
CORS(app)

# ---------------------------------------------------------------------------
# Prometheus metrics (registered once at module import time)
# ---------------------------------------------------------------------------

TRAFFIC_CONGESTION_GAUGE = Gauge(
    "traffic_road_congestion_percentage",
    "Current traffic congestion percentage per road from the latest cycle",
    ["road_name"],
)

TRAFFIC_VEHICLE_COUNT_GAUGE = Gauge(
    "traffic_road_vehicle_count",
    "Current vehicle count per road from the latest cycle",
    ["road_name"],
)

TRAFFIC_TOTAL_RECORDS_GAUGE = Gauge(
    "traffic_records_total",
    "Total number of valid simulated traffic records in the CSV store",
)

API_REQUEST_COUNT = Counter(
    "traffic_api_requests_total",
    "Total number of HTTP requests handled by the Traffic API",
    ["method", "endpoint", "status"],
)

API_REQUEST_DURATION = Histogram(
    "traffic_api_request_duration_seconds",
    "HTTP request latency in seconds for the Traffic API",
    ["method", "endpoint"],
)


# ---------------------------------------------------------------------------
# Request instrumentation hooks
# ---------------------------------------------------------------------------

@app.before_request
def _start_request_timer():
    """Record the start time of the incoming request."""
    g._request_start_time = time.perf_counter()


@app.after_request
def _record_request_metrics(response):
    """Record Prometheus request count and duration for every response."""
    endpoint = request.url_rule.rule if request.url_rule else request.path
    if endpoint != "/metrics":
        API_REQUEST_COUNT.labels(
            method=request.method,
            endpoint=endpoint,
            status=str(response.status_code),
        ).inc()
        start_time = getattr(g, "_request_start_time", None)
        if start_time is not None:
            elapsed = time.perf_counter() - start_time
            API_REQUEST_DURATION.labels(
                method=request.method,
                endpoint=endpoint,
            ).observe(elapsed)
    return response


# ---------------------------------------------------------------------------
# CSV data loading & cycle helpers
# ---------------------------------------------------------------------------

def read_traffic_records(filename=None):
    """Read and validate traffic records from ``filename``.

    Returns a tuple ``(records, error)``:
    - ``records`` is a list of validated record dicts (empty list if the file
      does not exist or is empty), or ``None`` if an unexpected I/O error occurs.
    - ``error`` is a short message when ``records`` is ``None``, else ``None``.
    """
    filename = filename or CSV_FILE
    records = []
    try:
        with open(filename, mode="r", newline="", encoding="utf-8") as csv_file:
            reader = csv.DictReader(csv_file)
            if not reader.fieldnames:
                return [], None
            if not set(FIELDS).issubset(reader.fieldnames):
                logger.warning("CSV file %s has missing or invalid headers.", filename)
                return [], None

            for line_num, row in enumerate(reader, start=2):
                normalized = validate_record(row)
                if normalized is None:
                    logger.warning(
                        "Skipping malformed CSV row %d in %s", line_num, filename
                    )
                    continue
                records.append(normalized)
    except FileNotFoundError:
        return [], None
    except (OSError, UnicodeError, csv.Error) as error:
        logger.error("Failed to read %s: %s", filename, error)
        return None, "Traffic data could not be read."

    return records, None


def get_latest_cycle(records):
    """Return the records belonging to the latest complete traffic cycle.

    A complete cycle contains all configured roads (``ROADS``). If no complete
    cycle exists yet (e.g., partial initial write), falls back to the newest
    timestamp available.
    """
    if not records:
        return []

    by_timestamp = defaultdict(list)
    for record in records:
        by_timestamp[record["timestamp"]].append(record)

    expected_roads = set(ROADS)
    for timestamp in sorted(by_timestamp.keys(), reverse=True):
        cycle_records = by_timestamp[timestamp]
        cycle_roads = {r["road_name"] for r in cycle_records}
        if expected_roads.issubset(cycle_roads):
            # Deduplicate by road_name if any duplicate slipped into the CSV.
            deduped = {}
            for r in cycle_records:
                deduped[r["road_name"]] = r
            return list(deduped.values())

    # Fallback: return the newest timestamp's records if no complete cycle exists.
    newest_ts = max(by_timestamp.keys())
    return by_timestamp[newest_ts]


def get_alert_episodes(records, max_gap_seconds=15):
    """Build historical heavy-traffic episodes from complete per-road readings.

    A period begins at the first reading above 80%. Its end is the first
    adjacent non-heavy reading; a gap ends the period at its last Heavy row.
    All readings are used so durations do not depend on Heavy rows alone.
    """
    by_road = defaultdict(list)
    for record in records:
        by_road[record["road_name"]].append(record)

    episodes = []
    for road_name, road_records in by_road.items():
        active = None
        for record in sorted(road_records, key=lambda item: item["timestamp"]):
            timestamp = datetime.strptime(record["timestamp"], TIMESTAMP_FORMAT)
            is_heavy = record["congestion_percentage"] > 80.0

            if active is None:
                if is_heavy:
                    active = {
                        "road_name": road_name,
                        "start_timestamp": record["timestamp"],
                        "last_timestamp": record["timestamp"],
                        "last_time": timestamp,
                        "peak_congestion": record["congestion_percentage"],
                        "duration_seconds": 0,
                    }
                continue

            gap_seconds = (timestamp - active["last_time"]).total_seconds()
            adjacent = 0 <= gap_seconds <= max_gap_seconds
            if is_heavy and adjacent:
                active["duration_seconds"] += gap_seconds
                active["last_timestamp"] = record["timestamp"]
                active["last_time"] = timestamp
                active["peak_congestion"] = max(
                    active["peak_congestion"], record["congestion_percentage"]
                )
                continue

            end_timestamp = record["timestamp"] if not is_heavy and adjacent else active["last_timestamp"]
            if not is_heavy and adjacent:
                active["duration_seconds"] += gap_seconds
            episodes.append({
                "roadName": active["road_name"],
                "startTimestamp": active["start_timestamp"],
                "endTimestamp": end_timestamp,
                "peakCongestion": active["peak_congestion"],
                "durationMs": int(active["duration_seconds"] * 1000),
                "ongoing": False,
            })
            active = None
            if is_heavy:
                active = {
                    "road_name": road_name,
                    "start_timestamp": record["timestamp"],
                    "last_timestamp": record["timestamp"],
                    "last_time": timestamp,
                    "peak_congestion": record["congestion_percentage"],
                    "duration_seconds": 0,
                }

        if active is not None:
            episodes.append({
                "roadName": active["road_name"],
                "startTimestamp": active["start_timestamp"],
                "endTimestamp": active["last_timestamp"],
                "peakCongestion": active["peak_congestion"],
                "durationMs": int(active["duration_seconds"] * 1000),
                "ongoing": True,
            })

    return sorted(episodes, key=lambda item: item["endTimestamp"], reverse=True)


def _refresh_traffic_gauges(records):
    """Update Prometheus traffic gauges from the current CSV records."""
    TRAFFIC_TOTAL_RECORDS_GAUGE.set(len(records))
    latest_cycle = get_latest_cycle(records)
    for record in latest_cycle:
        road = record["road_name"]
        TRAFFIC_CONGESTION_GAUGE.labels(road_name=road).set(
            record["congestion_percentage"]
        )
        TRAFFIC_VEHICLE_COUNT_GAUGE.labels(road_name=road).set(
            record["vehicle_count"]
        )


# ---------------------------------------------------------------------------
# API endpoints
# ---------------------------------------------------------------------------

@app.get("/health")
def health():
    """Return application health status."""
    csv_available = os.path.exists(CSV_FILE) and os.path.getsize(CSV_FILE) > 0
    return jsonify({
        "status": "healthy",
        "data_file": CSV_FILE,
        "data_available": csv_available,
    }), 200


@app.get("/ready")
def readiness():
    """Require a readable traffic record before routing requests to this replica."""
    try:
        with open(CSV_FILE, newline="", encoding="utf-8") as stream:
            rows = csv.DictReader(stream)
            available = any(validate_record(row) is not None for row in rows)
    except (OSError, UnicodeError, csv.Error):
        available = False
    return jsonify({"ready": available}), 200 if available else 503


@app.get("/api/traffic")
def api_traffic():
    """Return traffic records as JSON with optional filtering and limit.

    Supported query parameters:
    - ``limit``: positive integer limiting the number of returned records
      (returns the most recent ``limit`` matching records).
    - ``road``: case-insensitive road name filter.
    - ``status``: case-insensitive traffic status filter (Normal/Moderate/Heavy).
    """
    limit_param = request.args.get("limit")
    limit = None
    if limit_param is not None:
        try:
            limit = int(limit_param)
            if limit <= 0:
                raise ValueError("limit must be positive")
        except ValueError:
            return jsonify({
                "error": "Query parameter 'limit' must be a positive integer."
            }), 400

    road_filter = request.args.get("road")
    status_filter = request.args.get("status")

    records, error = read_traffic_records()
    if records is None:
        return jsonify({"error": error}), 500

    filtered = records
    if road_filter:
        road_query = road_filter.strip().lower()
        filtered = [
            r for r in filtered
            if road_query in r["road_name"].lower()
        ]

    if status_filter:
        status_query = status_filter.strip().lower()
        filtered = [
            r for r in filtered
            if r["status"].lower() == status_query
        ]

    if limit is not None:
        filtered = filtered[-limit:]

    return jsonify(filtered), 200


@app.get("/api/traffic/summary")
def api_traffic_summary():
    """Return aggregated traffic statistics for the latest complete cycle."""
    records, error = read_traffic_records()
    if records is None:
        return jsonify({"error": error}), 500

    latest_cycle = get_latest_cycle(records)
    if not latest_cycle:
        return jsonify({
            "timestamp": None,
            "total_vehicle_count": 0,
            "average_congestion": 0.0,
            "normal_roads": 0,
            "moderate_roads": 0,
            "heavy_roads": 0,
            "total_roads": 0,
        }), 200

    total_vehicle_count = sum(r["vehicle_count"] for r in latest_cycle)
    average_congestion = round(
        sum(r["congestion_percentage"] for r in latest_cycle) / len(latest_cycle),
        1,
    )

    return jsonify({
        "timestamp": latest_cycle[0]["timestamp"],
        "total_vehicle_count": total_vehicle_count,
        "average_congestion": average_congestion,
        "normal_roads": sum(1 for r in latest_cycle if r["status"] == "Normal"),
        "moderate_roads": sum(1 for r in latest_cycle if r["status"] == "Moderate"),
        "heavy_roads": sum(1 for r in latest_cycle if r["status"] == "Heavy"),
        "total_roads": len(latest_cycle),
    }), 200


@app.get("/api/traffic/alerts")
def api_traffic_alerts():
    """Return active alerts for roads with Heavy congestion in the latest cycle."""
    records, error = read_traffic_records()
    if records is None:
        return jsonify({"error": error}), 500

    latest_cycle = get_latest_cycle(records)
    alerts = []
    for record in sorted(
        latest_cycle,
        key=lambda r: r["congestion_percentage"],
        reverse=True,
    ):
        if record["status"] == "Heavy":
            alerts.append({
                "road_name": record["road_name"],
                "congestion_percentage": record["congestion_percentage"],
                "status": record["status"],
                "message": (
                    f"Heavy traffic alert on {record['road_name']}: "
                    f"{record['congestion_percentage']}% congestion "
                    f"({record['vehicle_count']} vehicles)."
                ),
            })

    return jsonify(alerts), 200


@app.get("/api/traffic/alert-history")
def api_traffic_alert_history():
    """Return latest historical heavy-traffic episodes with real durations."""
    records, error = read_traffic_records()
    if records is None:
        return jsonify({"error": error}), 500

    try:
        limit = int(request.args.get("limit", "5"))
        if limit <= 0:
            raise ValueError
    except ValueError:
        return jsonify({"error": "Query parameter 'limit' must be a positive integer."}), 400

    return jsonify({"episodes": get_alert_episodes(records)[:limit]}), 200


@app.get("/api/traffic/peak-hours")
def api_traffic_peak_hours():
    """Analyze historical CSV data to identify peak congestion hour and busiest road."""
    records, error = read_traffic_records()
    if records is None:
        return jsonify({"error": error}), 500

    if len(records) < MIN_RECORDS_FOR_PEAK_ANALYSIS:
        return jsonify({
            "status": "insufficient_data",
            "message": (
                f"Insufficient historical data for peak-hour analysis "
                f"(found {len(records)} records, need at least {MIN_RECORDS_FOR_PEAK_ANALYSIS})."
            ),
            "peak_hour": None,
            "average_congestion": None,
            "busiest_road": None,
            "total_records_analyzed": len(records),
        }), 200

    congestion_by_hour = defaultdict(list)
    congestion_by_road = defaultdict(list)

    for record in records:
        hour = datetime.strptime(record["timestamp"], TIMESTAMP_FORMAT).hour
        congestion_by_hour[hour].append(record["congestion_percentage"])
        congestion_by_road[record["road_name"]].append(record["congestion_percentage"])

    hourly_stats = []
    for hour, values in congestion_by_hour.items():
        hourly_stats.append({
            "hour": hour,
            "label": f"{hour:02d}:00 - {(hour + 1) % 24:02d}:00",
            "average_congestion": round(sum(values) / len(values), 1),
            "sample_count": len(values),
        })
    hourly_stats.sort(key=lambda item: item["average_congestion"], reverse=True)

    busiest_road_name = max(
        congestion_by_road.keys(),
        key=lambda road: sum(congestion_by_road[road]) / len(congestion_by_road[road]),
    )
    busiest_road_avg = round(
        sum(congestion_by_road[busiest_road_name])
        / len(congestion_by_road[busiest_road_name]),
        1,
    )

    top_hour = hourly_stats[0]
    return jsonify({
        "status": "ok",
        "peak_hour": top_hour["label"],
        "peak_hour_number": top_hour["hour"],
        "average_congestion": top_hour["average_congestion"],
        "busiest_road": busiest_road_name,
        "busiest_road_average_congestion": busiest_road_avg,
        "total_records_analyzed": len(records),
        "hourly_breakdown": hourly_stats[:5],
    }), 200


@app.get("/metrics")
def metrics():
    """Expose Prometheus metrics for scraping."""
    records, _ = read_traffic_records()
    if records is not None:
        _refresh_traffic_gauges(records)
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)

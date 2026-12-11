import shutil
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import app
import simulator


class TrafficTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.csv = Path(temp.name) / "traffic.csv"
        setting = patch.object(app, "CSV_FILE", str(self.csv))
        setting.start()
        self.addCleanup(setting.stop)
        self.client = app.app.test_client()

    def test_generated_cycle_and_duplicate_write(self):
        rows = simulator.generate_all_records(datetime(2026, 12, 9, 10))
        self.assertEqual({r["road_name"] for r in rows}, set(simulator.ROADS))
        self.assertEqual(simulator.append_records_to_csv(rows, self.csv), 5)
        self.assertEqual(simulator.append_records_to_csv(rows, self.csv), 0)
        summary = self.client.get("/api/traffic/summary").get_json()
        self.assertEqual(summary["total_vehicle_count"], sum(r["vehicle_count"] for r in rows))
        self.assertEqual(summary["total_roads"], 5)

    def test_alert_boundaries(self):
        rows = simulator.generate_all_records()
        for row, percentage in zip(rows, [39.9, 40, 79.9, 80, 80.1]):
            row.update(congestion_percentage=percentage, status=simulator.get_status(percentage))
        self.assertEqual([r["status"] for r in rows], ["Normal", "Moderate", "Moderate", "Moderate", "Heavy"])
        simulator.append_records_to_csv(rows, self.csv)
        alerts = self.client.get("/api/traffic/alerts").get_json()
        self.assertEqual([alert["road_name"] for alert in alerts], [rows[-1]["road_name"]])

    def test_demo_peak_and_history(self):
        shutil.copyfile(Path(__file__).resolve().parents[1] / "sample_traffic_data.csv", self.csv)
        peak = self.client.get("/api/traffic/peak-hours").get_json()
        self.assertGreaterEqual(len(peak["hourly_breakdown"]), 2)
        self.assertEqual(peak["peak_hour_number"], 9)
        episodes = self.client.get("/api/traffic/alert-history").get_json()["episodes"]
        self.assertTrue(any(e["roadName"] == "October Road" and e["peakCongestion"] == 83.7 for e in episodes))

    def test_readiness_reflects_shared_data(self):
        self.assertEqual(self.client.get("/health").status_code, 200)
        self.assertEqual(self.client.get("/ready").status_code, 503)
        self.csv.write_text("timestamp,road_name\n")
        self.assertEqual(self.client.get("/ready").status_code, 503)
        shutil.copyfile(Path(__file__).resolve().parents[1] / "sample_traffic_data.csv", self.csv)
        self.assertEqual(self.client.get("/ready").status_code, 200)

    def test_empty_data_and_invalid_limit(self):
        self.assertEqual(self.client.get("/api/traffic/peak-hours").get_json()["status"], "insufficient_data")
        self.assertEqual(self.client.get("/api/traffic?limit=0").status_code, 400)

    def test_unreadable_csv_returns_json(self):
        self.csv.write_bytes(b"\xff\xfe")
        response = self.client.get("/api/traffic")
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.get_json(), {"error": "Traffic data could not be read."})
        self.assertEqual(self.client.get("/ready").status_code, 503)

"""Run an isolated Docker Compose acceptance check from a local developer account."""
import json
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]


def verify():
    project = "traffic-check-" + uuid.uuid4().hex[:12]
    env = dict(os.environ, TRAFFIC_HTTP_PORT="0", TRAFFIC_PYTHON_IMAGE=project + "-python:local")

    def compose(*args, capture=False):
        return subprocess.run(
            ["docker", "compose", "-f", str(ROOT / "docker-compose.yml"), "-p", project, *args],
            cwd=ROOT, env=env, check=True, stdout=subprocess.PIPE if capture else None, text=True
        ).stdout

    def dashboard_url():
        address = compose("port", "nginx", "8081", capture=True).strip()
        return "http://" + address

    def read(url):
        with urlopen(url, timeout=5) as response:
            return response.read()

    compose("config", "--quiet")
    subprocess.run(["docker", "version", "--format", "{{.Server.Version}}"], check=True)
    try:
        compose("up", "--build", "-d", "--wait", "--wait-timeout", "120")
        base = dashboard_url()
        if b"vehicle-count" not in read(base + "/"):
            raise ValueError("Dashboard HTML missing at the published port.")
        summary = base + "/api/traffic/summary"
        first = json.loads(read(summary))["timestamp"]
        for _ in range(20):
            time.sleep(1)
            latest = json.loads(read(summary))
            if latest["timestamp"] > first and latest["total_roads"] == 5:
                break
        else:
            raise ValueError("No new complete five-road cycle within 20 seconds.")
        stamp = latest["timestamp"]

        def cycle(url):
            return {r["road_name"]: r for r in json.loads(read(url + "/api/traffic")) if r["timestamp"] == stamp}

        before = cycle(base)
        if len(before) != 5 or sum(r["vehicle_count"] for r in before.values()) != latest["total_vehicle_count"]:
            raise ValueError("Traffic history and summary disagree.")
        print("Observed live cycle", stamp, "vehicles", latest["total_vehicle_count"], flush=True)
        compose("down")
        compose("up", "-d", "--wait", "--wait-timeout", "120")
        if cycle(dashboard_url()) != before:
            raise ValueError("Historical cycle changed after container recreation.")
    finally:
        compose("down", "--volumes", "--rmi", "all")
    return stamp


if __name__ == "__main__":
    try:
        timestamp = verify()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(f"Compose verification failed: {error}")
    print("PASS: proxy, live writer, five-road summary and volume persistence.", timestamp)

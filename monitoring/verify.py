"""Check the local monitoring stack, including a reversible scrape outage."""
import json
import math
from pathlib import Path
import subprocess
import time
from urllib.parse import urlencode


KUBECTL = ["kubectl", "--context", "docker-desktop", "-n", "traffic-dashboard"]
SERVICES = "/api/v1/namespaces/traffic-dashboard/services"
TEST_LABEL = "monitoring-acceptance"


def kubectl(*args):
    return subprocess.check_output([*KUBECTL, *args], text=True, timeout=20)


def read(service, path):
    return json.loads(kubectl("get", "--raw", f"{SERVICES}/{service}/proxy/{path}"))


def wait_for(description, predicate, timeout=180):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            print(description, flush=True)
            return
        time.sleep(5)
    raise RuntimeError(f"Timed out: {description}")


def query(expr):
    data = read("prometheus:http", "api/v1/query?" + urlencode({"query": expr}))
    return data["data"]["result"]


def api_up():
    return bool(query('up{job="traffic-api"} == 1'))


def rule_state():
    groups = read("prometheus:http", "api/v1/rules")["data"]["groups"]
    return next(rule["state"] for group in groups for rule in group["rules"]
                if rule["name"] == "TrafficApiUnavailable")


def patch(operations):
    kubectl("patch", "service", "backend-metrics", "--type=json",
            "-p", json.dumps(operations))


def verify():
    dashboard = read("grafana:http", "api/dashboards/uid/traffic-system")["dashboard"]
    expected = json.loads(Path(__file__).with_name("dashboard.json").read_text())
    assert len(dashboard["panels"]) == len(expected["panels"])
    datasource = read("grafana:http", "api/datasources/uid/traffic-prom")
    for panel in dashboard["panels"]:
        expr = panel["targets"][0]["expr"]
        path = f"api/datasources/proxy/{datasource['id']}/api/v1/query?"

        def has_data():
            result = read("grafana:http", path + urlencode({"query": expr}))
            return any(math.isfinite(float(row["value"][1]))
                       for row in result["data"]["result"])

        wait_for("Grafana received data: " + panel["title"], has_data)

    wait_for("Prometheus sees the API and the alert is inactive",
             lambda: api_up() and rule_state() == "inactive")
    service = json.loads(kubectl("get", "service", "backend-metrics", "-o", "json"))
    selector = service["spec"]["selector"]
    if selector != {"app": "backend"}:
        raise RuntimeError(f"Unexpected monitoring selector: {selector}")
    path = "/spec/selector/" + TEST_LABEL
    patch([{"op": "test", "path": "/spec/selector", "value": selector},
           {"op": "add", "path": path, "value": "isolated"}])
    try:
        wait_for("TrafficApiUnavailable reached FIRING", lambda: rule_state() == "firing")
        read("nginx:http", "api/traffic/summary")
        print("Application still serves traffic through Nginx", flush=True)
    finally:
        patch([{"op": "test", "path": path, "value": "isolated"},
               {"op": "remove", "path": path}])
    wait_for("Monitoring restored; alert returned to INACTIVE",
             lambda: api_up() and rule_state() == "inactive")
    print("PASS: Grafana panels, node and API metrics, live alert and recovery.")


if __name__ == "__main__":
    verify()

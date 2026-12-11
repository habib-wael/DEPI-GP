"""Build, deploy and verify the single-node Docker Desktop development stack."""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KUBE = ["kubectl", "--context", "docker-desktop", "--namespace", "traffic-dashboard"]


def run(args, *, capture=False, stdin=None):
    return subprocess.run(args, cwd=ROOT, check=True, text=True, input=stdin,
                          stdout=subprocess.PIPE if capture else None).stdout


def version():
    return run(["git", "rev-parse", "HEAD"], capture=True).strip()


def render(tag):
    with tempfile.TemporaryDirectory() as temp:
        base = Path(temp) / "k8s"
        shutil.copytree(ROOT / "k8s", base)
        with (base / "kustomization.yaml").open("a", encoding="utf-8") as stream:
            stream.write(f"\nimages:\n  - name: traffic-python\n    newTag: '{tag}'\n"
                         f"  - name: traffic-nginx\n    newTag: '{tag}'\n")
        return run(["kubectl", "kustomize", str(base)], capture=True)


def build(tag):
    for image, dockerfile in [("traffic-python", "Dockerfile"), ("traffic-nginx", "frontend.Dockerfile")]:
        run(["docker", "--context", "desktop-linux", "build", "-f", dockerfile,
             "-t", f"{image}:{tag}", "."])


def cluster_check():
    nodes = json.loads(run(KUBE + ["get", "nodes", "-o", "json", "--request-timeout=10s"], capture=True))["items"]
    if len(nodes) != 1 or not any(c["type"] == "Ready" and c["status"] == "True"
                                  for c in nodes[0]["status"]["conditions"]):
        raise ValueError("This local RWO deployment requires one Ready Docker Desktop node.")


def rollout(name):
    run(KUBE + ["rollout", "status", "deployment/" + name, "--timeout=180s"])


def deploy(tag):
    cluster_check()
    manifest = render(tag)
    # Validate admission and API schemas after the namespace exists.
    run(["kubectl", "--context", "docker-desktop", "apply", "-f", "k8s/namespace.yaml"])
    run(KUBE + ["apply", "--dry-run=server", "-f", "-"], stdin=manifest)
    run(KUBE + ["apply", "-f", "-"], stdin=manifest)
    for name in ("simulator", "backend", "nginx"):
        rollout(name)


def pods(app):
    items = json.loads(run(KUBE + ["get", "pods", "-l", "app=" + app, "-o", "json"], capture=True))["items"]
    return [p["metadata"]["name"] for p in items if not p["metadata"].get("deletionTimestamp")]


def proxy(path):
    return run(KUBE + ["exec", "deployment/nginx", "--", "wget", "-qO-",
                       "http://127.0.0.1:8081" + path], capture=True)


def verify():
    cluster_check()
    original = int(run(KUBE + ["get", "deployment/backend", "-o", "jsonpath={.spec.replicas}"], capture=True))
    autoscalers = json.loads(run(KUBE + ["get", "hpa", "-o", "json"], capture=True))["items"]
    if any(h["spec"]["scaleTargetRef"]["name"] == "backend" for h in autoscalers):
        raise ValueError("Run this manual scaling demo before enabling the optional backend HPA.")
    target = 3 if original != 3 else 2
    try:
        run(KUBE + ["scale", "deployment/backend", f"--replicas={target}"])
        rollout("backend")
        readers = pods("backend")
        if len(readers) != target or len(pods("simulator")) != 1:
            raise ValueError("Unexpected reader or writer count.")
        if "vehicle-count" not in proxy("/"):
            raise ValueError("Nginx did not serve the dashboard.")
        path = "/api/traffic/summary"
        start = json.loads(proxy(path))["timestamp"]
        for _ in range(12):
            time.sleep(2)
            latest = json.loads(proxy(path))
            if latest["timestamp"] > start and latest["total_roads"] == 5:
                break
        else:
            raise ValueError("No new five-road cycle reached Nginx.")
        stamp = latest["timestamp"]
        history = "/api/traffic?limit=360"
        def cycle(payload):
            return sorted((r for r in json.loads(payload) if r["timestamp"] == stamp), key=lambda r: r["road_name"])
        expected = cycle(proxy(history))
        if len({r["road_name"] for r in expected}) != 5 or len(expected) != 5 or sum(r["vehicle_count"] for r in expected) != latest["total_vehicle_count"]:
            raise ValueError("Proxied summary and history disagree.")
        query = f"import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:5000{history}', timeout=5).read().decode())"
        for name in readers:
            if cycle(run(KUBE + ["exec", name, "--", "python", "-c", query], capture=True)) != expected:
                raise ValueError(f"{name} returned a different traffic cycle.")
    finally:
        run(KUBE + ["scale", "deployment/backend", f"--replicas={original}"])
        rollout("backend")
    print(f"PASS: {target} API replicas, one writer, identical five-road cycle {stamp}, "
          f"{latest['total_vehicle_count']} vehicles. Restored {original} replica(s).")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", nargs="?", default="all", choices=["all", "render", "build", "deploy", "verify"])
    stage = parser.parse_args().stage
    if stage == "render":
        print(render(version()), end="")
        return
    if stage == "all":
        cluster_check()
    if stage in ("all", "build"):
        build(version())
    if stage in ("all", "deploy"):
        deploy(version())
    if stage in ("all", "verify"):
        verify()


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Kubernetes operation failed: {error}")

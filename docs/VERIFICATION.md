# Release verification

The application was exercised from the release source in an isolated workspace. The Windows smoke test used the locally bundled interpreter and Nginx binary, loopback ports and a temporary copy of the seed CSV. It started Flask and the simulator as separate processes.

| Check | Result |
|---|---|
| Application suite | Six tests passed. They cover duplicate suppression, the five-road summary, congestion boundaries, sample peak and alert history, readiness, invalid query limits and an unreadable CSV. |
| HTTP smoke test | All eight backend endpoints returned successful responses with valid sample data. Through Nginx, the HTML, CSS, application JavaScript, chart library and peak-hour route responded. The summary advanced to a new five-road observation after the simulator started. |
| Source and configuration | Python compilation and JavaScript syntax checks passed. Docker Compose rendered both the application and Jenkins definitions. Kustomize rendered the application and monitoring manifests. |
| Deployment evidence | The project records a successful GitHub checkout and local deployment on Jenkins build 5. Its Kubernetes verification records three API replicas returning one consistent cycle with a single writer. These are earlier host checks. This release did not rerun the pipeline, deploy Kubernetes or build container images. |
| AWS deployment | Terraform created four resources. Ansible's repeat run completed with zero changes, and the dashboard served a new five-road cycle on EC2. The [AWS acceptance record](AWS_ACCEPTANCE.md) gives the provisioning and application results. |

## Reproduce the checks

Use the environment and commands in the [README](../README.md). The following static checks work without applying the manifests:

```sh
python -m compileall -q app.py simulator.py scripts jenkins monitoring tests
node --check frontend/script.js
docker compose config --quiet
docker compose -f jenkins/compose.yml config --quiet
kubectl kustomize k8s
kubectl kustomize monitoring
```

For a live demonstration, open the dashboard, observe a timestamp change and compare the road count against `/api/traffic/summary`. Use a complete five-road cycle for comparisons. The [Kubernetes](KUBERNETES.md) and [monitoring](MONITORING.md) guides describe the separate deployment and recovery tests.

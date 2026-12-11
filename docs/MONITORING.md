# Local Kubernetes monitoring

Apply the monitoring stack after the application has rolled out in the Docker Desktop cluster. Run these commands from the project root.

```powershell
kubectl --context docker-desktop apply -k monitoring
kubectl --context docker-desktop -n traffic-dashboard rollout status deployment/prometheus
kubectl --context docker-desktop -n traffic-dashboard rollout status deployment/grafana
kubectl --context docker-desktop -n traffic-dashboard rollout status daemonset/node-exporter
python monitoring/verify.py
```

Prometheus discovers ready backend replicas by DNS and scrapes each replica every ten seconds. Node Exporter exposes CPU and memory for the Linux node inside Docker Desktop. The dashboard also shows backend process CPU and resident memory, reachable replicas, request rate, latency and HTTP 5xx rate. CPU and request rates use two-minute windows. Prometheus stores up to three days of history with a 700 MB retention target on a dedicated volume. Grafana loads its dashboard and data source from versioned configuration at startup.

To view the dashboard, keep this command running in PowerShell and open http://127.0.0.1:3000/d/traffic-system in the browser:

```powershell
kubectl --context docker-desktop -n traffic-dashboard port-forward --address 127.0.0.1 svc/grafana 3000:3000
```

For Prometheus targets or alerts, run the following in a second window, then open http://127.0.0.1:9090/targets or http://127.0.0.1:9090/alerts:

```powershell
kubectl --context docker-desktop -n traffic-dashboard port-forward --address 127.0.0.1 svc/prometheus 9090:9090
```

Both services are internal to the cluster. The local Grafana dashboard allows anonymous viewing. Stop a port-forward with Ctrl+C. The Kubernetes workloads continue running.

## Acceptance test

The verifier uses kubectl with the docker-desktop context. It checks the dashboard through Grafana's HTTP API and runs each panel query through its configured data source. It then temporarily adds an unmatched selector to the dedicated backend-metrics Service. Prometheus loses its API scrape targets and the TrafficApiUnavailable rule fires after its 30-second hold. The test reads the application summary through Nginx while the alert is firing, restores the monitoring selector and requires the alert to clear. Allow extra time for DNS and rule evaluation. The application Service, replica counts and traffic data are untouched. If the verifier is forcibly terminated during the outage simulation, reapply the intended selector:

```powershell
kubectl --context docker-desktop -n traffic-dashboard set selector service/backend-metrics app=backend
```

NodeMemoryHigh is a separate warning for node memory usage above 90% for five minutes. The traffic dashboard's congestion alerts describe road conditions and use the application's own thresholds.

# Traffic Dashboard

## Portable Windows bundle

Extract the complete release and double-click START_DASHBOARD.bat. It uses runtime/python/python.exe and nginx/nginx.exe in this folder, seeds a missing traffic_data.csv, starts one simulator, and opens the dashboard. STOP_DASHBOARD.bat stops the recorded services. Keep the runtime folder while services are active. For a terminal or automated run use `./START_DASHBOARD.bat -NoBrowser` in PowerShell. Startup prints the selected URL (normally http://127.0.0.1:8081/). Nginx diagnostics are under nginx/logs. Source edits in frontend/ are served directly by nginx/nginx.conf.template. Refresh the browser after editing. The extra nginx/html directory in older bundles is unused.

## Source checkout

The Git checkout contains the editable sources. The portable executables are included in the Windows distribution. From a clean checkout use Docker Compose or install Python dependencies into a virtual environment for development.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m unittest discover -s tests -v
```

In the portable distribution run `.\runtime\python\python.exe -m unittest discover -s tests -v`. Tests use temporary CSV files. For direct API development start app.py and simulator.py in separate terminals using the same Python environment and working directory. The API listens on port 5000 by default.

## Data and demo

Each simulator cycle writes five roads at a common timestamp every five seconds. Normal is below 40%, Moderate is 40% through 80% inclusive, and Heavy is above 80%. The dashboard polls every five seconds. A stopped writer should produce Delayed once no new timestamp has arrived for 15 seconds and the next poll has completed. The seed includes 07:00 and 09:00 observations plus an October Road episode peaking at 83.7%. Existing live CSV data is preserved. Peak hours describe observed data.

## Docker Compose

From the source root with Docker Engine running, execute `docker compose up --build -d`, then `docker compose ps`. Open http://127.0.0.1:8081/ and check /api/traffic/summary twice at least six seconds apart. The timestamp should advance. The Python image builds once for backend and simulator. Docker seeds a fresh named volume from /data in the image. Only the simulator mounts the CSV volume read-write. Keep one simulator instance. Nginx builds the frontend into its own image and proxies /api/ to backend:5000 using nginx.container.conf at the project root. The backend exposes /health and /metrics internally.

For the persistence check, record a timestamp from /api/traffic, use `docker compose down` and `docker compose up -d`, then check that this historical timestamp still exists. The named volume persists across those commands. Rebuild after source changes. Container runtime verification status is recorded in PROJECT_STATUS.md.

For an isolated end-to-end check from Windows PowerShell in the portable project folder, run `.\runtime\python\python.exe -B tests\verify_compose.py`. A source checkout can use `python tests/verify_compose.py` with Python 3 and Docker Compose. The test builds a separate Compose project, checks that new traffic arrives through Nginx and verifies that the same five records survive container recreation. It removes the temporary project's containers, images and volume on exit. A successful run ends with PASS and the timestamp of the verified cycle.

## Kubernetes and Jenkins

See [the single-node deployment and acceptance guide](docs/KUBERNETES.md).

For the CI controller, Windows agent and SCM-trigger demonstration, see [Local Jenkins CI/CD](docs/JENKINS.md).

For the local Grafana system dashboard, Prometheus alerts and repeatable monitoring acceptance test, see [Monitoring](docs/MONITORING.md).

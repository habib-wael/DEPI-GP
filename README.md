# Intelligent Traffic Management Dashboard

**Digital Egypt Pioneers Initiative · DevOps · MNF5_SWD1_S1**

The dashboard follows five simulated roads. A Python simulator writes one traffic cycle to CSV, Flask calculates congestion and peak hours, and Nginx serves an interactive view of the results. The deployment demonstrates how several API replicas can read the same observations while one simulator keeps writing.

[Open the live traffic dashboard on AWS](https://44.203.9.86/)

## Start here

| What would you like to do? | Where to go |
| --- | --- |
| Run the dashboard on your computer | [Quick start with Docker Compose](#run-the-dashboard) |
| Understand a file or find where to make a change | [File-by-file repository guide](docs/FILE_GUIDE.md) |
| Review the graduation submission | [Proposal](docs/submission/Project_Proposal.pdf) · [Report](docs/submission/Project_Report.pdf) · [Presentation](docs/submission/Project_Presentation.pptx) · [Infographic preview](docs/submission/Project_Infographic.png) · [Editable infographic](docs/submission/Project_Infographic.pptx) |
| Check the DEPI requirements against the evidence | [Committee review](docs/FINAL_REVIEW.md) |
| Review what the team tested | [Application, Jenkins and Kubernetes results](docs/VERIFICATION.md) · [Live AWS deployment results](docs/AWS_ACCEPTANCE.md) |

The private **development repository** is the source Jenkins checks out. The **graduation repository** is the link for DEPI evaluators. Both carry the project files and documentation. [Development repository](https://github.com/ziadwaleed1/intelligent-traffic-dashboard) · [Graduation repository](https://github.com/habib-wael/DEPI-GP)

## Run the dashboard

Install Git and Docker with the Compose v2 plugin. On Windows, start Docker Desktop in Linux container mode. From the repository root, run:

```sh
docker compose up --build -d --wait
docker compose ps
```

Open **http://127.0.0.1:8081/**. Select a road to inspect its history, or open the alert history and replay an episode. The dashboard polls every five seconds. Check the proxied JSON at **http://127.0.0.1:8081/api/traffic/summary**. Stop the application with `docker compose down`. The named volume retains the CSV across container recreation.

Compose needs no credentials. To change the host port, copy [.env.example](.env.example) to `.env` and set `TRAFFIC_HTTP_PORT`. The Compose file also accepts `TRAFFIC_PYTHON_IMAGE` as the local image tag shared by the writer and API. The portable Windows distribution supplies the interpreter and Nginx executable used by `START_DASHBOARD.bat` and `STOP_DASHBOARD.bat`. A Git checkout contains their source and configuration. Use Compose for a self-contained build from a fresh clone.

## How a reading reaches the browser

```mermaid
flowchart TD
  W["Python simulator"] -->|appends one row per road| V[("Shared CSV volume")]
  V -->|read-only mount| A["Flask API"]
  B["Browser"] -->|static assets and /api requests| N["Nginx"]
  N -->|/api/| A
  P["Prometheus"] -->|scrapes each API replica| A
  P -->|scrapes host metrics| E["Node Exporter"]
  G["Grafana"] -->|queries| P
```

The simulator generates a timestamped cycle for Cairo, Giza, Nasr City, October and Haram roads. Counts reflect the configured road capacities and simulated congestion. Readings below 40% are **Normal**, 40% through 80% are **Moderate**, and readings above 80% are **Heavy**. The API groups readings by timestamp and prefers a complete five-road cycle for the summary. The browser checks the cycle before updating the overview.

Peak-hour analysis groups retained observations by hour. Historical alerts group consecutive Heavy readings by road and break episodes across sampling gaps. These calculations describe the stored simulation. The project makes no claim to predict real city traffic.

<details>
<summary>View the graduation infographic</summary>

![Project infographic showing the traffic data path, a sample reading, and the deployment and monitoring components](docs/submission/Project_Infographic.png)

</details>

## API and observability

| Endpoint | Purpose |
|---|---|
| `/api/traffic` | Reading history with optional `road`, `status` and positive `limit` filters |
| `/api/traffic/summary` | Current cycle, total vehicles, road count and congestion summary |
| `/api/traffic/alerts` | Roads above the Heavy threshold |
| `/api/traffic/alert-history` | Historical congestion episodes for inspection and replay |
| `/api/traffic/peak-hours` | Observed peak hour and hourly congestion breakdown |
| `/health` | Backend liveness and data-file availability |
| `/ready` | Traffic-data readiness, HTTP 503 until a valid row is readable |
| `/metrics` | Prometheus HTTP, process and traffic metrics |

The last three endpoints belong to the backend. The default Nginx configuration forwards `/api/` and serves the frontend on other paths. Kubernetes and Prometheus reach the backend directly.

## Deployment and operations

| Component | Implementation and operating guide |
|---|---|
| Application | [Simulator](simulator.py), [Flask API](app.py), [sample CSV](sample_traffic_data.csv) and [frontend](frontend/). The browser renders its charts with the vendored Chart.js distribution. |
| Containers | [Compose](docker-compose.yml) runs the writer, Gunicorn API and Nginx. The writer and API share one Python image. Only Nginx publishes an application port. |
| Kubernetes | [Manifests](k8s/) and [deployment guide](docs/KUBERNETES.md). The supported demonstration uses Docker Desktop, a single node and shared ReadWriteOnce storage. Only the API scales horizontally. |
| Continuous delivery | The [Jenkinsfile](Jenkinsfile) checks out the selected revision on the Windows agent, runs tests, builds revision-tagged images, deploys locally, verifies scaling and archives evidence. [Jenkins setup](docs/JENKINS.md) |
| Monitoring | [Prometheus and Grafana configuration](monitoring/) includes API discovery, alert rules, Node Exporter and a provisioned dashboard. [Monitoring guide](docs/MONITORING.md) |
| AWS deployment | Terraform provisioned an Ubuntu EC2 instance and private S3 report storage. Ansible prepared the host, then Docker Compose ran the dashboard. The public HTTPS proxy serves live five-road readings from EC2. [Cloud runbook](docs/CLOUD.md) · [AWS acceptance results](docs/AWS_ACCEPTANCE.md) |

## Test from a fresh checkout

With Python 3.12 in an activated virtual environment, run from the repository root:

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
docker compose config --quiet
```

With the Docker Engine running, `python tests/verify_compose.py` starts an isolated Compose project and checks the proxy, fresh five-road readings and history after recreation. For the Kubernetes acceptance test, prerequisites and monitoring procedure, follow the operating guides above. See the [verification record](docs/VERIFICATION.md) for the scope of the release checks.

## Limitations and next steps

The CSV retains all observations and several queries scan the file. Indexed storage and a retention policy are candidates for sustained workloads. The public dashboard displays synthetic traffic for anonymous viewing. The project has no operator login or access-control workflow for private traffic data. The optional HPA manifest requires a functioning metrics API and a separate load test. The EC2 public HTTPS proxy forwards approved requests to the loopback application port. The public address depends on the instance retaining its IP.

## Team and licensing

DEPI DevOps group **MNF5_SWD1_S1**

| Member | Responsibility |
|---|---|
| Habib Wael Soliman | Team leader and presenter; Docker, Compose and Kubernetes |
| Ahmed Mohamed Mohamed Wally | Frontend and dashboard interactions |
| Mohamed Fathalla Abbas Ramadan | Backend API, simulator and CSV handling |
| Hani Samir Elsaid Hassan | AWS cloud, Terraform and Ansible |
| Ziad Waleed Rafaat Sayed | Jenkins CI/CD pipeline and monitoring |

The team has not selected a project-wide license. The vendored chart library retains its [Chart.js license](frontend/vendor/Chart.js-LICENSE.md).

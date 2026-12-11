# Reading the repository

Use this index when you know what you want to change or inspect. Paths are relative to the repository root. To follow one traffic reading through the system, start with `simulator.py`, then read `app.py` and `frontend/script.js`. To reproduce the demonstration, start with the root README.

## Getting started and academic submission

| File | What to look here for |
| --- | --- |
| [README.md](../README.md) | Start here for the project overview, local launch commands, API endpoints and links to the deployment evidence. |
| [docs/FILE_GUIDE.md](../docs/FILE_GUIDE.md) | This index maps each tracked file to its purpose and groups related files by task. |
| [docs/project_requirement.png](../docs/project_requirement.png) | Original assignment specifying the ten required deliverables. Use it to compare the implementation with the brief. |
| [docs/submission/Project_Report.pdf](../docs/submission/Project_Report.pdf) | Academic report covering requirements, design, implementation and testing. |
| [docs/submission/Project_Presentation.pptx](../docs/submission/Project_Presentation.pptx) | Team presentation for the project defense. |
| [docs/submission/Project_Infographic.png](../docs/submission/Project_Infographic.png) | Single-slide overview for a quick visual introduction or booklet submission. |
| [docs/submission/Project_Infographic.pptx](../docs/submission/Project_Infographic.pptx) | Editable PowerPoint version of the infographic. |

## Traffic data, API and browser

| File | What to look here for |
| --- | --- |
| [simulator.py](../simulator.py) | Generates a timestamped reading for each of five roads and writes the readings to CSV. Start here to understand vehicle counts and congestion thresholds. |
| [sample_traffic_data.csv](../sample_traffic_data.csv) | Seed readings used for startup and tests. Rows show the format the simulator writes and the API reads. |
| [app.py](../app.py) | Flask service that reads and validates rows, selects a traffic cycle, computes peak hours and alert episodes, and exposes health and metrics endpoints. |
| [requirements.txt](../requirements.txt) | Python package requirements for the API, instrumentation and Gunicorn server. |
| [frontend/index.html](../frontend/index.html) | Dashboard page structure, including the road overview, charts and alert views. |
| [frontend/style.css](../frontend/style.css) | Dashboard layout, typography, congestion indicators and responsive styles. |
| [frontend/script.js](../frontend/script.js) | Polls the API, updates the dashboard, and handles road selection and replaying alert episodes. |
| [frontend/vendor/chart.umd.min.js](../frontend/vendor/chart.umd.min.js) | Bundled Chart.js distribution that draws the dashboard charts without a browser-side download. |
| [frontend/vendor/Chart.js-LICENSE.md](../frontend/vendor/Chart.js-LICENSE.md) | License accompanying the bundled Chart.js code. |

## Build and run with Docker Compose

| File | What to look here for |
| --- | --- |
| [docker-compose.yml](../docker-compose.yml) | Defines the simulator, API and Nginx services, their startup dependencies, the shared CSV volume and the loopback web port. |
| [Dockerfile](../Dockerfile) | Builds the Python image used by the API and simulator. The API runs with Gunicorn and Compose overrides the command for the writer. |
| [frontend.Dockerfile](../frontend.Dockerfile) | Builds the Nginx image with the frontend files and container proxy configuration. |
| [nginx.container.conf](../nginx.container.conf) | Serves the static dashboard and forwards browser requests under `/api/` to the backend container. |
| [.env.example](../.env.example) | Optional Compose settings for the local HTTP port and the shared Python image tag. Copy to `.env` to override defaults. |
| [.dockerignore](../.dockerignore) | Limits what Docker can copy from the project into the application images. |
| [.gitignore](../.gitignore) | Keeps local environments, generated files and operational state out of Git. |

## Run the portable Windows bundle

| File | What to look here for |
| --- | --- |
| [README_AR.txt](../README_AR.txt) | Arabic launch and shutdown instructions for the portable Windows distribution. |
| [HANDOFF.md](../HANDOFF.md) | Operator notes for the portable bundle, direct Python development and the local demonstration. |
| [START_DASHBOARD.bat](../START_DASHBOARD.bat) | Windows entry point that invokes the portable dashboard launcher. |
| [STOP_DASHBOARD.bat](../STOP_DASHBOARD.bat) | Windows entry point that asks the launcher to stop the dashboard services it started. |
| [dashboard.ps1](../dashboard.ps1) | Selects ports, starts and records the portable processes, checks readiness and stops the recorded services. |
| [nginx/nginx.conf.template](../nginx/nginx.conf.template) | Windows proxy template. The launcher fills in the chosen dashboard and API ports before starting Nginx. |

## Continuous delivery with Jenkins

| File | What to look here for |
| --- | --- |
| [docs/JENKINS.md](../docs/JENKINS.md) | Setup and demonstration guide for the local controller, Windows agent and pipeline. |
| [Jenkinsfile](../Jenkinsfile) | Pipeline definition. Jenkins checks out the configured source, runs tests, builds images, deploys to the local cluster and verifies API scaling. |
| [START_JENKINS.bat](../START_JENKINS.bat) | Windows shortcut for starting the Jenkins environment. |
| [CONNECT_JENKINS_AGENT.bat](../CONNECT_JENKINS_AGENT.bat) | Windows shortcut for connecting the build agent to the controller. |
| [LINK_JENKINS_GITHUB.bat](../LINK_JENKINS_GITHUB.bat) | Starts the interactive helper for linking the Jenkins job to the source repository on GitHub. |
| [jenkins/compose.yml](../jenkins/compose.yml) | Runs the controller and the read-only Git sidecar for the local setup. |
| [jenkins/Dockerfile](../jenkins/Dockerfile) | Builds the Jenkins controller image with its plugins and initialization script. |
| [jenkins/bootstrap.groovy](../jenkins/bootstrap.groovy) | Initializes the local pipeline job and Windows agent definitions when needed. |
| [jenkins/start.ps1](../jenkins/start.ps1) | Checks Docker Desktop, starts the Jenkins Compose project and waits for the controller. |
| [jenkins/connect-agent.ps1](../jenkins/connect-agent.ps1) | Prepares Java and the Jenkins agent JAR, then connects the Windows agent. |
| [jenkins/link_github.py](../jenkins/link_github.py) | Configures the job to read its Jenkinsfile from the development repository using Jenkins-managed credentials. |

## Kubernetes deployment and scaling

| File | What to look here for |
| --- | --- |
| [docs/KUBERNETES.md](../docs/KUBERNETES.md) | Operating guide for deploying and testing the single-node Docker Desktop cluster. |
| [VERIFY_KUBERNETES.bat](../VERIFY_KUBERNETES.bat) | Runs the local deployment and verification script on Windows and captures its console output. |
| [scripts/local_kubernetes.py](../scripts/local_kubernetes.py) | Builds images, deploys the local stack and checks the proxy, single writer and consistency across API replicas. |
| [k8s/kustomization.yaml](../k8s/kustomization.yaml) | Lists the application resources Kustomize should render together. |
| [k8s/namespace.yaml](../k8s/namespace.yaml) | Creates the namespace that groups the traffic application resources. |
| [k8s/data.yaml](../k8s/data.yaml) | Requests the persistent volume claim used to share CSV data on the demonstration node. |
| [k8s/simulator.yaml](../k8s/simulator.yaml) | Runs the simulator as the writer to the shared traffic volume. |
| [k8s/backend.yaml](../k8s/backend.yaml) | Defines the API Deployment and Service. Inspect this file for replica settings, probes and the data mount. |
| [k8s/nginx.yaml](../k8s/nginx.yaml) | Defines the frontend proxy Deployment and its Kubernetes Service. |
| [k8s/optional/backend-hpa.yaml](../k8s/optional/backend-hpa.yaml) | Optional CPU-based HorizontalPodAutoscaler for the API. It requires a metrics API and is separate from the demonstrated manual scaling test. |

## Monitoring and alerts

| File | What to look here for |
| --- | --- |
| [docs/MONITORING.md](../docs/MONITORING.md) | Explains how to open Prometheus and Grafana, check targets and exercise the availability alert. |
| [monitoring/kustomization.yaml](../monitoring/kustomization.yaml) | Assembles the monitoring stack and generates ConfigMaps from the Prometheus and Grafana configuration files. |
| [monitoring/stack.yaml](../monitoring/stack.yaml) | Defines the Kubernetes workloads, services and storage used by the monitoring stack, including Node Exporter. |
| [monitoring/prometheus.yml](../monitoring/prometheus.yml) | Defines how Prometheus finds and scrapes metrics targets and loads the alert rules. |
| [monitoring/alert-rules.yml](../monitoring/alert-rules.yml) | Defines the API unavailability and high node memory alerts and how long each condition must persist. |
| [monitoring/datasource.yml](../monitoring/datasource.yml) | Registers Prometheus as Grafana's default data source. |
| [monitoring/provider.yml](../monitoring/provider.yml) | Tells Grafana where to load provisioned dashboard definitions. |
| [monitoring/dashboard.json](../monitoring/dashboard.json) | Defines the Grafana panels and PromQL queries for API traffic, availability, latency and host or process resources. |
| [monitoring/verify.py](../monitoring/verify.py) | Exercises monitoring locally, including a temporary scrape outage and recovery. |

## AWS provisioning and host preparation

| File | What to look here for |
| --- | --- |
| [docs/CLOUD.md](../docs/CLOUD.md) | Runbook for validating configuration, reviewing the Terraform plan and using Ansible to prepare an Ubuntu host. |
| [docs/AWS_ACCEPTANCE.md](../docs/AWS_ACCEPTANCE.md) | Observed cloud results: four resources created, two Ansible recaps and a new five-road cycle served by Nginx on EC2. |
| [terraform/main.tf](../terraform/main.tf) | Defines AWS inputs, subnet and Ubuntu image lookups, the EC2 host, restricted SSH security group, private reports bucket and outputs. |
| [terraform/.terraform.lock.hcl](../terraform/.terraform.lock.hcl) | Records the selected AWS provider version and checksums for repeatable initialization. |
| [terraform/terraform.tfvars.example](../terraform/terraform.tfvars.example) | Template for the region, public subnet, key pair name and operator IPv4 CIDR. |
| [ansible/inventory.ini.example](../ansible/inventory.ini.example) | Template identifying the dashboard host and SSH user for the playbook. |
| [ansible/playbook.yml](../ansible/playbook.yml) | Installs Docker, Compose and Git on Ubuntu, prepares the application directory and checks the installed tools. |
| [VERIFY_CLOUD_CONFIG.bat](../VERIFY_CLOUD_CONFIG.bat) | Windows entry point for the Terraform and Ansible configuration checks. |
| [scripts/verify_cloud_config.py](../scripts/verify_cloud_config.py) | Runs Terraform formatting, initialization and validation in Docker, invokes the Ansible syntax check, and logs results. |
| [VERIFY_ANSIBLE.bat](../VERIFY_ANSIBLE.bat) | Runs the playbook syntax check in a temporary Ubuntu container independently of Terraform. |

## Application tests and release evidence

| File | What to look here for |
| --- | --- |
| [tests/test_traffic.py](../tests/test_traffic.py) | Unit tests for generated readings, congestion classification, cycle selection, history and API behavior with incomplete or unreadable data. |
| [tests/verify_compose.py](../tests/verify_compose.py) | Starts an isolated Compose project and checks the proxy, a fresh five-road cycle and data persistence after container recreation. |
| [docs/VERIFICATION.md](../docs/VERIFICATION.md) | Results and reproduction commands for the application and local deployment checks. Read the AWS acceptance record for the subsequent EC2 exercise. |

## Maintainer and planning records

| File | What to look here for |
| --- | --- |
| [AGENTS.md](../AGENTS.md) | Working instructions for contributors using coding agents. Points to the project constraints and records. |
| [docs/Guide.txt](../docs/Guide.txt) | Project brief and working instructions, including the chosen stack and implementation phases. |
| [PROJECT_AUDIT.md](../PROJECT_AUDIT.md) | Initial assessment of the Windows application and the gaps identified at that stage. |
| [PROJECT_STATUS.md](../PROJECT_STATUS.md) | Requirements and ownership tracker from development. Consult the release and cloud verification records for tested outcomes. |
| [PROJECT_CHANGELOG.md](../PROJECT_CHANGELOG.md) | Development change record explaining fixes and integration decisions. |

## Committee handover

- [Final review](FINAL_REVIEW.md) maps the brief and academic guidelines to evidence.
- [Graduation proposal](submission/Project_Proposal.pdf) defines the project scope, deliverables and team milestones.
- [Public HTTPS helper](../scripts/public_https_host.sh) configures the Ubuntu demo proxy and the certificate reload hook. The [cloud guide](CLOUD.md) gives the prerequisites.

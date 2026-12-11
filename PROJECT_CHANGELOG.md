# Project changelog
## 2026-12-10 | Requirements audit
Created AGENTS.md, PROJECT_AUDIT.md, PROJECT_STATUS.md and PROJECT_CHANGELOG.md. Compared the Windows project with all ten image requirements. Executed fixture, proxy and rendered browser checks on disposable CSV data. See PROJECT_AUDIT.md for commands, observed results, gaps and untested paths. Application source and deployment behavior unchanged.

## 2026-12-10 | Local baseline and Compose preparation
- START_DASHBOARD.bat and STOP_DASHBOARD.bat now call dashboard.ps1. It serializes lifecycle changes, records executable identity via the expected bundle path and process start time, probes bindable ports, and checks proxied readiness.
- nginx/nginx.conf.template serves frontend/ directly. HANDOFF.md covers the actual startup paths and source checkout. sample_traffic_data.csv now includes a second hour; the working CSV was preserved.
- Four unittest cases passed using the bundled Python. In an isolated bundle, two starts reused one simulator; Edge showed three successive timestamps in the same tab, then Delayed after the writer stopped. Stop/start/stop succeeded and a live unrelated PID survived a stale-state stop test.
- Added Dockerfile updates, frontend.Dockerfile, docker-compose.yml and ignore rules. YAML service names and file references checked. Docker Engine runtime verification awaits host restart. No image build or deployment claimed.
- Initialized local Git main using the existing author configuration. Included project reference documents under docs/. Built and integrity-checked a separate portable Windows ZIP. No external Git publication.

## Compose preflight and requirements recheck
Verified Compose configuration with the installed CLI, reran the four data tests, checked local frontend assets, seven Flask routes and three metric families. Verified Git tracks source, launch scripts and Compose configuration. Requirement 10 passes the local repository criterion in the reference image; no Git remote configured.
Added tests/verify_compose.py and optional port/image overrides in docker-compose.yml for isolated runtime verification. Each run uses a unique project, volume, image tag and dynamic loopback port. The check compares a new five-road cycle before and after container recreation. The desktop-linux and default pipes denied access in the session and the build failed at the Buildx lock. Runtime evidence pending host execution.

## Host Compose acceptance passed
Reviewed the user-supplied PowerShell transcript for tests/verify_compose.py. The host built both images, served the dashboard and API, observed a new five-road cycle with 1,506 vehicles, and verified historical records after container recreation. Test cleanup completed and the script printed PASS. Updated requirements 1, 4 and 7 in PROJECT_STATUS.md.

## Local Kubernetes manifests and Jenkins handoff
Added k8s/ with a namespace, ConfigMap, PVC, three deployments, two services and optional HPA. Added /ready to app.py, a regression test, scripts/local_kubernetes.py, VERIFY_KUBERNETES.bat and docs/KUBERNETES.md. Added Jenkinsfile for the same build/deploy/verify commands.
Five application tests passed; kubectl kustomize rendered eight base objects. Checked selectors, service ports, config references, probe presence, image substitutions, claim/mount modes and autoscaler target. Docker Compose config passed. The cluster preflight stopped before deployment because this session has no docker-desktop context. Docker Desktop status IPC returned access denied. Live Kubernetes, HPA and Jenkins runs remain unverified.
The Windows verification launcher now retains its latest console output and supports a verify-only run. An earlier closed console supplied no acceptance result.

## Host Kubernetes acceptance passed
Verified kubernetes-last-run.txt from the Windows host. Both images built, server-side validation passed, and all three deployments rolled out. At cycle 2026-12-10 18:23:28, three API replicas returned identical five-road data totaling 1,486 vehicles with one simulator. Restoration to one backend replica succeeded. Marked requirement 5 PASSED for manual scaling. Jenkins and HPA runtime checks remain outstanding.

## Local Jenkins controller and SCM setup
Added START_JENKINS.bat, jenkins/compose.yml, the controller Dockerfile, start.ps1, a job/node bootstrap and docs/JENKINS.md. The job reads the local main branch through a read-only Git endpoint and uses a separate Windows build agent. Successful runs archive build number, source revision, cause and live-check result. No GitHub remote was created.
Validated Compose config and PowerShell syntax. Verified the Git daemon arguments against a disposable copy of the repository using git ls-remote, and all five application tests passed. Controller startup from the session was denied by Docker Engine. Image build, plugin initialization, agent connection and the full Jenkins-triggered deployment require host evidence.

Prepared a fresh Windows agent identity after the prior connection secret was shared. Preserved the Jenkinsfile label. Host rebuild, retirement of the old node and new agent connection are pending.

Retained the traffic-windows agent at the project owner's request. Restored the bootstrap and operator instructions to use that node and clarified the shell syntax. No runtime credential rotation or agent connection was performed.

Added a Windows launcher for the original traffic-windows agent. It checks Java, offers Java 21 installation, downloads the agent and prompts locally for its secret. Agent connection and Jenkins builds await host verification.

The agent launcher can read a copied Jenkins command when the operator presses Enter. It prompts again if the clipboard is empty or contains unrelated text.
Host screenshot confirmed the traffic-windows WebSocket connection. Jenkins pipeline build results are pending.
Verified local CI/CD from agent workspace ci-evidence.txt for each run: manual build #1 at 8f04f6c and SCM-triggered build #2 at 4d148b5 both passed deployment and live scaling.

## Local monitoring acceptance
Deployed Prometheus, Node Exporter and Grafana alongside the existing application in Docker Desktop Kubernetes. Verified all eight dashboard queries through Grafana, the API and node scrape targets, and the TrafficApiUnavailable firing and recovery cycle. Nginx returned a valid traffic summary while the rule was firing. Monitoring selector restored. NodeMemoryHigh is configured and was not fault-tested.

## Private GitHub pipeline acceptance

Manual build #5 at 9a265aa loaded the Jenkinsfile from the private GitHub repository and finished successfully. The next documentation commit, fa7d2b2, triggered build #6 through SCM polling. The Windows agent's ci-evidence.txt matched the new commit, identified SCMTriggerCause and recorded PASS for deployment and live scaling.

## Cloud configuration preparation

Added Terraform for EC2 and S3, an Ansible playbook for Ubuntu 24.04, inventory and variable examples, and a Docker-based Windows validation launcher. The local YAML and inventory checks passed. AWS resources have not been provisioned. Provider validation and target-side idempotency remain pending.

Host initialization installed AWS provider 6.75.0. Docker showed the following validate command running for eight minutes. Updated the launcher to keep provider data on a Docker Linux volume and write each stage and result to a local status file for diagnosis.

The original host run subsequently completed Terraform validation with "Success! The configuration is valid." and entered the Ansible syntax check.

Made the Ansible syntax check independently runnable after a successful Terraform validation. Both Windows entry points now call the same check and display the package installation output during setup.

The graduation source includes the Terraform lock file, Ansible host preparation, release verification, final report, presentation and infographic. The API returns a consistent JSON error when a CSV cannot be decoded. A regression test covers that case.

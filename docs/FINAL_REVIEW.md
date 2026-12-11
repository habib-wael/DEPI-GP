# DEPI committee review

**Intelligent Traffic Management Dashboard · DevOps · MNF5_SWD1_S1**  
Habib Wael Soliman leads the five-member team and presents the project.

## Engineering brief

| Requirement | Implementation | Acceptance evidence |
|---|---|---|
| 1. Containerized traffic collection | [Simulator](../simulator.py) | One writer produced a new five-road cycle. |
| 2. Web dashboard with peaks and alerts | [Frontend](../frontend/) and [backend](../app.py) | Dashboard rendered through Nginx. Peak and alert-history queries passed. |
| 3. Jenkins CI/CD | [Pipeline](../Jenkinsfile) | Recorded GitHub-triggered build deployed and verified local Kubernetes. |
| 4. Containerized services | [Compose](../docker-compose.yml) | Simulator, API and Nginx ran together on EC2. |
| 5. Kubernetes deployment and scaling | [Manifests](../k8s/) | Three API replicas returned the same five-road cycle with a single writer. |
| 6. Monitoring and alerting | [Monitoring](MONITORING.md) | Eight Grafana panels returned values. The API alert fired and cleared during the recovery check. |
| 7. Nginx reverse proxy | [Nginx](../nginx/) | Browser assets and traffic API responded through the public HTTPS proxy. |
| 8. AWS infrastructure as code | [Terraform](../terraform/) | EC2, its SSH security group, a private reports bucket and its public-access block were provisioned. |
| 9. Automated host setup | [Ansible](../ansible/) | Two runs passed. The second reported zero changes and zero failures. |
| 10. Version-controlled code and deployment | [Graduation repository](https://github.com/habib-wael/DEPI-GP) | Application, deployment manifests, test scripts and academic artifacts are tracked. |

[Application and pipeline results](VERIFICATION.md) · [AWS acceptance](AWS_ACCEPTANCE.md) · [Open the public dashboard](https://44.203.9.86/)

## Academic checklist

| DEPI requirement | Where the committee can verify it |
|---|---|
| Proposal, objectives, outcomes, methodology, tools and milestones | [Standalone proposal](submission/Project_Proposal.pdf) and [report](submission/Project_Report.pdf), pp. 3–4. The phase plan gives responsibilities, risks and success criteria. |
| Literature, feedback and evaluation | Report p. 5 distinguishes the technical review from the lecturer's official judgment. |
| Stakeholders, user stories and requirements | Report p. 6. |
| Architecture, data relationships, behavior, interface and deployment diagrams | Report pp. 7–13. The data model describes the CSV implementation. |
| Implementation, dependencies, configuration, source and API | Report pp. 14–19, [quick start](../README.md) and [file guide](FILE_GUIDE.md). |
| Tests, acceptance procedures, defects and limitations | Report pp. 20–22 and the verification records above. |
| User manual, results and references | Report pp. 23–24. |
| Template presentation and defense | [Ten slides](submission/Project_Presentation.pptx) with timed speaker notes for Habib and links to the demo and code. |
| Round 4 booklet infographic | [2560 × 1440 PNG](submission/Project_Infographic.png) and [editable one-slide PowerPoint](submission/Project_Infographic.pptx). |
| Submission package | The separately supplied source ZIP includes the tracked project and academic artifacts. Its companion ZIP_CONTENTS.txt records extraction checks and SHA-256. |

## Administrative handover

The team leader holds the separate registration roster with names, roles, email addresses and student IDs. Official form submission, mentor milestone reviews, attendance and the panel's grading require confirmation from DEPI. The live demonstration and the presentation notes support the defense. A recorded demo video is optional.

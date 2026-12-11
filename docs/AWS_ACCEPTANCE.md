# AWS deployment acceptance

The Intelligent Traffic Management Dashboard ran on an Ubuntu 24.04 EC2 instance in `us-east-1`. The tested application and infrastructure files came from graduation revision `19b992b`. This record covers the live checks performed after the original [release verification](VERIFICATION.md).

| Check | Observed result |
| --- | --- |
| Terraform | Configuration validation passed. Applying the reviewed plan created four resources, with zero changed or destroyed: the EC2 instance, its SSH security group, the reports bucket and the bucket public access block. |
| Host access | The operator matched the EC2 host key against the instance console output. SSH authenticated as `ubuntu` and Ansible returned `pong`. |
| Ansible | The first playbook run reported `ok=7 changed=2 unreachable=0 failed=0`. The immediate repeat reported `ok=7 changed=0 unreachable=0 failed=0`. Docker daemon and Compose checks passed on both runs. |
| Application deployment | Docker Compose started the simulator, Gunicorn backend and Nginx services on EC2. The backend passed its health check. |
| End-to-end traffic update | The verifier retrieved dashboard HTML through Nginx over an SSH tunnel, then queried the traffic summary until it observed a new complete five-road cycle. The timestamp advanced by five seconds. The later cycle contained 888 simulated vehicles. |

Nginx published its HTTP port on the EC2 loopback interface. A browser on the operator's workstation reached it through a local SSH tunnel. The browser URL lasts for the tunnel session. The Jenkins and Kubernetes acceptance evidence covers the local cluster. The AWS run used Docker Compose.

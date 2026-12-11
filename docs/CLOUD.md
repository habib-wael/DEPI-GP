# AWS infrastructure and host preparation

Run `VERIFY_CLOUD_CONFIG.bat` from Windows with Python and Docker Desktop running. The launcher checks Terraform formatting, initializes the locked AWS provider with the backend disabled, validates the module, and then checks the Ansible playbook syntax. It needs network access for package downloads. It uses no AWS account credentials.

Each run uses a fresh Terraform data directory inside a disposable Linux container. The module and its provider lock are mounted read-only. The console and `cloud-config-last-run.txt` both show tool diagnostics and exit codes. For repeatability evidence, save the log after each successful run before starting the next. For unattended use, run `VERIFY_CLOUD_CONFIG.bat --batch`.

If Terraform validation has already passed for the current configuration, run `VERIFY_ANSIBLE.bat` to check just the playbook. It shows package installation progress and saves the syntax result in `ansible-last-run.txt`.

## Review a plan

Use the Terraform CLI on a workstation with a locally authenticated AWS CLI profile. Choose a region in the personal account, an existing public subnet routed to an internet gateway, and an existing EC2 key pair whose private key the operator controls. Set the operator's public IPv4 address with a /32 prefix. Copy `terraform/terraform.tfvars.example` to `terraform/terraform.tfvars` and replace the sample values. From the Terraform directory, run:

```text
terraform init
terraform validate
terraform plan -out=review.tfplan
```

Review the account, region and plan with the owner before applying. The configuration requests one Ubuntu 24.04 t3.micro instance, a 12 GiB gp3 root disk, one public IPv4 address, a security group allowing SSH from the operator, and a private S3 bucket intended for reports. Review EC2, disk, IPv4 and S3 pricing for the selected region and usage. No automatic report upload is configured. A nonempty bucket is protected against forced deletion by this configuration. Keep the local state and saved plan out of Git.

## Prepare the server after an approved deployment

Read the public IP with `terraform output -raw ansible_host`. On a Linux control node, copy `ansible/inventory.ini.example` to `ansible/inventory.ini` and replace the sample IP. Verify the instance's SSH host key on first connection. From the Ansible directory, using the corresponding private key stored locally, run:

```sh
ansible dashboard -i inventory.ini --private-key ~/.ssh/traffic.pem -m ping
ansible-playbook -i inventory.ini --private-key ~/.ssh/traffic.pem playbook.yml
ansible-playbook -i inventory.ini --private-key ~/.ssh/traffic.pem playbook.yml
```

The playbook prepares Docker Engine, Compose, Git and the application directory. Check that the second recap reports `changed=0`, `failed=0` and `unreachable=0`. Kubernetes deployment by Jenkins currently targets the local Docker Desktop cluster.

## Reproduce the public dashboard on EC2

Use the verified checkout on the prepared host. From its root, run `sudo docker compose -p depi-traffic up --build -d --wait`. Confirm that `curl -fsS http://127.0.0.1:8081/api/traffic/summary` returns a complete cycle. The application port stays on loopback.

For the public demo, the operator allowed TCP 80 for ACME validation and TCP 443 for visitors. The Terraform baseline provisions SSH access for the operator. Preserve the dedicated web access configuration when reviewing infrastructure changes. On the Ubuntu host, set `PUBLIC_IP` to the instance's current public IPv4 address. Run `sudo bash scripts/public_https_host.sh check "$PUBLIC_IP"`, followed by `sudo bash scripts/public_https_host.sh enable "$PUBLIC_IP"`. The helper checks the instance identity and local application, obtains a trusted IP certificate and configures the public proxy and certificate reload hook. Verify the dashboard, its assets and a changing five-road summary from outside the host. A change of public IP requires a new certificate and a matching demo link.

[Deployment evidence](AWS_ACCEPTANCE.md)

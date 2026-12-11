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

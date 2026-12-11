"""Validate the submitted Terraform module and Ansible playbook without AWS credentials."""

from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
TERRAFORM_IMAGE = "hashicorp/terraform:1.13.5"
TERRAFORM_CHECK = """set -eu
export TF_DATA_DIR=/tmp/terraform-data
echo 'Checking Terraform formatting'
terraform fmt -check -diff
echo 'Initializing the locked provider in a fresh directory'
terraform init -backend=false -input=false -lockfile=readonly -no-color
echo 'Validating Terraform configuration'
terraform validate -no-color
"""


def run_logged(command, log):
    with subprocess.Popen(
        command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace",
    ) as process:
        for line in process.stdout:
            print(line, end="", flush=True)
            log.write(line)
            log.flush()
        return process.wait()


def main():
    stages = [
        ("Terraform", [
            "docker", "run", "--rm", "--entrypoint", "sh",
            "-v", f"{ROOT / 'terraform'}:/work:ro", "-w", "/work",
            TERRAFORM_IMAGE, "-c", TERRAFORM_CHECK,
        ]),
        ("Ansible syntax", ["cmd.exe", "/d", "/c", "VERIFY_ANSIBLE.bat", "--batch"]),
    ]
    with (ROOT / "cloud-config-last-run.txt").open("w", encoding="utf-8") as log:
        for name, command in stages:
            try:
                code = run_logged(command, log)
                result = f"{name} exited with code {code}"
            except OSError as error:
                code = 1
                result = f"Could not start {name}: {error}"
            print(result, flush=True)
            log.write(result + "\n")
            if code:
                return code
        result = "PASS: Terraform validation and Ansible syntax."
        print(result)
        log.write(result + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

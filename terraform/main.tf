terraform {
  required_version = ">= 1.6, < 2.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = { Project = "traffic-dashboard" }
  }
}

variable "region" {
  type = string
}

variable "public_subnet_id" {
  description = "Existing public subnet with a route to an internet gateway."
  type        = string
}

variable "key_name" {
  description = "Existing regional EC2 SSH key pair for the Ansible operator."
  type        = string
}

variable "operator_cidr" {
  description = "Public IPv4 address of the Ansible control node, with /32."
  type        = string
  validation {
    condition     = can(cidrnetmask(var.operator_cidr)) && endswith(var.operator_cidr, "/32")
    error_message = "Enter one IPv4 address with a /32 prefix."
  }
}

data "aws_subnet" "target" {
  id = var.public_subnet_id
}

data "aws_ssm_parameter" "ubuntu" {
  name = "/aws/service/canonical/ubuntu/server/24.04/stable/current/amd64/hvm/ebs-gp3/ami-id"
}

resource "aws_security_group" "host" {
  name_prefix = "traffic-dashboard-"
  description = "SSH from the Ansible operator"
  vpc_id      = data.aws_subnet.target.vpc_id

  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = [var.operator_cidr]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_instance" "dashboard" {
  ami                         = data.aws_ssm_parameter.ubuntu.value
  instance_type               = "t3.micro"
  subnet_id                   = data.aws_subnet.target.id
  key_name                    = var.key_name
  vpc_security_group_ids      = [aws_security_group.host.id]
  associate_public_ip_address = true
  metadata_options {
    http_tokens = "required"
  }
  root_block_device {
    volume_type = "gp3"
    volume_size = 12
    encrypted   = true
  }
  tags = { Name = "traffic-dashboard" }
}

resource "aws_s3_bucket" "reports" {
  bucket_prefix = "traffic-dashboard-reports-"
  force_destroy = false
}

resource "aws_s3_bucket_public_access_block" "reports" {
  bucket                  = aws_s3_bucket.reports.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

output "ansible_host" {
  value = aws_instance.dashboard.public_ip
}

output "report_bucket" {
  value = aws_s3_bucket.reports.bucket
}

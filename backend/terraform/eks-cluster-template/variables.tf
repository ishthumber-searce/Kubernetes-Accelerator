# Variables for EKS Cluster Terraform Configuration

variable "aws_region" {
  description = "AWS region for the EKS cluster"
  type        = string
  default     = "us-west-2"
}

variable "cluster_name" {
  description = "Name of the EKS cluster"
  type        = string
  validation {
    condition     = can(regex("^[a-zA-Z][a-zA-Z0-9-]*[a-zA-Z0-9]$", var.cluster_name))
    error_message = "Cluster name must start with a letter, end with alphanumeric, and contain only letters, numbers, and hyphens."
  }
}

variable "kubernetes_version" {
  description = "Kubernetes version for the EKS cluster"
  type        = string
  default     = "1.28"
  validation {
    condition     = contains(["1.28", "1.29", "1.30"], var.kubernetes_version)
    error_message = "Kubernetes version must be one of: 1.28, 1.29, 1.30."
  }
}

# Existing Infrastructure Variables
variable "vpc_id" {
  description = "ID of the existing VPC"
  type        = string
  validation {
    condition     = can(regex("^vpc-", var.vpc_id))
    error_message = "VPC ID must start with 'vpc-'."
  }
}

variable "subnet_ids" {
  description = "List of existing subnet IDs for the EKS cluster (minimum 2 for HA)"
  type        = list(string)
  validation {
    condition     = length(var.subnet_ids) >= 2
    error_message = "At least 2 subnet IDs must be provided for high availability."
  }
  validation {
    condition     = alltrue([for s in var.subnet_ids : can(regex("^subnet-", s))])
    error_message = "All subnet IDs must start with 'subnet-'."
  }
}

variable "security_group_ids" {
  description = "List of existing security group IDs for the EKS cluster"
  type        = list(string)
  validation {
    condition     = length(var.security_group_ids) >= 1
    error_message = "At least 1 security group ID must be provided."
  }
  validation {
    condition     = alltrue([for sg in var.security_group_ids : can(regex("^sg-", sg))])
    error_message = "All security group IDs must start with 'sg-'."
  }
}

# Node Group Variables
variable "node_group_name" {
  description = "Name of the EKS node group"
  type        = string
  default     = "main-nodes"
}

variable "instance_types" {
  description = "List of EC2 instance types for the node group"
  type        = list(string)
  default     = ["t3.medium"]
  validation {
    condition     = length(var.instance_types) >= 1
    error_message = "At least 1 instance type must be specified."
  }
}

variable "node_desired_size" {
  description = "Desired number of nodes in the node group"
  type        = number
  default     = 2
  validation {
    condition     = var.node_desired_size >= 1 && var.node_desired_size <= 10
    error_message = "Desired size must be between 1 and 10."
  }
}

variable "node_max_size" {
  description = "Maximum number of nodes in the node group"
  type        = number
  default     = 4
  validation {
    condition     = var.node_max_size >= 1 && var.node_max_size <= 20
    error_message = "Maximum size must be between 1 and 20."
  }
}

variable "node_min_size" {
  description = "Minimum number of nodes in the node group"
  type        = number
  default     = 1
  validation {
    condition     = var.node_min_size >= 1 && var.node_min_size <= 10
    error_message = "Minimum size must be between 1 and 10."
  }
}

variable "disk_size" {
  description = "EBS volume size for each node (in GB)"
  type        = number
  default     = 20
  validation {
    condition     = var.disk_size >= 20 && var.disk_size <= 100
    error_message = "Disk size must be between 20 and 100 GB."
  }
}

# Feature Flags
variable "enable_logging" {
  description = "Enable EKS control plane logging"
  type        = bool
  default     = true
}

variable "enable_spot_instances" {
  description = "Use spot instances for cost optimization"
  type        = bool
  default     = false
}

# Optional SSH access
variable "ec2_ssh_key" {
  description = "EC2 key pair name for SSH access to nodes (optional)"
  type        = string
  default     = ""
}

# Tagging
variable "additional_tags" {
  description = "Additional tags to apply to all resources"
  type        = map(string)
  default     = {}
}

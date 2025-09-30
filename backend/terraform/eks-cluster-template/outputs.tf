# Outputs for EKS Cluster Terraform Configuration

output "cluster_id" {
  description = "EKS cluster ID"
  value       = aws_eks_cluster.main.id
}

output "cluster_name" {
  description = "EKS cluster name"
  value       = aws_eks_cluster.main.name
}

output "cluster_arn" {
  description = "EKS cluster ARN"
  value       = aws_eks_cluster.main.arn
}

output "cluster_endpoint" {
  description = "EKS cluster endpoint"
  value       = aws_eks_cluster.main.endpoint
}

output "cluster_version" {
  description = "EKS cluster Kubernetes version"
  value       = aws_eks_cluster.main.version
}

output "cluster_platform_version" {
  description = "EKS cluster platform version"
  value       = aws_eks_cluster.main.platform_version
}

output "cluster_status" {
  description = "EKS cluster status"
  value       = aws_eks_cluster.main.status
}

output "cluster_security_group_id" {
  description = "EKS cluster security group ID"
  value       = aws_eks_cluster.main.vpc_config[0].cluster_security_group_id
}

output "cluster_certificate_authority_data" {
  description = "Base64 encoded certificate data required to communicate with the cluster"
  value       = aws_eks_cluster.main.certificate_authority[0].data
}

output "node_group_arn" {
  description = "EKS node group ARN"
  value       = aws_eks_node_group.main.arn
}

output "node_group_status" {
  description = "EKS node group status"
  value       = aws_eks_node_group.main.status
}

output "node_group_capacity_type" {
  description = "Node group capacity type (ON_DEMAND or SPOT)"
  value       = aws_eks_node_group.main.capacity_type
}

output "node_group_instance_types" {
  description = "Node group instance types"
  value       = aws_eks_node_group.main.instance_types
}

output "node_group_scaling_config" {
  description = "Node group scaling configuration"
  value       = aws_eks_node_group.main.scaling_config
}

output "cluster_iam_role_arn" {
  description = "IAM role ARN of the EKS cluster"
  value       = aws_iam_role.eks_cluster.arn
}

output "node_group_iam_role_arn" {
  description = "IAM role ARN of the EKS node group"
  value       = aws_iam_role.eks_node.arn
}

output "cluster_addons" {
  description = "List of EKS addons installed"
  value = {
    ebs_csi_driver = aws_eks_addon.ebs_csi_driver.addon_name
    vpc_cni        = aws_eks_addon.vpc_cni.addon_name
    coredns        = aws_eks_addon.coredns.addon_name
    kube_proxy     = aws_eks_addon.kube_proxy.addon_name
  }
}

# Outputs for kubeconfig generation
output "kubeconfig_data" {
  description = "Kubeconfig data for accessing the cluster"
  value = {
    cluster_name                       = aws_eks_cluster.main.name
    cluster_endpoint                   = aws_eks_cluster.main.endpoint
    cluster_certificate_authority_data = aws_eks_cluster.main.certificate_authority[0].data
    region                             = var.aws_region
  }
  sensitive = false
}

# Network information
output "vpc_config" {
  description = "VPC configuration used by the cluster"
  value = {
    vpc_id                  = var.vpc_id
    subnet_ids              = var.subnet_ids
    security_group_ids      = var.security_group_ids
    endpoint_private_access = aws_eks_cluster.main.vpc_config[0].endpoint_private_access
    endpoint_public_access  = aws_eks_cluster.main.vpc_config[0].endpoint_public_access
    public_access_cidrs     = aws_eks_cluster.main.vpc_config[0].public_access_cidrs
  }
}

# Resource tags
output "resource_tags" {
  description = "Tags applied to EKS resources"
  value = {
    cluster_name = var.cluster_name
    created_by   = "KubernetesAccelerator"
    environment  = "development"
  }
}

# Cost information
output "cost_optimization" {
  description = "Cost optimization settings"
  value = {
    spot_instances_enabled = var.enable_spot_instances
    capacity_type          = aws_eks_node_group.main.capacity_type
    instance_types         = aws_eks_node_group.main.instance_types
    node_count = {
      desired = var.node_desired_size
      min     = var.node_min_size
      max     = var.node_max_size
    }
  }
}

"""
EKS Configuration Models
Simplified models for EKS cluster creation with existing VPC infrastructure
"""
from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from enum import Enum

class KubernetesVersion(str, Enum):
    """Supported EKS Kubernetes versions"""
    V1_28 = "1.28"
    V1_29 = "1.29" 
    V1_30 = "1.30"

class InstanceType(str, Enum):
    """Common EC2 instance types for EKS nodes"""
    T3_SMALL = "t3.small"
    T3_MEDIUM = "t3.medium"
    T3_LARGE = "t3.large"
    T3_XLARGE = "t3.xlarge"
    M5_LARGE = "m5.large"
    M5_XLARGE = "m5.xlarge"
    M5_2XLARGE = "m5.2xlarge"
    C5_LARGE = "c5.large"
    C5_XLARGE = "c5.xlarge"

class ExistingInfrastructure(BaseModel):
    """Configuration for existing AWS infrastructure"""
    vpc_id: str = Field(..., description="Existing VPC ID", example="vpc-12345678")
    subnet_ids: List[str] = Field(..., min_items=2, description="List of subnet IDs (minimum 2 for HA)", example=["subnet-abc123", "subnet-def456"])
    security_group_ids: List[str] = Field(..., min_items=1, description="List of security group IDs", example=["sg-12345678"])
    
    @validator('vpc_id')
    def validate_vpc_id(cls, v):
        if not v.startswith('vpc-'):
            raise ValueError('VPC ID must start with vpc-')
        return v
    
    @validator('subnet_ids')
    def validate_subnet_ids(cls, v):
        for subnet_id in v:
            if not subnet_id.startswith('subnet-'):
                raise ValueError(f'Subnet ID {subnet_id} must start with subnet-')
        return v
    
    @validator('security_group_ids')
    def validate_security_group_ids(cls, v):
        for sg_id in v:
            if not sg_id.startswith('sg-'):
                raise ValueError(f'Security Group ID {sg_id} must start with sg-')
        return v

class NodeGroupConfig(BaseModel):
    """EKS Node Group configuration"""
    name: str = Field(default="main-nodes", description="Node group name")
    instance_types: List[InstanceType] = Field(default=[InstanceType.T3_MEDIUM], description="EC2 instance types")
    desired_size: int = Field(default=2, ge=1, le=10, description="Desired number of nodes")
    max_size: int = Field(default=4, ge=1, le=20, description="Maximum number of nodes")
    min_size: int = Field(default=1, ge=1, le=10, description="Minimum number of nodes")
    disk_size: int = Field(default=20, ge=20, le=100, description="EBS volume size in GB")
    
    @validator('max_size')
    def validate_max_size(cls, v, values):
        if 'desired_size' in values and v < values['desired_size']:
            raise ValueError('max_size must be >= desired_size')
        return v
    
    @validator('min_size')
    def validate_min_size(cls, v, values):
        if 'desired_size' in values and v > values['desired_size']:
            raise ValueError('min_size must be <= desired_size')
        return v

class SimpleEKSConfiguration(BaseModel):
    """Simplified EKS cluster configuration using existing infrastructure"""
    # Basic Cluster Settings
    cluster_name: str = Field(..., description="EKS cluster name", example="my-app-cluster")
    region: str = Field(default="ap-south-1", description="AWS region", example="ap-south-1")
    kubernetes_version: KubernetesVersion = Field(default=KubernetesVersion.V1_28, description="Kubernetes version")
    
    # Existing Infrastructure (User Provided)
    existing_infrastructure: ExistingInfrastructure
    
    # Node Group Configuration
    node_group: NodeGroupConfig = Field(default_factory=NodeGroupConfig)
    
    # Simple Feature Flags
    enable_logging: bool = Field(default=True, description="Enable EKS control plane logging")
    enable_spot_instances: bool = Field(default=False, description="Use spot instances for cost optimization")
    
    # Deployment Context
    applications_to_deploy: List[str] = Field(default=[], description="List of applications to deploy after cluster creation")
    
    @validator('cluster_name')
    def validate_cluster_name(cls, v):
        import re
        if not re.match(r'^[a-zA-Z][a-zA-Z0-9-]*[a-zA-Z0-9]$', v):
            raise ValueError('Cluster name must start with letter, end with alphanumeric, and contain only letters, numbers, and hyphens')
        if len(v) > 100:
            raise ValueError('Cluster name must be less than 100 characters')
        return v

class EKSClusterStatus(BaseModel):
    """EKS cluster status response"""
    cluster_name: str
    status: str  # creating, active, deleting, failed
    endpoint: Optional[str] = None
    version: Optional[str] = None
    platform_version: Optional[str] = None
    created_at: Optional[str] = None
    node_group_status: Optional[str] = None
    terraform_state_path: Optional[str] = None

class EKSDeploymentRequest(BaseModel):
    """Request model for build-and-deploy-to-eks endpoint"""
    apps_to_build: List[str] = Field(..., min_items=1, description="List of application names to build and deploy")
    eks_config: SimpleEKSConfiguration
    force_recreate: bool = Field(default=False, description="Force recreate cluster if it already exists")

class EKSDeploymentResponse(BaseModel):
    """Response model for EKS deployment"""
    status: str  # success, partial, failed
    cluster_info: Optional[Dict[str, Any]] = None
    build_results: List[Dict[str, Any]] = []
    deployment_results: List[Dict[str, Any]] = []
    error_details: Optional[str] = None
    terraform_output: Optional[Dict[str, Any]] = None
    kubeconfig_path: Optional[str] = None

class TerraformState(BaseModel):
    """Terraform state tracking"""
    cluster_name: str
    state_file_path: str
    config_file_path: str
    created_at: str
    last_applied: str
    terraform_version: Optional[str] = None
    
# Error classes for EKS operations
class EKSError(Exception):
    """Base exception for EKS operations"""
    pass

class TerraformError(EKSError):
    """Exception for Terraform-related errors"""
    pass

class ClusterNotFoundError(EKSError):
    """Exception when EKS cluster is not found"""
    pass

class ClusterAlreadyExistsError(EKSError):
    """Exception when trying to create existing cluster"""
    pass
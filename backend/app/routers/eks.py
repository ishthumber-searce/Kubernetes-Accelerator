"""
EKS Router for Kubernetes cluster management
Handles EKS cluster infrastructure creation only
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
import os
import asyncio
from typing import List, Dict, Any, Optional
from pydantic import BaseModel

from app.models.eks_models import (
    SimpleEKSConfiguration,
    EKSDeploymentRequest,
    EKSDeploymentResponse,
    EKSClusterStatus,
    TerraformError,
    ClusterNotFoundError,
    ClusterAlreadyExistsError
)
from app.services.eks_terraform_service import EKSTerraformService

router = APIRouter()

# Directory constants
UPLOAD_DIR = "uploads"
OUTPUT_DIR = "output"

class BuildAndDeployRequest(BaseModel):
    """Request model for build-and-deploy-to-eks endpoint"""
    apps_to_build: List[str]
    eks_config: SimpleEKSConfiguration
    force_recreate_cluster: bool = False

@router.post("/eks/build-and-deploy")
async def build_and_deploy_to_eks(request: BuildAndDeployRequest):
    """
    Create EKS cluster infrastructure only
    Applications should be built separately and deployed using Helm endpoints
    """
    try:
        print(f"� Starting EKS cluster creation")
        print(f"🏗️ EKS cluster: {request.eks_config.cluster_name}")
        
        # Create EKS cluster infrastructure only
        print("☸️ Creating EKS cluster infrastructure...")
        eks_service = EKSTerraformService()
        
        try:
            cluster_result = await eks_service.create_cluster(request.eks_config)
            print(f"✅ EKS cluster created: {cluster_result['cluster_name']}")
            
        except ClusterAlreadyExistsError:
            if request.force_recreate_cluster:
                print(f"🔄 Force recreating cluster {request.eks_config.cluster_name}")
                await eks_service.destroy_cluster(request.eks_config.cluster_name)
                cluster_result = await eks_service.create_cluster(request.eks_config)
            else:
                print(f"ℹ️ Using existing cluster {request.eks_config.cluster_name}")
                cluster_result = await eks_service._get_existing_cluster_info(request.eks_config.cluster_name)
        
        # Return cluster information only
        response = {
            "status": "success",
            "message": f"EKS cluster '{cluster_result['cluster_name']}' created successfully. kubectl context updated and ready for Helm deployments.",
            "cluster_info": {
                "cluster_name": cluster_result["cluster_name"],
                "cluster_endpoint": cluster_result.get("cluster_endpoint"),
                "cluster_version": cluster_result.get("cluster_version"),
                "kubeconfig_path": cluster_result.get("kubeconfig_path"),
                "kubeconfig_updated": cluster_result.get("kubeconfig_updated", False),
                "kubectl_context": cluster_result.get("kubectl_context"),
                "node_group_status": cluster_result.get("node_group_status"),
                "created_at": cluster_result.get("created_at")
            },
            "next_steps": cluster_result.get("next_steps", {
                "docker_build": "Use /api/build endpoints to build and push Docker images",
                "app_deployment": "Use /api/helm endpoints to deploy applications to the cluster"
            })
        }
        
        print(f"✅ EKS infrastructure creation completed successfully")
        return response
        
    except Exception as e:
        print(f"❌ Build-and-deploy pipeline failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create EKS cluster: {str(e)}"
        )

@router.get("/health")

@router.post("/eks/clusters")
async def create_eks_cluster(eks_config: SimpleEKSConfiguration):
    """Create EKS cluster only (without building apps first)"""
    try:
        eks_service = EKSTerraformService()
        
        cluster_result = await eks_service.create_cluster_after_build(
            built_apps=[],  # No apps built yet
            eks_config=eks_config
        )
        
        return {
            "status": "success",
            "message": f"EKS cluster {eks_config.cluster_name} created successfully",
            "cluster_info": cluster_result
        }
        
    except ClusterAlreadyExistsError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except TerraformError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create cluster: {str(e)}")

@router.get("/eks/clusters")
async def list_eks_clusters():
    """List all managed EKS clusters"""
    try:
        eks_service = EKSTerraformService()
        clusters = await eks_service.list_clusters()
        
        return {
            "clusters": clusters,
            "total_clusters": len(clusters)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list clusters: {str(e)}")

@router.get("/eks/clusters/{cluster_name}")
async def get_eks_cluster(cluster_name: str):
    """Get detailed information about a specific EKS cluster"""
    try:
        eks_service = EKSTerraformService()
        cluster_status = await eks_service.get_cluster_status(cluster_name)
        
        return {
            "cluster": cluster_status.dict(),
            "status": "found"
        }
        
    except ClusterNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get cluster info: {str(e)}")

@router.delete("/eks/cluster/{cluster_name}")
async def delete_eks_cluster(cluster_name: str):
    """Destroy EKS cluster and all associated resources"""
    try:
        eks_service = EKSTerraformService()
        
        destroy_result = await eks_service.destroy_cluster(cluster_name)
        
        return {
            "status": "success",
            "message": f"EKS cluster {cluster_name} destroyed successfully",
            "destroy_result": destroy_result
        }
        
    except ClusterNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except TerraformError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to destroy cluster: {str(e)}")

@router.get("/eks/clusters/{cluster_name}/status")
async def get_cluster_status(cluster_name: str):
    """Get current status of EKS cluster"""
    try:
        eks_service = EKSTerraformService()
        status = await eks_service.get_cluster_status(cluster_name)
        
        return {
            "cluster_name": cluster_name,
            "status": status.dict()
        }
        
    except ClusterNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get status: {str(e)}")

@router.get("/eks/health")
async def eks_health_check():
    """Check EKS service health and dependencies"""
    try:
        health_checks = {
            "terraform_available": False,
            "aws_cli_available": False,
            "kubectl_available": False,
            "aws_credentials_configured": False
        }
        
        # Check terraform
        try:
            result = await asyncio.create_subprocess_exec(
                "terraform", "version",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await result.communicate()
            health_checks["terraform_available"] = result.returncode == 0
        except:
            pass
        
        # Check AWS CLI
        try:
            result = await asyncio.create_subprocess_exec(
                "aws", "--version",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await result.communicate()
            health_checks["aws_cli_available"] = result.returncode == 0
        except:
            pass
        
        # Check kubectl
        try:
            result = await asyncio.create_subprocess_exec(
                "kubectl", "version", "--client",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await result.communicate()
            health_checks["kubectl_available"] = result.returncode == 0
        except:
            pass
        
        # Check AWS credentials
        health_checks["aws_credentials_configured"] = bool(
            os.getenv('AWS_ACCESS_KEY_ID') and os.getenv('AWS_SECRET_ACCESS_KEY')
        )
        
        overall_status = "healthy" if all(health_checks.values()) else "unhealthy"
        
        return {
            "status": overall_status,
            "checks": health_checks,
            "recommendations": _get_eks_setup_recommendations(health_checks)
        }
        
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "checks": health_checks
        }

def _get_eks_setup_recommendations(health_checks: Dict[str, bool]) -> List[Dict[str, str]]:
    """Generate setup recommendations based on health check results"""
    recommendations = []
    
    if not health_checks.get("terraform_available", False):
        recommendations.append({
            "component": "terraform",
            "issue": "Terraform not found",
            "action": "Install Terraform",
            "command": "# Visit https://developer.hashicorp.com/terraform/downloads or use package manager:\\nbrew install terraform  # macOS\\napt install terraform  # Ubuntu"
        })
    
    if not health_checks.get("aws_cli_available", False):
        recommendations.append({
            "component": "aws-cli",
            "issue": "AWS CLI not found",
            "action": "Install AWS CLI",
            "command": "# Visit https://aws.amazon.com/cli/ or use package manager:\\nbrew install awscli  # macOS\\napt install awscli  # Ubuntu"
        })
    
    if not health_checks.get("kubectl_available", False):
        recommendations.append({
            "component": "kubectl",
            "issue": "kubectl not found",
            "action": "Install kubectl",
            "command": "# Visit https://kubernetes.io/docs/tasks/tools/ or use package manager:\\nbrew install kubectl  # macOS\\napt install kubectl  # Ubuntu"
        })
    
    if not health_checks.get("aws_credentials_configured", False):
        recommendations.append({
            "component": "aws-credentials",
            "issue": "AWS credentials not configured",
            "action": "Configure AWS credentials in .env file",
            "command": "# Add to your .env file:\\nAWS_ACCESS_KEY_ID=your_access_key\\nAWS_SECRET_ACCESS_KEY=your_secret_key\\nAWS_DEFAULT_REGION=us-west-2"
        })
    
    return recommendations

@router.post("/eks/validate-config")
async def validate_eks_config(eks_config: SimpleEKSConfiguration):
    """Validate EKS configuration before creating cluster"""
    try:
        validation_results = {
            "valid": True,
            "warnings": [],
            "errors": [],
            "estimated_cost": "Unknown"
        }
        
        # Basic validation is handled by Pydantic models
        # Add custom business logic validation here
        
        # Validate VPC and subnets exist (optional AWS API check)
        # This could be added as an optional feature
        
        # Cost estimation (basic)
        node_count = eks_config.node_group.desired_size
        instance_type = eks_config.node_group.instance_types[0] if eks_config.node_group.instance_types else "t3.medium"
        
        # Very rough cost estimation (would need proper AWS pricing API integration)
        base_cost_per_hour = {
            "t3.small": 0.0208,
            "t3.medium": 0.0416,
            "t3.large": 0.0832,
            "m5.large": 0.096,
            "m5.xlarge": 0.192
        }
        
        hourly_cost = base_cost_per_hour.get(instance_type, 0.05) * node_count
        daily_cost = hourly_cost * 24
        validation_results["estimated_cost"] = f"~${daily_cost:.2f}/day (${hourly_cost:.3f}/hour) for compute only"
        
        if eks_config.enable_spot_instances:
            validation_results["warnings"].append("Spot instances enabled - costs will be lower but availability not guaranteed")
        
        if node_count > 5:
            validation_results["warnings"].append(f"Large node count ({node_count}) - consider cost implications")
        
        return validation_results
        
    except Exception as e:
        return {
            "valid": False,
            "errors": [str(e)],
            "warnings": [],
            "estimated_cost": "Unknown"
        }
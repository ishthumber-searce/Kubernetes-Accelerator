"""
Helm router for Kubernetes deployment automation
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
import os
import json
import asyncio
import subprocess
from typing import List, Dict, Any, Optional
from pydantic import BaseModel

from app.services.helm_service import (
    HelmService, 
    generate_helm_values_from_excel,
    deploy_application_with_helm,
    get_helm_releases,
    HelmError
)

router = APIRouter()

UPLOAD_DIR = "uploads"
HELM_DIR = "backend/helms"
VALUES_DIR = f"{HELM_DIR}/values"

class HelmDeployRequest(BaseModel):
    app_name: str
    namespace: Optional[str] = "default"
    wait: Optional[bool] = True
    timeout: Optional[str] = "300s"

class HelmValuesRequest(BaseModel):
    force_regenerate: Optional[bool] = False

class HelmConfigurationRequest(BaseModel):
    """Configuration model for Helm deployments"""
    app_name: str
    replicas: int = 2
    image_tag: str = "v1.0.0"
    resources_cpu_request: str = "200m"
    resources_cpu_limit: str = "1000m"
    resources_memory_request: str = "256Mi"
    resources_memory_limit: str = "1Gi"
    hpa_enabled: bool = False
    hpa_min_replicas: int = 2
    hpa_max_replicas: int = 10
    hpa_target_cpu: int = 70
    service_type: str = "ClusterIP"
    ingress_enabled: bool = False
    ingress_host: str = "test-app.example.com"
    env_vars: Dict[str, str] = {
        "VAR_1": "df",
        "VAR_2": "ff"
    }
    selected_resources: List[str] = ["Deployment", "Service"]

# Generate Helm Charts for the applications that are pushed from the latest Excel file
@router.post("/helm/generate-charts")
async def generate_helm_charts(request: HelmValuesRequest):
    """Generate Helm charts from Excel configuration"""
    try:
        # Find the most recent Excel file
        excel_files = [f for f in os.listdir(UPLOAD_DIR) if f.endswith(('.xlsx', '.xls'))]
        if not excel_files:
            raise HTTPException(status_code=404, detail="No Excel file found. Please upload a configuration file first.")

        latest_file = max(excel_files, key=lambda x: os.path.getctime(os.path.join(UPLOAD_DIR, x)))
        excel_path = os.path.join(UPLOAD_DIR, latest_file)

        # Generate Helm charts
        helm_service = HelmService()
        generated_charts = await helm_service.generate_charts_from_excel(excel_path)

        return {
            "message": "Helm charts generated successfully",
            "excel_file_used": latest_file,
            "generated_charts": generated_charts
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating Helm charts: {str(e)}")


@router.post("/helm/generate-values")
async def generate_helm_values(request: HelmValuesRequest):
    """Generate Helm values files from Excel configuration"""
    try:
        # Find the most recent Excel file
        excel_files = [f for f in os.listdir(UPLOAD_DIR) if f.endswith(('.xlsx', '.xls'))]
        if not excel_files:
            raise HTTPException(status_code=404, detail="No Excel file found. Please upload a configuration file first.")
        
        latest_file = max(excel_files, key=lambda x: os.path.getctime(os.path.join(UPLOAD_DIR, x)))
        excel_path = os.path.join(UPLOAD_DIR, latest_file)
        
        # Generate values files
        generated_files = await generate_helm_values_from_excel(
            excel_path, 
            output_dir=VALUES_DIR,
            force_regenerate=request.force_regenerate
        )
        
        return {
            "message": "Helm values files generated successfully",
            "excel_file_used": latest_file,
            "generated_files": generated_files,
            "total_apps": len(generated_files),
            "values_directory": VALUES_DIR
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating Helm values: {str(e)}")

@router.get("/helm/apps")
async def list_helm_apps():
    """List all applications with generated Helm values"""
    try:
        helm_service = HelmService()
        apps = await helm_service.list_available_apps()
        
        return {
            "apps": apps,
            "total_apps": len(apps)
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing Helm apps: x{str(e)}")

@router.post("/helm/deploy/{app_name}")
async def deploy_helm_app(app_name: str, request: HelmDeployRequest):
    """Deploy a specific application using Helm"""
    try:
        helm_service = HelmService()
        print(app_name)
        # Deploy the application
        result = await helm_service.deploy_application(
            app_name=app_name,
            namespace=request.namespace,
            wait=request.wait,
            timeout=request.timeout
        )
        
        print(result)
        return {
            "message": f"Application {app_name} deployed successfully",
            "app_name": app_name,
            "namespace": request.namespace,
            "release_name": result["release_name"],
            "chart_version": result["chart_version"],
            "status": result["status"]
        }
    
    except HelmError as e:
        raise HTTPException(status_code=500, detail=f"Helm deployment error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")

@router.post("/helm/deploy-all")
async def deploy_all_helm_apps(background_tasks: BackgroundTasks):
    """Deploy all applications using Helm"""
    try:
        helm_service = HelmService()
        
        # Get all available apps
        apps = await helm_service.list_available_apps()
        
        if not apps:
            raise HTTPException(status_code=404, detail="No Helm applications found. Generate values files first.")
        
        # Deploy all applications
        results = await helm_service.deploy_all_applications()
        
        return {
            "message": "Bulk deployment initiated",
            "total_apps": len(apps),
            "deployment_results": results,
            "successful_deployments": len([r for r in results if r["status"] == "success"]),
            "failed_deployments": len([r for r in results if r["status"] == "failed"])
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error during bulk deployment: {str(e)}")

@router.get("/helm/releases")
async def list_helm_releases():
    """List all Helm releases in the cluster"""
    try:
        helm_service = HelmService()
        releases = await helm_service.list_releases()
        
        return {
            "releases": releases,
            "total_releases": len(releases),
            "status": "success" if releases else "no_releases_found",
            "message": f"Found {len(releases)} Helm releases" if releases else "No Helm releases found or Helm/kubectl not available"
        }
    
    except Exception as e:
        # Don't raise HTTPException, return graceful response
        return {
            "releases": [],
            "total_releases": 0,
            "status": "error",
            "message": f"Error listing Helm releases: {str(e)}",
            "error_details": str(e)
        }

@router.get("/helm/status/{app_name}")
async def get_helm_app_status(app_name: str):
    """Get status of a specific Helm application"""
    try:
        helm_service = HelmService()
        status = await helm_service.get_application_status(app_name)
        
        return {
            "app_name": app_name,
            "status": status
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting application status: {str(e)}")

@router.delete("/helm/uninstall/{app_name}")
async def uninstall_helm_app(app_name: str):
    """Uninstall a specific Helm application"""
    try:
        helm_service = HelmService()
        result = await helm_service.uninstall_application(app_name)
        
        return {
            "message": f"Application {app_name} uninstalled successfully",
            "app_name": app_name,
            "result": result
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error uninstalling application: {str(e)}")

@router.post("/helm/upgrade/{app_name}")
async def upgrade_helm_app(app_name: str):
    """Upgrade a specific Helm application"""
    try:
        helm_service = HelmService()
        result = await helm_service.upgrade_application(app_name)
        
        return {
            "message": f"Application {app_name} upgraded successfully",
            "app_name": app_name,
            "result": result
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error upgrading application: {str(e)}")

@router.get("/helm/values/{app_name}")
async def get_helm_values(app_name: str):
    """Get Helm values for a specific application"""
    try:
        helm_service = HelmService()
        values = await helm_service.get_application_values(app_name)
        
        return {
            "app_name": app_name,
            "values": values
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting application values: {str(e)}")

@router.put("/helm/values/{app_name}")
async def update_helm_values(app_name: str, values: Dict[str, Any]):
    """Update Helm values for a specific application"""
    try:
        helm_service = HelmService()
        result = await helm_service.update_application_values(app_name, values)
        
        return {
            "message": f"Values updated for {app_name}",
            "app_name": app_name,
            "result": result
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating application values: {str(e)}")

@router.post("/helm/save-config/{app_name}")
async def save_helm_configuration(app_name: str, config: HelmConfigurationRequest):
    """Save Helm configuration for a specific application"""
    try:
        helm_service = HelmService()
        print(config)
        # Convert configuration to Helm values format
        helm_values = {
            "replicaCount": config.replicas,
            "image": {
                "tag": config.image_tag
            },
            "resources": {
                "requests": {
                    "cpu": config.resources_cpu_request,
                    "memory": config.resources_memory_request
                },
                "limits": {
                    "cpu": config.resources_cpu_limit,
                    "memory": config.resources_memory_limit
                }
            },
            "autoscaling": {
                "enabled": config.hpa_enabled,
                "minReplicas": config.hpa_min_replicas,
                "maxReplicas": config.hpa_max_replicas,
                "targetCPUUtilizationPercentage": config.hpa_target_cpu
            },
            "service": {
                "type": config.service_type
            },
            "ingress": {
                "enabled": config.ingress_enabled,
                "hosts": [{"host": config.ingress_host, "paths": ["/"]}] if config.ingress_enabled else []
            },
            "env": config.env_vars,
            "selectedResources": config.selected_resources
        }
        
        # Save the configuration
        result = await helm_service.update_application_values(app_name, helm_values)
        
        return {
            "message": f"Configuration saved for {app_name}",
            "app_name": app_name,
            "config": helm_values,
            "result": result
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error saving configuration: {str(e)}")

@router.post("/helm/save-and-deploy/{app_name}")
async def save_and_deploy_helm_app(app_name: str, config: HelmConfigurationRequest, namespace: Optional[str] = "default"):
    """Save configuration and deploy a specific application using Helm"""
    print(f"Saving and deploying {app_name} to namespace {namespace}")
    try:
        helm_service = HelmService()
        
        config_dict = config.dict()
        print(f"Received config: {config_dict}")
        
        # Add app_name to config for ECR repository generation
        config_dict['app_name'] = app_name
        
        # Save configuration by updating values
        save_result = await helm_service.update_application_values(app_name, config_dict)
        print(f"Save result: {save_result}")
        
        # Deploy the application
        deploy_result = await helm_service.deploy_application(
            app_name=app_name,
            namespace=namespace,
            wait=True,
            timeout="300s"
        )
        print(f"Deploy result: {deploy_result}")

        return {
            "message": f"Configuration saved and {app_name} deployed successfully",
            "app_name": app_name,
            "namespace": namespace,
            "config_saved": save_result,
            "deployment": deploy_result
        }
    
    except Exception as e:
        print(f"Error in save and deploy: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error saving and deploying: {str(e)}")

@router.get("/helm/health")
async def helm_health_check():
    """Check Helm and Kubernetes connectivity with detailed diagnostics"""
    try:
        helm_service = HelmService()
        health = await helm_service.health_check()
        
        # Determine overall status
        overall_status = "healthy" if (health.get("helm_available", False) and 
                                     health.get("kubernetes_connected", False)) else "unhealthy"
        
        return {
            "status": overall_status,
            "checks": health,
            "recommendations": _get_installation_recommendations(health)
        }
    
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "checks": {
                "helm_available": False,
                "kubernetes_connected": False,
                "error": str(e)
            }
        }

def _get_installation_recommendations(health_data: dict) -> list:
    """Generate installation recommendations based on health check results"""
    recommendations = []
    
    if not health_data.get("helm_available", False):
        recommendations.append({
            "priority": "high",
            "component": "helm",
            "issue": "Helm is not installed or not accessible",
            "action": "Install Helm in your environment",
            "commands": [
                "# For Linux/macOS:",
                "curl https://get.helm.sh/helm-v3.13.0-linux-amd64.tar.gz | tar -xz",
                "sudo mv linux-amd64/helm /usr/local/bin/",
                "# Verify:",
                "helm version"
            ]
        })
    
    if not health_data.get("kubectl_available", False):
        recommendations.append({
            "priority": "high", 
            "component": "kubectl",
            "issue": "kubectl is not installed or not accessible",
            "action": "Install kubectl in your environment",
            "commands": [
                "# For Linux:",
                "curl -LO https://storage.googleapis.com/kubernetes-release/release/$(curl -s https://storage.googleapis.com/kubernetes-release/release/stable.txt)/bin/linux/amd64/kubectl",
                "chmod +x kubectl && sudo mv kubectl /usr/local/bin/",
                "# Verify:",
                "kubectl version --client"
            ]
        })
    
    if health_data.get("kubectl_available", False) and not health_data.get("cluster_connected", False):
        current_context = health_data.get("current_context", "unknown")
        recommendations.append({
            "priority": "high",
            "component": "kubernetes-cluster",
            "issue": f"kubectl is installed but cannot connect to cluster (context: {current_context})",
            "action": "Start a Kubernetes cluster and configure connectivity",
            "commands": [
                "# Check current context:",
                "kubectl config current-context",
                "# Check available contexts:",
                "kubectl config get-contexts",
                "# For local development, start a cluster:",
                "# Option 1: Docker Desktop (enable Kubernetes in settings)",
                "# Option 2: minikube",
                "minikube start",
                "# Option 3: kind",
                "kind create cluster --name dev-cluster",
                "# Test connection:",
                "kubectl cluster-info"
            ],
            "common_solutions": [
                "Enable Kubernetes in Docker Desktop",
                "Start minikube cluster",
                "Create kind cluster",
                "Configure cloud cluster access (AWS EKS, GKE, AKS)"
            ]
        })
    
    if not health_data.get("template_directory_exists", False):
        recommendations.append({
            "priority": "low",
            "component": "helm-templates",
            "issue": "Helm template directory not found",
            "action": f"Ensure template directory exists at {health_data.get('template_directory_path', 'unknown')}",
            "commands": ["mkdir -p " + health_data.get('template_directory_path', '')]
        })
    
    return recommendations

@router.delete("/helm/values/{app_name}")
async def delete_helm_values(app_name: str):
    """Delete Helm values file for a specific application"""
    try:
        import os
        import shutil
        from pathlib import Path
        
        # Use correct base paths
        base_dir = Path(__file__).parent.parent.parent / "helms"
        values_file = base_dir / "values" / f"{app_name}-values.yaml"
        chart_dir = base_dir / "charts" / app_name
        
        deleted_files = []
        
        # Delete values file if exists
        if values_file.exists():
            values_file.unlink()
            deleted_files.append(str(values_file))
        
        # Delete chart directory if exists
        if chart_dir.exists():
            shutil.rmtree(chart_dir)
            deleted_files.append(str(chart_dir))
        
        if not deleted_files:
            raise HTTPException(status_code=404, detail=f"No values or chart files found for {app_name}")
        
        return {
            "message": f"Deleted Helm files for {app_name}",
            "app_name": app_name,
            "deleted_files": deleted_files
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting values file: {str(e)}")

@router.get("/helm/kube-context")
async def get_kubernetes_context():
    """Get current Kubernetes context information"""
    try:
        # Get current context
        current_context_result = await asyncio.create_subprocess_exec(
            "kubectl", "config", "current-context",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await current_context_result.communicate()
        
        if current_context_result.returncode != 0:
            return {
                "context": None,
                "cluster": None,
                "namespace": None,
                "user": None,
                "connected": False,
                "error": stderr.decode().strip() if stderr else "Unable to get current context"
            }
        
        current_context = stdout.decode().strip()
        
        # Get cluster info
        cluster_info_result = await asyncio.create_subprocess_exec(
            "kubectl", "config", "view", "--minify", "-o", "jsonpath={.clusters[0].name}",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        cluster_stdout, _ = await cluster_info_result.communicate()
        cluster_name = cluster_stdout.decode().strip() if cluster_info_result.returncode == 0 else current_context
        
        # Get current namespace
        namespace_result = await asyncio.create_subprocess_exec(
            "kubectl", "config", "view", "--minify", "-o", "jsonpath={.contexts[0].context.namespace}",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        namespace_stdout, _ = await namespace_result.communicate()
        current_namespace = namespace_stdout.decode().strip() or "default"
        
        # Get current user
        user_result = await asyncio.create_subprocess_exec(
            "kubectl", "config", "view", "--minify", "-o", "jsonpath={.contexts[0].context.user}",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        user_stdout, _ = await user_result.communicate()
        current_user = user_stdout.decode().strip()
        
        # Test cluster connectivity
        test_result = await asyncio.create_subprocess_exec(
            "kubectl", "cluster-info", "--request-timeout=5s",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        await test_result.communicate()
        connected = test_result.returncode == 0
        
        return {
            "context": current_context,
            "cluster": cluster_name,
            "namespace": current_namespace,
            "user": current_user,
            "connected": connected
        }
    
    except Exception as e:
        return {
            "context": None,
            "cluster": None,
            "namespace": None,
            "user": None,
            "connected": False,
            "error": str(e)
        }

# @router.post("/helm/complete-pipeline")
# async def complete_helm_pipeline(background_tasks: BackgroundTasks):
#     """Complete pipeline: Generate values → Deploy all applications"""
#     try:
#         helm_service = HelmService()
        
#         # Step 1: Generate values from Excel
#         excel_files = [f for f in os.listdir(UPLOAD_DIR) if f.endswith(('.xlsx', '.xls'))]
#         if not excel_files:
#             raise HTTPException(status_code=404, detail="No Excel file found")
        
#         latest_file = max(excel_files, key=lambda x: os.path.getctime(os.path.join(UPLOAD_DIR, x)))
#         excel_path = os.path.join(UPLOAD_DIR, latest_file)
        
#         # Generate values
#         generated_files = await helm_service.generate_values_from_excel(excel_path, force_regenerate=True)
        
#         # Step 2: Deploy all applications
#         deployment_results = await helm_service.deploy_all_applications()
        
#         return {
#             "message": "Complete Helm pipeline executed successfully",
#             "excel_file_used": latest_file,
#             "generated_values": len(generated_files),
#             "deployment_results": deployment_results,
#             "successful_deployments": len([r for r in deployment_results if r["status"] == "success"]),
#             "pipeline_status": "completed"
#         }
    
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=f"Pipeline execution failed: {str(e)}")
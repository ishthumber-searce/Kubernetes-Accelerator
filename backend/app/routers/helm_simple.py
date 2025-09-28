# """
# Simple Helm Router for application deployments
# Clean API endpoints with proper error handling
# """
# from fastapi import APIRouter, HTTPException
# from fastapi.responses import JSONResponse
# from typing import Dict, List, Any, Optional
# from pydantic import BaseModel
# import logging

# import sys
# import os
# sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# from helms.helm_manager import HelmManager

# router = APIRouter()
# logger = logging.getLogger(__name__)

# # Initialize Helm Manager
# helm_manager = HelmManager()

# class HelmConfig(BaseModel):
#     """Configuration model for Helm deployments"""
#     replicas: int = 2
#     image_tag: str = "v1.0.0"
#     resources_cpu_request: str = "200m"
#     resources_cpu_limit: str = "1000m"
#     resources_memory_request: str = "256Mi"
#     resources_memory_limit: str = "1Gi"
#     hpa_enabled: bool = True
#     hpa_min_replicas: int = 2
#     hpa_max_replicas: int = 10
#     hpa_target_cpu: int = 70
#     service_type: str = "ClusterIP"
#     ingress_enabled: bool = True
#     ingress_host: str = "test-app.example.com"
#     env_vars: Dict[str, str] = {
#         "VAR_1": "df",
#         "VAR_2": "ff"
#     }
#     selected_resources: List[str] = ["Deployment", "Service", "HorizontalPodAutoscaler", "Ingress"]
    

# class DeploymentRequest(BaseModel):
#     """Request model for deployments"""
#     namespace: str = "default"

# class SaveConfigRequest(BaseModel):
#     """Request model for saving configuration"""
#     config: HelmConfig

# @router.get("/health")
# async def health_check():
#     """Check Helm and Kubernetes health status"""
#     try:
#         status = helm_manager.get_health_status()
#         return JSONResponse(
#             status_code=200,
#             content={
#                 "status": "healthy" if all(status.values()) else "degraded",
#                 "details": status
#             }
#         )
#     except Exception as e:
#         logger.error(f"Health check failed: {str(e)}")
#         return JSONResponse(
#             status_code=500,
#             content={
#                 "status": "error", 
#                 "message": str(e)
#             }
#         )

# @router.post("/save-config/{app_name}")
# async def save_configuration(app_name: str, request: SaveConfigRequest):
#     """Save Helm configuration for an application"""
#     try:
#         logger.info(f"Saving configuration for {app_name}")
#         config_dict = request.config.dict()
        
#         # Set default ingress host if not provided
#         if not config_dict.get('ingress_host'):
#             config_dict['ingress_host'] = f"{app_name}.example.com"
        
#         success = helm_manager.save_configuration(app_name, config_dict)
        
#         if success:
#             return JSONResponse(
#                 status_code=200,
#                 content={
#                     "message": f"Configuration saved for {app_name}",
#                     "app_name": app_name,
#                     "config": config_dict
#                 }
#             )
#         else:
#             raise HTTPException(
#                 status_code=500, 
#                 detail=f"Failed to save configuration for {app_name}"
#             )
            
#     except Exception as e:
#         logger.error(f"Error saving configuration for {app_name}: {str(e)}")
#         raise HTTPException(
#             status_code=500,
#             detail=f"Error saving configuration: {str(e)}"
#         )

# @router.post("/deploy/{app_name}")
# async def deploy_application(app_name: str, config: HelmConfig, request: DeploymentRequest = DeploymentRequest()):
#     """Deploy an application using Helm"""
#     try:
#         logger.info(f"Deploying application {app_name} to namespace {request.namespace}")
#         config_dict = config.dict()
        
#         # Set default ingress host if not provided
#         if not config_dict.get('ingress_host'):
#             config_dict['ingress_host'] = f"{app_name}.example.com"
        
#         success = helm_manager.deploy_application(app_name, config_dict, request.namespace)
        
#         if success:
#             return JSONResponse(
#                 status_code=200,
#                 content={
#                     "message": f"Successfully deployed {app_name}",
#                     "app_name": app_name,
#                     "namespace": request.namespace,
#                     "config": config_dict
#                 }
#             )
#         else:
#             raise HTTPException(
#                 status_code=500, 
#                 detail=f"Failed to deploy {app_name}"
#             )
            
#     except Exception as e:
#         logger.error(f"Error deploying {app_name}: {str(e)}")
#         raise HTTPException(
#             status_code=500,
#             detail=f"Deployment failed: {str(e)}"
#         )

# @router.post("/save-and-deploy/{app_name}")
# async def save_and_deploy(app_name: str, config: HelmConfig, request: DeploymentRequest = DeploymentRequest()):
#     """Save configuration and deploy application in one step"""
#     print(config)
#     try:
#         logger.info(f"Saving configuration and deploying {app_name}")
#         config_dict = config.dict()
#         print(config_dict)
        
#         # Set default ingress host if not provided
#         if not config_dict.get('ingress_host'):
#             config_dict['ingress_host'] = f"{app_name}.example.com"
        
#         # First save the configuration
#         save_success = helm_manager.save_configuration(app_name, config_dict)
#         if not save_success:
#             raise HTTPException(
#                 status_code=500,
#                 detail=f"Failed to save configuration for {app_name}"
#             )
        
#         # Then deploy
#         deploy_success = helm_manager.deploy_application(app_name, config_dict, request.namespace)
#         if not deploy_success:
#             raise HTTPException(
#                 status_code=500,
#                 detail=f"Configuration saved but deployment failed for {app_name}"
#             )
        
#         return JSONResponse(
#             status_code=200,
#             content={
#                 "message": f"Successfully saved and deployed {app_name}",
#                 "app_name": app_name,
#                 "namespace": request.namespace,
#                 "config": config_dict
#             }
#         )
        
#     except HTTPException:
#         raise
#     except Exception as e:
#         logger.error(f"Error in save and deploy for {app_name}: {str(e)}")
#         raise HTTPException(
#             status_code=500,
#             detail=f"Save and deploy failed: {str(e)}"
#         )

# @router.get("/status/{app_name}")
# async def get_application_status(app_name: str, namespace: str = "default"):
#     """Get the status of a deployed application"""
#     try:
#         status = helm_manager.get_release_status(app_name, namespace)
        
#         if status:
#             return JSONResponse(
#                 status_code=200,
#                 content={
#                     "app_name": app_name,
#                     "namespace": namespace,
#                     "status": status
#                 }
#             )
#         else:
#             return JSONResponse(
#                 status_code=404,
#                 content={
#                     "message": f"Application {app_name} not found in namespace {namespace}"
#                 }
#             )
            
#     except Exception as e:
#         logger.error(f"Error getting status for {app_name}: {str(e)}")
#         raise HTTPException(
#             status_code=500,
#             detail=f"Error getting application status: {str(e)}"
#         )

# @router.delete("/uninstall/{app_name}")
# async def uninstall_application(app_name: str, namespace: str = "default"):
#     """Uninstall an application"""
#     try:
#         success = helm_manager.uninstall_application(app_name, namespace)
        
#         if success:
#             return JSONResponse(
#                 status_code=200,
#                 content={
#                     "message": f"Successfully uninstalled {app_name}",
#                     "app_name": app_name,
#                     "namespace": namespace
#                 }
#             )
#         else:
#             raise HTTPException(
#                 status_code=500,
#                 detail=f"Failed to uninstall {app_name}"
#             )
            
#     except Exception as e:
#         logger.error(f"Error uninstalling {app_name}: {str(e)}")
#         raise HTTPException(
#             status_code=500,
#             detail=f"Uninstall failed: {str(e)}"
#         )

# @router.get("/releases")
# async def list_releases(namespace: str = "default"):
#     """List all Helm releases"""
#     try:
#         releases = helm_manager.list_releases(namespace)
#         return JSONResponse(
#             status_code=200,
#             content={
#                 "namespace": namespace,
#                 "releases": releases
#             }
#         )
        
#     except Exception as e:
#         logger.error(f"Error listing releases: {str(e)}")
#         raise HTTPException(
#             status_code=500,
#             detail=f"Error listing releases: {str(e)}"
#         )

# @router.get("/apps")
# async def list_available_apps():
#     """List available applications (simplified version)"""
#     try:
#         # For now, return a simple list of apps that could be deployed
#         # In a real implementation, this might scan the charts directory
#         # or read from a database
#         sample_apps = [
#             {
#                 "id": "app-1",
#                 "name": "app-1", 
#                 "description": "Sample Application 1"
#             },
#             {
#                 "id": "app-2", 
#                 "name": "app-2",
#                 "description": "Sample Application 2"
#             },
#             {
#                 "id": "backend",
#                 "name": "backend", 
#                 "description": "Backend Service"
#             }
#         ]
        
#         return JSONResponse(
#             status_code=200,
#             content={
#                 "apps": sample_apps
#             }
#         )
        
#     except Exception as e:
#         logger.error(f"Error listing apps: {str(e)}")
#         raise HTTPException(
#             status_code=500,
#             detail=f"Error listing applications: {str(e)}"
#         )
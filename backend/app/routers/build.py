"""
Build router for Docker image building and pushing operations
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
import os
import asyncio
import json
from typing import Dict, Any
import sys
sys.path.append('..')

from app.services.dockerfile_creation import create_dockerfiles_for_all_apps, load_configs_from_excel
from app.services.build_and_push import build_image, push_image, build_app_from_config, BuildPushError

router = APIRouter()

# it should be the backend folder not the router folder
# BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Debug print to verify BASE_DIR
# print("Base dir for build router:", BASE_DIR) #Base dir for build router: /Users/ish.thumber/Downloads/Ish/Eks-axl/backend/app
UPLOAD_DIR = "uploads"
OUTPUT_DIR = "output"

def process_excel_and_generate(excel_path: str, output_dir: str):
    create_dockerfiles_for_all_apps(excel_path, output_dir)

@router.post("/generate-dockerfiles")
async def generate_dockerfiles(background_tasks: BackgroundTasks):
    """Generate Dockerfiles from the most recent Excel configuration"""
    try:
        # Ensure upload dir exists
        if not os.path.exists(UPLOAD_DIR):
            raise HTTPException(status_code=404, detail="Upload directory not found")

        # Find latest Excel
        excel_files = [f for f in os.listdir(UPLOAD_DIR) if f.endswith(('.xlsx', '.xls'))]
        if not excel_files:
            raise HTTPException(status_code=404, detail="No Excel file found")

        latest_file = max(excel_files, key=lambda x: os.path.getmtime(os.path.join(UPLOAD_DIR, x)))
        excel_path = os.path.join(UPLOAD_DIR, latest_file)

        # Run in background
        background_tasks.add_task(process_excel_and_generate, excel_path, OUTPUT_DIR)

        # Pre-list apps that already exist
        app_folders = [
            d for d in os.listdir(OUTPUT_DIR)
            if os.path.isdir(os.path.join(OUTPUT_DIR, d)) and not d.startswith('.')
        ]

        return {
            "message": "Dockerfile generation started",
            "excel_file_used": latest_file,
            "existing_apps": app_folders,
            "note": "Check output directory later for new Dockerfiles"
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating Dockerfiles: {str(e)}")

@router.get("/apps")
async def list_apps():
    """List all generated applications"""
    try:
        app_folders = [d for d in os.listdir(OUTPUT_DIR) if os.path.isdir(os.path.join(OUTPUT_DIR, d))]
        
        apps_info = []
        for app_name in app_folders:
            app_path = os.path.join(OUTPUT_DIR, app_name)
            dockerfile_exists = os.path.exists(os.path.join(app_path, "Dockerfile"))
            
            apps_info.append({
                "name": app_name,
                "path": app_path,
                "dockerfile_exists": dockerfile_exists
            })
        
        return {
            "apps": apps_info,
            "total_apps": len(apps_info)
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing apps: {str(e)}")

@router.post("/build/{app_name}")
async def build_app(app_name: str, background_tasks: BackgroundTasks):
    """Build Docker image for a specific app with GitHub or local context support"""
    try:
        # Load configurations from the most recent Excel file
        excel_files = [f for f in os.listdir(UPLOAD_DIR) if f.endswith(('.xlsx', '.xls'))]
        if not excel_files:
            raise HTTPException(status_code=404, detail="No Excel file found. Please upload a configuration file first.")
        
        latest_file = max(excel_files, key=lambda x: os.path.getctime(os.path.join(UPLOAD_DIR, x)))
        excel_path = os.path.join(UPLOAD_DIR, latest_file)
        
        # Load app configurations
        app_configs = load_configs_from_excel(excel_path)
        
        if app_name not in app_configs:
            available_apps = list(app_configs.keys())
            raise HTTPException(
                status_code=404, 
                detail=f"App '{app_name}' not found in Excel configuration. Available apps: {available_apps}"
            )
        
        # Check if Dockerfile exists (should be generated first)
        app_folder = os.path.join(OUTPUT_DIR, app_name)
        dockerfile_path = os.path.join(app_folder, "Dockerfile")
        if not os.path.exists(dockerfile_path):
            raise HTTPException(
                status_code=404, 
                detail=f"Dockerfile not found for {app_name}. Please generate Dockerfiles first using /generate-dockerfiles endpoint."
            )
        
        print(f"🚀 Building app: {app_name}")
        
        # Use the new configuration-based build function
        # This automatically detects GitHub context vs local build
        image_uri = build_app_from_config(
            app_name=app_name,
            app_configs=app_configs,
            output_dir=OUTPUT_DIR
        )
        return {
            "message": f"Build completed for {app_name}",
            "image_uri": image_uri,
            "app_name": app_name,
            "excel_file_used": latest_file
        }
    
    except BuildPushError as e:
        raise HTTPException(status_code=500, detail=f"Build error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")

@router.post("/push/{app_name}")
async def push_app(app_name: str):
    """Push Docker image for a specific app to ECR"""
    try:
        # Get AWS configuration from environment
        aws_account_id = os.getenv('AWS_ACCOUNT_ID')
        region = os.getenv('ECR_REGION', os.getenv('AWS_DEFAULT_REGION', 'ap-south-1'))
        
        if not aws_account_id:
            raise HTTPException(status_code=400, detail="AWS_ACCOUNT_ID not configured in environment")
        
        # Use the same repository naming logic as the build endpoint
        repo_name = app_name.lower().replace('_', '-')
        if len(repo_name) < 2:
            repo_name = f"k8s-app-{repo_name}"
        elif not repo_name.startswith(('k8s-', 'app-')):
            repo_name = f"k8s-{repo_name}"
        
        tag = "latest"
        image_uri = f"{aws_account_id}.dkr.ecr.{region}.amazonaws.com/{repo_name}:{tag}"
        
        # Push image
        push_image(image_uri)
        
        return {
            "message": f"Push completed for {app_name}",
            "image_uri": image_uri,
            "app_name": app_name
        }
    
    except BuildPushError as e:
        raise HTTPException(status_code=500, detail=f"Push error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")

@router.post("/build-all")
async def build_all_apps():
    """Build Docker images for all apps"""
    try:
        # Get all app directories, not just those starting with "app_"
        app_folders = [d for d in os.listdir(OUTPUT_DIR) if os.path.isdir(os.path.join(OUTPUT_DIR, d)) and not d.startswith('.')]
        
        results = []
        for app_name in app_folders:
            try:
                app_folder = os.path.join(OUTPUT_DIR, app_name)
                
                # Use the same repository naming logic as the individual build
                repo_name = app_name.lower().replace('_', '-')
                if len(repo_name) < 2:
                    repo_name = f"k8s-app-{repo_name}"
                elif not repo_name.startswith(('k8s-', 'app-')):
                    repo_name = f"k8s-{repo_name}"
                
                tag = "latest"
                
                # Use environment variables for AWS config
                image_uri = build_image(
                    folder=app_folder,
                    repo_name=repo_name,
                    tag=tag
                )
                
                results.append({
                    "app_name": app_name,
                    "status": "success",
                    "image_uri": image_uri
                })
            
            except Exception as e:
                results.append({
                    "app_name": app_name,
                    "status": "failed",
                    "error": str(e)
                })
        
        return {
            "message": "Build all completed",
            "results": results,
            "total_apps": len(app_folders),
            "successful_builds": len([r for r in results if r["status"] == "success"])
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error building all apps: {str(e)}")

# List all the Pushed apps for reference
@router.get("/pushed-apps")
async def list_pushed_apps():
    """List all pushed apps in ECR for reference"""
    try:
        # Get AWS configuration from environment
        aws_account_id = os.getenv('AWS_ACCOUNT_ID')
        region = os.getenv('ECR_REGION', os.getenv('AWS_DEFAULT_REGION', 'ap-south-1'))
        
        if not aws_account_id:
            raise HTTPException(status_code=400, detail="AWS_ACCOUNT_ID not configured in environment")
        
        import boto3
        ecr = boto3.client('ecr', region_name=region)
        
        repositories = ecr.describe_repositories()['repositories']
        
        all_images = []
        for repo in repositories:
            repo_name = repo['repositoryName']
            images = ecr.list_images(repositoryName=repo_name)['imageIds']
            for img in images:
                tag = img.get('imageTag', 'latest')
                image_uri = f"{aws_account_id}.dkr.ecr.{region}.amazonaws.com/{repo_name}:{tag}"
                all_images.append({
                    "repository": repo_name,
                    "tag": tag,
                    "image_uri": image_uri
                })
        
        print("📦 Total pushed apps found:", len(all_images))
        print("pushed apps", all_images)
        return {
            "total_repositories": len(repositories),
            "total_images": len(all_images),
            "images": all_images
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing pushed images: {str(e)}")



# All pushed apps within the Xlsx file
@router.get("/pushed-apps-from-excel")
async def list_pushed_apps_from_excel():
    """List all pushed apps that were defined in the latest Excel configuration"""
    try:
        # Find the most recent Excel file
        excel_files = [f for f in os.listdir(UPLOAD_DIR) if f.endswith(('.xlsx', '.xls'))]
        if not excel_files:
            raise HTTPException(status_code=404, detail="No Excel file found")
        
        latest_file = max(excel_files, key=lambda x: os.path.getctime(os.path.join(UPLOAD_DIR, x)))
        excel_path = os.path.join(UPLOAD_DIR, latest_file)
        
        # Load app configurations
        app_configs = load_configs_from_excel(excel_path)
        defined_apps = list(app_configs.keys())
        
        # Get AWS configuration from environment
        aws_account_id = os.getenv('AWS_ACCOUNT_ID')
        region = os.getenv('ECR_REGION', os.getenv('AWS_DEFAULT_REGION', 'ap-south-1'))
        
        if not aws_account_id:
            raise HTTPException(status_code=400, detail="AWS_ACCOUNT_ID not configured in environment")
        
        import boto3
        ecr = boto3.client('ecr', region_name=region)
        
        repositories = ecr.describe_repositories()['repositories']
        
        pushed_apps = []
        for repo in repositories:
            repo_name = repo['repositoryName']
            if repo_name in [app.lower().replace('_', '-') for app in defined_apps]:
                images = ecr.list_images(repositoryName=repo_name)['imageIds']
                for img in images:
                    tag = img.get('imageTag', 'latest')
                    image_uri = f"{aws_account_id}.dkr.ecr.{region}.amazonaws.com/{repo_name}:{tag}"
                    pushed_apps.append({
                        "repository": repo_name,
                        "tag": tag,
                        "image_uri": image_uri
                    })
        
        print(f"📦 Total pushed apps found from Excel-defined apps: {len(pushed_apps)}")
        print("pushed apps from excel", pushed_apps)
        return {
            "excel_file_used": latest_file,
            "defined_apps_count": len(defined_apps),
            "pushed_apps_count": len(pushed_apps),
            "pushed_apps": pushed_apps
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing pushed images from Excel-defined apps: {str(e)}")
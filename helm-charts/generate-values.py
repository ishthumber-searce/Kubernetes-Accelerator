#!/usr/bin/env python3
"""
Helm Chart Values Generator

This script reads application data from Excel and generates individual values.yaml files
for each application to be deployed using the generic Helm chart template.
"""

import pandas as pd
import yaml
import os
import sys
from pathlib import Path
import argparse

def load_excel_data(excel_path):
    """Load application data from Excel file"""
    try:
        # Try to read the Excel file
        df = pd.read_excel(excel_path)
        print(f"✅ Loaded Excel file: {excel_path}")
        print(f"📊 Found {len(df)} applications")
        return df
    except Exception as e:
        print(f"❌ Error reading Excel file: {e}")
        sys.exit(1)

def generate_values_file(app_data, ecr_account_id="088585194665", ecr_region="ap-south-1"):
    """Generate values.yaml content for a specific application"""
    
    # Extract application details (adjust column names as per your Excel)
    app_name = str(app_data.get('name', app_data.get('app_name', 'unknown-app'))).lower().replace(' ', '-')
    app_port = int(app_data.get('port', app_data.get('app_port', 8080)))
    
    # Generate ECR repository URL
    ecr_repository = f"{ecr_account_id}.dkr.ecr.{ecr_region}.amazonaws.com/{app_name}"
    
    values = {
        'app': {
            'name': app_name,
            'version': 'latest',
            'port': app_port
        },
        'image': {
            'repository': ecr_repository,
            'tag': 'latest',
            'pullPolicy': 'Always'
        },
        'ecr': {
            'enabled': True,
            'accountId': ecr_account_id,
            'region': ecr_region,
            'secretName': 'ecr-registry-secret'
        },
        'service': {
            'enabled': True,
            'type': 'ClusterIP',
            'port': 80,
            'targetPort': app_port
        },
        'resources': {
            'requests': {
                'cpu': '100m',
                'memory': '128Mi'
            },
            'limits': {
                'cpu': '500m',
                'memory': '512Mi'
            }
        },
        'autoscaling': {
            'enabled': True,
            'minReplicas': 2,
            'maxReplicas': 10,
            'targetCPUUtilizationPercentage': 70,
            'targetMemoryUtilizationPercentage': 80
        },
        'healthCheck': {
            'enabled': True,
            'livenessProbe': {
                'httpGet': {
                    'path': '/health',
                    'port': 'http'
                },
                'initialDelaySeconds': 30,
                'periodSeconds': 10
            },
            'readinessProbe': {
                'httpGet': {
                    'path': '/health',
                    'port': 'http'
                },
                'initialDelaySeconds': 5,
                'periodSeconds': 5
            }
        }
    }
    
    # Add environment variables if present in Excel
    env_vars = []
    for key, value in app_data.items():
        if key.startswith('env_') and pd.notna(value):
            env_name = key.replace('env_', '').upper()
            env_vars.append({'name': env_name, 'value': str(value)})
    
    if env_vars:
        values['env'] = env_vars
    
    return values

def create_values_files(df, output_dir):
    """Create individual values files for each application"""
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)
    
    created_files = []
    
    for index, row in df.iterrows():
        try:
            # Generate values for this app
            values = generate_values_file(row)
            app_name = values['app']['name']
            
            # Create values file
            values_file = output_path / f"{app_name}-values.yaml"
            
            with open(values_file, 'w') as f:
                yaml.dump(values, f, default_flow_style=False, indent=2)
            
            created_files.append({
                'app': app_name,
                'file': str(values_file),
                'repository': values['image']['repository']
            })
            
            print(f"✅ Created values file for {app_name}: {values_file}")
            
        except Exception as e:
            print(f"❌ Error creating values file for row {index}: {e}")
    
    return created_files

def generate_deployment_script(created_files, output_dir):
    """Generate a deployment script for all applications"""
    script_content = """#!/bin/bash

# Auto-generated deployment script for all applications
# Generated from Excel data using Helm charts

set -e

# Colors for output
RED='\\033[0;31m'
GREEN='\\033[0;32m'
YELLOW='\\033[1;33m'
BLUE='\\033[0;34m'
NC='\\033[0m' # No Color

echo -e "${BLUE}🚀 Starting deployment of all applications...${NC}"

# Check prerequisites
echo -e "${YELLOW}🔍 Checking prerequisites...${NC}"

if ! command -v kubectl &> /dev/null; then
    echo -e "${RED}❌ kubectl not found. Please install kubectl.${NC}"
    exit 1
fi

if ! command -v helm &> /dev/null; then
    echo -e "${RED}❌ helm not found. Please install Helm.${NC}"
    exit 1
fi

if ! kubectl cluster-info &> /dev/null; then
    echo -e "${RED}❌ Not connected to Kubernetes cluster.${NC}"
    exit 1
fi

# Create ECR secret first
echo -e "${YELLOW}🔐 Creating ECR registry secret...${NC}"
if [ -f "../backend/create-ecr-secret.sh" ]; then
    cd ../backend
    chmod +x create-ecr-secret.sh
    ./create-ecr-secret.sh
    cd ../helm-charts
else
    echo -e "${YELLOW}⚠️  ECR secret script not found. Make sure ECR secret exists.${NC}"
fi

# Deploy each application
"""

    for app in created_files:
        app_name = app['app']
        values_file = os.path.basename(app['file'])
        
        script_content += f"""
echo -e "${{YELLOW}}📦 Deploying {app_name}...${{NC}}"
helm upgrade --install {app_name} ./app-template \\
    --values ./values/{values_file} \\
    --wait --timeout=300s

if [ $? -eq 0 ]; then
    echo -e "${{GREEN}}✅ {app_name} deployed successfully${{NC}}"
else
    echo -e "${{RED}}❌ Failed to deploy {app_name}${{NC}}"
fi
"""

    script_content += """
echo -e "${GREEN}🎉 All applications deployed!${NC}"
echo -e "${YELLOW}📊 Checking status...${NC}"

# Show status of all deployments
kubectl get pods -l "heritage=Helm"
echo ""
kubectl get svc -l "heritage=Helm"
echo ""
kubectl get hpa -l "heritage=Helm"

echo -e "${BLUE}📝 Useful commands:${NC}"
echo "• View all pods: kubectl get pods -l 'heritage=Helm'"
echo "• View specific app: kubectl get all -l 'app=<app-name>'"
echo "• Port forward: kubectl port-forward svc/<app-name>-service 8080:80"
echo "• Scale app: helm upgrade <app-name> ./app-template --values ./values/<app-name>-values.yaml --set deployment.replicaCount=5"
"""

    script_path = Path(output_dir) / "deploy-all.sh"
    with open(script_path, 'w') as f:
        f.write(script_content)
    
    os.chmod(script_path, 0o755)
    print(f"✅ Created deployment script: {script_path}")

def main():
    parser = argparse.ArgumentParser(description='Generate Helm values files from Excel data')
    parser.add_argument('excel_file', help='Path to Excel file containing application data')
    parser.add_argument('--output-dir', '-o', default='./values', help='Output directory for values files')
    parser.add_argument('--ecr-account', default='088585194665', help='AWS ECR account ID')
    parser.add_argument('--ecr-region', default='ap-south-1', help='AWS ECR region')
    
    args = parser.parse_args()
    
    print(f"🎯 Generating Helm values from: {args.excel_file}")
    
    # Load Excel data
    df = load_excel_data(args.excel_file)
    
    # Create values files
    created_files = create_values_files(df, args.output_dir)
    
    # Generate deployment script
    generate_deployment_script(created_files, '.')
    
    print(f"\n🎉 Successfully generated {len(created_files)} values files!")
    print(f"📁 Output directory: {args.output_dir}")
    
    print(f"\n📋 Generated applications:")
    for app in created_files:
        print(f"  • {app['app']} -> {app['file']}")
    
    print(f"\n🚀 To deploy all applications:")
    print(f"  ./deploy-all.sh")
    
    print(f"\n🎯 To deploy individual application:")
    print(f"  helm install <app-name> ./app-template --values ./values/<app-name>-values.yaml")

if __name__ == "__main__":
    main()

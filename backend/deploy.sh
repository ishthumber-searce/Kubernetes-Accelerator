#!/bin/bash

# Complete deployment script for test-backend application
# This script will deploy the backend with service and HPA

set -e

echo "🚀 Starting backend deployment..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if kubectl is available
if ! command -v kubectl &> /dev/null; then
    echo -e "${RED}❌ kubectl is not installed. Please install kubectl first.${NC}"
    exit 1
fi

# Check if connected to cluster
if ! kubectl cluster-info &> /dev/null; then
    echo -e "${RED}❌ Not connected to Kubernetes cluster. Please configure kubectl.${NC}"
    exit 1
fi

echo -e "${YELLOW}📋 Current cluster info:${NC}"
kubectl cluster-info

# Create ECR secret first
echo -e "\n${YELLOW}🔐 Creating ECR registry secret...${NC}"
if [ -f "./create-ecr-secret.sh" ]; then
    chmod +x ./create-ecr-secret.sh
    ./create-ecr-secret.sh
else
    echo -e "${RED}❌ create-ecr-secret.sh not found${NC}"
    exit 1
fi

# Deploy the application
echo -e "\n${YELLOW}🏗️  Deploying backend application...${NC}"

# Apply deployment
echo "Applying deployment..."
kubectl apply -f deployment.yaml

# Apply service
echo "Applying service..."
kubectl apply -f service.yaml

# Check if metrics server is available before applying HPA
echo -e "\n${YELLOW}🔍 Checking metrics server...${NC}"
if kubectl top nodes &> /dev/null; then
    echo "Metrics server is available. Applying HPA..."
    kubectl apply -f hpa.yaml
else
    echo -e "${YELLOW}⚠️  Metrics server not found. HPA will not work without it.${NC}"
    echo "To install metrics server:"
    echo "kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml"
    echo ""
    echo "Applying HPA anyway (it will be pending until metrics server is available)..."
    kubectl apply -f hpa.yaml
fi

# Wait for deployment to be ready
echo -e "\n${YELLOW}⏳ Waiting for deployment to be ready...${NC}"
kubectl wait --for=condition=available --timeout=300s deployment/test-backend

# Display status
echo -e "\n${GREEN}✅ Deployment completed!${NC}"
echo -e "\n${YELLOW}📊 Current status:${NC}"

echo -e "\n🔹 Pods:"
kubectl get pods -l app=test-backend

echo -e "\n🔹 Services:"
kubectl get svc -l app=test-backend

echo -e "\n🔹 HPA:"
kubectl get hpa test-backend-hpa

echo -e "\n🔹 Deployment:"
kubectl get deployment test-backend

# Show service endpoints
echo -e "\n${YELLOW}🌐 Service Information:${NC}"
kubectl describe svc test-backend-service

echo -e "\n${GREEN}🎉 Backend deployment successful!${NC}"
echo -e "\n${YELLOW}📝 Useful commands:${NC}"
echo "• View pods: kubectl get pods -l app=test-backend"
echo "• View logs: kubectl logs -l app=test-backend"
echo "• View HPA: kubectl get hpa"
echo "• Port forward: kubectl port-forward svc/test-backend-service 8080:80"
echo "• Scale manually: kubectl scale deployment test-backend --replicas=3"
#!/bin/bash

# Simple script to create ECR registry secret using AWS credentials
# Make sure your AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY are set in your environment
# or AWS CLI is configured with your admin credentials

# Variables
AWS_ACCOUNT_ID="088585194665"
AWS_REGION="ap-south-1"
SECRET_NAME="ecr-registry-secret"
NAMESPACE="default"

echo "Creating ECR registry secret for Kubernetes using AWS credentials..."

# Check if AWS CLI is available
if ! command -v aws &> /dev/null; then
    echo "Error: AWS CLI is not installed. Please install AWS CLI first."
    exit 1
fi

# Get ECR login token using your AWS credentials
echo "Getting ECR login token..."
TOKEN=$(aws ecr get-login-password --region $AWS_REGION)

if [ $? -ne 0 ]; then
    echo "Error: Failed to get ECR login token."
    echo "Make sure your AWS credentials are configured correctly:"
    echo "  - AWS_ACCESS_KEY_ID"
    echo "  - AWS_SECRET_ACCESS_KEY" 
    echo "Or run: aws configure"
    exit 1
fi

# Delete existing secret if it exists
kubectl delete secret $SECRET_NAME -n $NAMESPACE --ignore-not-found=true

# Create the Docker registry secret
echo "Creating Kubernetes secret..."
kubectl create secret docker-registry $SECRET_NAME \
    --docker-server=${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com \
    --docker-username=AWS \
    --docker-password=$TOKEN \
    --namespace=$NAMESPACE

if [ $? -eq 0 ]; then
    echo "✅ Successfully created ECR registry secret: $SECRET_NAME"
    echo ""
    echo "You can now deploy your application:"
    echo "  kubectl apply -f deployment.yaml"
else
    echo "❌ Error: Failed to create ECR registry secret"
    exit 1
fi

# Verify the secret was created
echo ""
echo "Verifying secret creation..."
kubectl get secret $SECRET_NAME -n $NAMESPACE

echo ""
echo "🎉 ECR registry secret setup complete!"
echo ""
echo "⚠️  Note: ECR tokens expire every 12 hours."
echo "   You'll need to run this script again if the token expires."
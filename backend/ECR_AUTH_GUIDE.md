# ECR Authentication Setup Guide

## Problem

The Kubernetes deployment is failing with `ErrImagePull` because it cannot authenticate with AWS ECR to pull the Docker image.

## Solution Options

### Option 1: Quick Fix - Manual Secret Creation

1. Run the ECR secret creation script:

   ```bash
   cd backend
   ./create-ecr-secret.sh
   ```

2. Apply the updated deployment:
   ```bash
   kubectl apply -f deployment.yaml
   ```

### Option 2: Automated Solution with IRSA (Recommended for EKS)

1. Create an IAM role with ECR permissions
2. Set up IRSA (IAM Roles for Service Accounts)
3. Apply the service account configuration:
   ```bash
   kubectl apply -f ecr-credentials.yaml
   ```

### Option 3: Automated Token Refresh

1. Set up the CronJob for automatic token refresh:
   ```bash
   kubectl apply -f ecr-token-cronjob.yaml
   ```

## Required IAM Permissions

The IAM role needs these permissions:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ecr:GetAuthorizationToken",
        "ecr:BatchCheckLayerAvailability",
        "ecr:GetDownloadUrlForLayer",
        "ecr:BatchGetImage"
      ],
      "Resource": "*"
    }
  ]
}
```

## Verification Commands

```bash
# Check if secret exists
kubectl get secrets ecr-registry-secret

# Check pod status
kubectl get pods -l app=test-backend

# Check deployment status
kubectl describe deployment test-backend

# Check pod logs for any issues
kubectl logs -l app=test-backend
```

## Notes

- ECR tokens expire every 12 hours
- The CronJob will automatically refresh tokens every 10 hours
- Make sure your AWS credentials are properly configured
- Ensure the ECR repository exists and is accessible

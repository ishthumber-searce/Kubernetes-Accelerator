# AWS Configuration for ECR Push

This document explains how to configure AWS credentials for pushing Docker images to Amazon ECR.

## Prerequisites

1. **AWS Account**: You need an active AWS account
2. **AWS CLI** (optional): For easier credential management
3. **Docker**: Installed and running on your machine

## Setting up AWS Credentials

### Method 1: Using .env File (Recommended for Development)

1. Copy your AWS credentials to the `.env` file in the `backend/` directory:

```bash
# AWS Configuration for ECR access
AWS_ACCESS_KEY_ID=your_access_key_here
AWS_SECRET_ACCESS_KEY=your_secret_key_here
AWS_DEFAULT_REGION=ap-south-1
AWS_ACCOUNT_ID=088585194665

# Optional: AWS Session Token (if using temporary credentials)
# AWS_SESSION_TOKEN=your_session_token_here

# ECR Configuration
ECR_REGION=ap-south-1
ECR_REPOSITORY_PREFIX=sample-test-repo

# Docker Build Configuration
DOCKER_BUILDKIT=1
SKIP_TRIVY_SCAN=true
```

2. Replace the placeholder values with your actual AWS credentials:
   - `AWS_ACCESS_KEY_ID`: Your AWS access key ID
   - `AWS_SECRET_ACCESS_KEY`: Your AWS secret access key
   - `AWS_ACCOUNT_ID`: Your AWS account ID (12-digit number)

### Method 2: Using AWS CLI (Alternative)

If you have AWS CLI installed, you can configure credentials using:

```bash
aws configure
```

This will store credentials in `~/.aws/credentials` which boto3 can automatically use.

### Method 3: Environment Variables (Production)

For production deployments, set environment variables directly:

```bash
export AWS_ACCESS_KEY_ID="your_access_key_here"
export AWS_SECRET_ACCESS_KEY="your_secret_key_here"
export AWS_DEFAULT_REGION="ap-south-1"
export AWS_ACCOUNT_ID="088585194665"
```

## Getting AWS Credentials

### For IAM Users:

1. Go to AWS Console → IAM → Users
2. Select your user or create a new one
3. Go to "Security credentials" tab
4. Click "Create access key"
5. Download the credentials securely

### Required Permissions:

Your AWS user/role needs the following permissions for ECR operations:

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
        "ecr:GetRepositoryPolicy",
        "ecr:DescribeRepositories",
        "ecr:ListImages",
        "ecr:DescribeImages",
        "ecr:BatchGetImage",
        "ecr:InitiateLayerUpload",
        "ecr:UploadLayerPart",
        "ecr:CompleteLayerUpload",
        "ecr:PutImage",
        "ecr:CreateRepository"
      ],
      "Resource": "*"
    }
  ]
}
```

## Testing Your Configuration

1. Start your backend server:

```bash
cd backend
python -m uvicorn app.main:app --reload
```

2. Test AWS credentials:

```bash
curl http://localhost:8000/aws-status
```

You should see:

```json
{
  "aws_credentials_valid": true,
  "aws_account_id": "088585194665",
  "aws_default_region": "ap-south-1",
  "ecr_region": "ap-south-1",
  "env_file_loaded": true
}
```

## Troubleshooting

### Common Issues:

1. **"AWS credentials not found"**

   - Check that your `.env` file is in the `backend/` directory
   - Verify that AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY are set

2. **"Access Denied" errors**

   - Check that your IAM user has the required ECR permissions
   - Verify your AWS_ACCOUNT_ID is correct

3. **"Region not found"**
   - Check that AWS_DEFAULT_REGION is set to a valid AWS region
   - Verify ECR is available in your chosen region

### Debug Commands:

```bash
# Check if environment variables are loaded
curl http://localhost:8000/aws-status

# Test building an app (will validate AWS credentials)
curl -X POST http://localhost:8000/api/build/app_1

# Check app status
curl http://localhost:8000/api/apps
```

## Security Best Practices

1. **Never commit credentials to version control**
2. **Use IAM roles when possible** (especially in production)
3. **Rotate access keys regularly**
4. **Use least privilege principle** for IAM permissions
5. **Enable MFA** on your AWS account

## Production Deployment

For production deployments:

- Use IAM roles for EC2/ECS/Lambda
- Use AWS Secrets Manager for sensitive data
- Set environment variables through your deployment platform
- Never use hardcoded credentials in source code

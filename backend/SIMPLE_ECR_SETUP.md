# Simple ECR Authentication Setup

## Quick Setup Steps

### 1. Configure AWS Credentials

Make sure your AWS credentials are set up. You can do this in one of these ways:

**Option A: Environment Variables**

```bash
export AWS_ACCESS_KEY_ID="your-access-key"
export AWS_SECRET_ACCESS_KEY="your-secret-key"
export AWS_DEFAULT_REGION="ap-south-1"
```

**Option B: AWS CLI Configure**

```bash
aws configure
# Enter your Access Key ID
# Enter your Secret Access Key
# Enter region: ap-south-1
# Enter output format: json
```

### 2. Create ECR Secret

```bash
cd backend
chmod +x create-ecr-secret.sh
./create-ecr-secret.sh
```

### 3. Deploy Your Application

```bash
kubectl apply -f deployment.yaml
```

### 4. Verify Deployment

```bash
# Check pods status
kubectl get pods -l app=test-backend

# Check deployment status
kubectl describe deployment test-backend

# Check pod logs
kubectl logs -l app=test-backend
```

## Important Notes

- ✅ No service accounts needed
- ✅ Uses your existing AWS admin credentials
- ✅ Simple and straightforward setup
- ⚠️ ECR tokens expire every 12 hours
- ⚠️ Re-run the script if pods show ImagePullBackOff after 12 hours

## Troubleshooting

**If you get "ImagePullBackOff" error:**

1. Check if your ECR repository exists and has the image
2. Re-run the create-ecr-secret.sh script
3. Delete and recreate the pods:
   ```bash
   kubectl delete pods -l app=test-backend
   ```

**If AWS credentials don't work:**

1. Verify credentials: `aws sts get-caller-identity`
2. Check ECR permissions: `aws ecr describe-repositories --region ap-south-1`

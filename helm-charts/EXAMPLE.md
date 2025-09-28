# Example: Deploy Backend Application

This example shows how to deploy your backend application using the Helm chart.

## Quick Test

### 1. Create a test values file for your backend:

```bash
cd helm-charts
```

Create `values/test-backend-values.yaml`:

```yaml
app:
  name: test-backend
  port: 8000

image:
  repository: 088585194665.dkr.ecr.ap-south-1.amazonaws.com/backend
  tag: latest
  pullPolicy: Always

service:
  enabled: true
  type: ClusterIP
  port: 80
  targetPort: 8000

resources:
  requests:
    cpu: 100m
    memory: 128Mi
  limits:
    cpu: 500m
    memory: 512Mi

autoscaling:
  enabled: true
  minReplicas: 2
  maxReplicas: 10

env:
  - name: PORT
    value: "8000"
  - name: ENVIRONMENT
    value: "kubernetes"
```

### 2. Deploy using Helm:

```bash
# Make sure ECR secret exists
cd ../backend
./create-ecr-secret.sh

# Deploy with Helm
cd ../helm-charts
helm install test-backend ./app-template --values ./values/test-backend-values.yaml
```

### 3. Check deployment:

```bash
# Check all resources
kubectl get all -l app=test-backend

# Check HPA
kubectl get hpa test-backend-hpa

# Check logs
kubectl logs -l app=test-backend

# Port forward to test
kubectl port-forward svc/test-backend-service 8080:80
```

### 4. Test the application:

```bash
curl http://localhost:8080/health
```

### 5. Cleanup:

```bash
helm uninstall test-backend
```

## Compare: Manual vs Helm

### Before (Manual approach):

```bash
# Multiple files to manage
kubectl apply -f deployment.yaml
kubectl apply -f service.yaml
kubectl apply -f hpa.yaml
# Repeat for each application...
```

### After (Helm approach):

```bash
# Single command per application
helm install my-app ./app-template --values ./values/my-app-values.yaml

# Or deploy all applications at once
./deploy-all.sh
```

## Benefits Demonstrated

1. **Single Command Deployment**: `helm install` vs multiple `kubectl apply`
2. **Template Reuse**: Same chart for all applications
3. **Easy Configuration**: Just modify values file
4. **Version Management**: Helm tracks releases
5. **Easy Rollback**: `helm rollback`
6. **Batch Operations**: Deploy/upgrade all apps together

This approach scales from 1 to 100+ applications seamlessly! 🎯

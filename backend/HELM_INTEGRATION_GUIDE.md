# Backend Helm Integration Guide

## 🎯 Overview

This integration adds complete Helm automation to your existing FastAPI backend, creating an end-to-end pipeline from Excel → Docker Images → Kubernetes Deployment.

## 🔄 Complete Automation Flow

```mermaid
graph LR
    A[Excel Upload] --> B[Generate Dockerfiles]
    B --> C[Build & Push Images]
    C --> D[Generate Helm Values]
    D --> E[Deploy to Kubernetes]
    E --> F[Monitor Applications]
```

## 📋 New API Endpoints

### Helm Management Endpoints

| Method   | Endpoint                         | Description                      |
| -------- | -------------------------------- | -------------------------------- |
| `POST`   | `/api/helm/generate-values`      | Generate Helm values from Excel  |
| `GET`    | `/api/helm/apps`                 | List available Helm applications |
| `POST`   | `/api/helm/deploy/{app_name}`    | Deploy specific application      |
| `POST`   | `/api/helm/deploy-all`           | Deploy all applications          |
| `GET`    | `/api/helm/releases`             | List Helm releases               |
| `GET`    | `/api/helm/status/{app_name}`    | Get application status           |
| `DELETE` | `/api/helm/uninstall/{app_name}` | Uninstall application            |
| `POST`   | `/api/helm/upgrade/{app_name}`   | Upgrade application              |
| `GET`    | `/api/helm/values/{app_name}`    | Get application values           |
| `PUT`    | `/api/helm/values/{app_name}`    | Update application values        |
| `GET`    | `/api/helm/health`               | Check Helm/K8s health            |
| `POST`   | `/api/helm/complete-pipeline`    | Run complete automation pipeline |

## 🚀 Usage Examples

### 1. Generate Helm Values from Excel

```python
# API Call
POST /api/helm/generate-values
{
    "force_regenerate": false
}

# Response
{
    "message": "Helm values files generated successfully",
    "excel_file_used": "k8s_accelerator_input.xlsx",
    "generated_files": [
        {
            "app_name": "user-service",
            "values_file": "../helm-charts/values/user-service-values.yaml",
            "ecr_repository": "088585194665.dkr.ecr.ap-south-1.amazonaws.com/user-service"
        }
    ],
    "total_apps": 5
}
```

### 2. Deploy Single Application

```python
# API Call
POST /api/helm/deploy/user-service
{
    "app_name": "user-service",
    "namespace": "default",
    "wait": true,
    "timeout": "300s"
}

# Response
{
    "message": "Application user-service deployed successfully",
    "app_name": "user-service",
    "namespace": "default",
    "release_name": "user-service",
    "status": "deployed"
}
```

### 3. Complete Pipeline Automation

```python
# API Call
POST /api/helm/complete-pipeline

# Response
{
    "message": "Complete Helm pipeline executed successfully",
    "excel_file_used": "k8s_accelerator_input.xlsx",
    "generated_values": 5,
    "deployment_results": [
        {
            "app_name": "user-service",
            "status": "success",
            "release_info": {...}
        }
    ],
    "successful_deployments": 5,
    "pipeline_status": "completed"
}
```

## 🎯 Integration with Existing Flow

### Before Integration

```python
1. Upload Excel → /api/upload-excel
2. Generate Dockerfiles → /api/generate-dockerfiles
3. Build Images → /api/build-all
4. Manual Kubernetes deployment
```

### After Integration

```python
1. Upload Excel → /api/upload-excel
2. Generate Dockerfiles → /api/generate-dockerfiles
3. Build Images → /api/build-all
4. Generate Helm Values → /api/helm/generate-values
5. Deploy All Apps → /api/helm/deploy-all
   OR
4-5. Complete Pipeline → /api/helm/complete-pipeline
```

## 🔧 Configuration

### Environment Variables

```bash
# Existing
AWS_ACCOUNT_ID=088585194665
AWS_DEFAULT_REGION=ap-south-1
ECR_REGION=ap-south-1
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key

# New - Optional
HELM_TEMPLATE_DIR=../helm-charts/app-template
HELM_VALUES_DIR=../helm-charts/values
```

### Prerequisites

- Helm 3.x installed on backend server
- kubectl configured with cluster access
- Existing Docker/ECR setup working

## 📁 File Structure

```
backend/
├── app/
│   ├── routers/
│   │   ├── helm.py              # New Helm router
│   │   ├── upload.py            # Existing
│   │   ├── build.py             # Existing
│   │   └── ...
│   ├── services/
│   │   ├── helm_service.py      # New Helm service
│   │   ├── build_and_push.py    # Existing
│   │   └── ...
│   └── main.py                  # Updated to include Helm router
└── requirements.txt             # Updated with new dependencies
```

## 🎮 Frontend Integration

### New Component: HelmDashboard

```typescript
import HelmDashboard from "./components/HelmDashboard";

// Usage
<HelmDashboard onSuccess={(message) => showSuccess(message)} onError={(error) => showError(error)} />;
```

### Updated API Client

```typescript
// New functions available
import {
  generateHelmValues,
  deployHelmApp,
  deployAllHelmApps,
  getHelmReleases,
  runCompleteHelmPipeline,
} from "./api/client";
```

## 🚀 Deployment Scenarios

### Scenario 1: Individual App Deployment

```python
# 1. Upload Excel with 10 applications
# 2. Generate Dockerfiles for all
# 3. Build specific app
POST /api/build/user-service

# 4. Generate Helm values for all
POST /api/helm/generate-values

# 5. Deploy specific app
POST /api/helm/deploy/user-service
```

### Scenario 2: Bulk Deployment

```python
# 1. Upload Excel with 50 applications
# 2. Generate all Dockerfiles
POST /api/generate-dockerfiles

# 3. Build all images
POST /api/build-all

# 4. Complete Helm pipeline (values + deploy all)
POST /api/helm/complete-pipeline
```

### Scenario 3: Gradual Rollout

```python
# 1. Generate values for all apps
POST /api/helm/generate-values

# 2. Deploy in batches
POST /api/helm/deploy/critical-service-1
POST /api/helm/deploy/critical-service-2
# ... wait and verify ...
POST /api/helm/deploy-all  # Deploy remaining apps
```

## 📊 Monitoring & Management

### Health Checks

```python
GET /api/helm/health
# Returns Helm/K8s connectivity status
```

### Release Management

```python
# List all releases
GET /api/helm/releases

# Get specific app status
GET /api/helm/status/user-service

# Upgrade app (after image update)
POST /api/helm/upgrade/user-service

# Uninstall app
DELETE /api/helm/uninstall/user-service
```

## 🔄 CI/CD Integration

### GitHub Actions Example

```yaml
name: Deploy Applications
on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2

      - name: Upload Excel
        run: |
          curl -X POST "https://your-backend/api/upload-excel" \
            -F "file=@k8s_accelerator_input.xlsx"

      - name: Run Complete Pipeline
        run: |
          curl -X POST "https://your-backend/api/helm/complete-pipeline"
```

## 🎯 Benefits

### 1. **Massive Scale Reduction**

- ❌ Before: 3 YAML files × 50 apps = 150 files
- ✅ After: 1 API call → deploys all 50 apps

### 2. **End-to-End Automation**

- Excel → Docker → Kubernetes in one pipeline
- No manual kubectl commands needed

### 3. **Professional DevOps**

- Helm release management
- Version control and rollbacks
- Health monitoring

### 4. **Developer Experience**

- Web UI for all operations
- Real-time status updates
- Error handling and notifications

## ⚠️ Important Notes

1. **Helm Installation**: Backend server must have Helm 3.x installed
2. **Kubernetes Access**: kubectl must be configured with cluster access
3. **ECR Authentication**: Existing ECR secret creation still needed
4. **Health Endpoints**: Applications should expose `/health` endpoint
5. **Resource Limits**: Default limits applied, customize via values files

## 🔧 Troubleshooting

### Common Issues

**1. Helm Not Found**

```bash
# Install Helm on backend server
curl https://get.helm.sh/helm-v3.13.0-linux-amd64.tar.gz | tar -xz
sudo mv linux-amd64/helm /usr/local/bin/
```

**2. Kubernetes Connection**

```bash
# Verify kubectl access
kubectl cluster-info
```

**3. Template Directory Not Found**

```bash
# Ensure helm-charts directory exists relative to backend
ls -la ../helm-charts/app-template/
```

This integration transforms your application from a manual deployment tool into a professional, scalable Kubernetes deployment platform! 🚀

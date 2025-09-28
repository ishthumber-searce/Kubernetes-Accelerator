# Helm Charts for Application Deployment

This directory contains a generic Helm chart template that can be used to deploy any application from your Excel configuration file. This approach eliminates the need to manually create deployment, service, and HPA files for each application.

## 📁 Directory Structure

```
helm-charts/
├── app-template/              # Generic Helm chart template
│   ├── Chart.yaml            # Chart metadata
│   ├── values.yaml           # Default values
│   └── templates/            # Kubernetes resource templates
│       ├── deployment.yaml   # Deployment template
│       ├── service.yaml      # Service template
│       ├── hpa.yaml          # HPA template
│       ├── ingress.yaml      # Ingress template
│       ├── configmap.yaml    # ConfigMap template
│       └── _helpers.tpl      # Helper templates
├── generate-values.py        # Python script to generate values from Excel
├── values/                   # Generated values files (created automatically)
└── deploy-all.sh            # Auto-generated deployment script
```

## 🚀 Quick Start

### Prerequisites

- Helm 3.x installed
- kubectl configured
- Python 3.x with pandas and PyYAML
- Your Excel file with application configurations

### Step 1: Install Python Dependencies

```bash
pip install pandas openpyxl PyYAML
```

### Step 2: Generate Values Files from Excel

```bash
cd helm-charts
python generate-values.py ../k8s_accelerator_input.xlsx
```

This will:

- Read your Excel file
- Generate individual `values.yaml` files for each application
- Create a `deploy-all.sh` script for batch deployment

### Step 3: Deploy All Applications

```bash
./deploy-all.sh
```

Or deploy individual applications:

```bash
helm install my-app ./app-template --values ./values/my-app-values.yaml
```

## 📊 Excel File Format

Your Excel file should have columns like:

- `name` or `app_name`: Application name
- `port` or `app_port`: Application port
- `env_*`: Environment variables (e.g., `env_database_url`)

Example:
| name | port | env_database_url | env_redis_url |
|------|------|------------------|---------------|
| user-service | 8080 | postgres://... | redis://... |
| order-service | 8081 | postgres://... | redis://... |

## 🎯 Features

### ✅ **What's Included**

- **Deployment**: Rolling updates, resource limits, health checks
- **Service**: ClusterIP service with configurable ports
- **HPA**: CPU/Memory based autoscaling
- **Ingress**: Optional ingress with SSL support
- **ConfigMap**: Application configuration
- **ECR Integration**: Automatic ECR authentication

### ⚙️ **Configurable Options**

- Resource requests/limits
- Replica counts and autoscaling
- Health check endpoints
- Environment variables
- Port configurations
- Ingress rules

## 🔧 Customization

### Modify Default Values

Edit `app-template/values.yaml` to change defaults for all applications.

### Application-Specific Configuration

Modify individual values files in the `values/` directory.

### Example Custom Values

```yaml
# values/my-app-values.yaml
app:
  name: my-special-app
  port: 9000

resources:
  requests:
    cpu: 200m
    memory: 256Mi
  limits:
    cpu: 1000m
    memory: 1Gi

autoscaling:
  minReplicas: 3
  maxReplicas: 20

env:
  - name: DATABASE_URL
    value: "postgres://..."
  - name: REDIS_URL
    value: "redis://..."
```

## 📝 Commands

### Deploy Single Application

```bash
helm install user-service ./app-template --values ./values/user-service-values.yaml
```

### Upgrade Application

```bash
helm upgrade user-service ./app-template --values ./values/user-service-values.yaml
```

### Scale Application

```bash
helm upgrade user-service ./app-template --values ./values/user-service-values.yaml --set deployment.replicaCount=5
```

### Enable Ingress

```bash
helm upgrade user-service ./app-template --values ./values/user-service-values.yaml --set ingress.enabled=true --set ingress.hosts[0].host=api.example.com
```

### Check Status

```bash
helm list
kubectl get all -l app=user-service
kubectl get hpa
```

### Uninstall Application

```bash
helm uninstall user-service
```

## 🔍 Troubleshooting

### Common Issues

**1. ImagePullBackOff**

```bash
# Recreate ECR secret
cd ../backend
./create-ecr-secret.sh
```

**2. Health Check Failures**

- Ensure your application has `/health` endpoint
- Or modify health check path in values file

**3. HPA Not Working**

- Install metrics server:

```bash
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
```

**4. Values File Issues**

- Validate YAML syntax: `helm template ./app-template --values ./values/app-values.yaml`

### Debug Commands

```bash
# Check Helm template output
helm template my-app ./app-template --values ./values/my-app-values.yaml

# Check pod logs
kubectl logs -l app=my-app

# Describe resources
kubectl describe deployment my-app
kubectl describe service my-app-service
kubectl describe hpa my-app-hpa
```

## 🎉 Benefits of This Approach

1. **Scalability**: Deploy hundreds of applications with one command
2. **Consistency**: All applications follow the same standards
3. **Maintainability**: Update templates to affect all applications
4. **Flexibility**: Easy customization per application
5. **Automation**: Generate everything from Excel data
6. **Best Practices**: Built-in health checks, resource limits, autoscaling

## 🔄 Integration with CI/CD

This setup works great with CI/CD pipelines:

```yaml
# Example GitHub Actions workflow
- name: Deploy Applications
  run: |
    cd helm-charts
    python generate-values.py ../k8s_accelerator_input.xlsx
    ./deploy-all.sh
```

## 📚 Advanced Usage

### Custom Chart Templates

Modify templates in `app-template/templates/` to add:

- NetworkPolicies
- PodDisruptionBudgets
- ServiceMonitor (for Prometheus)
- Custom CRDs

### Multi-Environment Support

```bash
# Generate values for different environments
python generate-values.py prod-apps.xlsx --output-dir ./values/prod
python generate-values.py staging-apps.xlsx --output-dir ./values/staging
```

This Helm-based approach scales much better than manual YAML files and provides a professional, maintainable solution for your microservices deployment! 🚀

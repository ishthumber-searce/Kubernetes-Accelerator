# EKS Accelerator (Kubernetes Accelerator)

A comprehensive web-based platform for containerizing applications and deploying them to Kubernetes clusters using Helm. The platform supports the complete DevOps workflow from Excel-based configuration to Kubernetes deployment.

## 🚀 Key Features

### 📊 Excel-Driven Configuration

- Upload Excel files with application configurations
- Automatic parsing and validation of app definitions
- Support for multiple applications in a single Excel file
- Real-time configuration preview and validation

### 🐳 Docker Automation

- Automatic Dockerfile generation from Excel configurations
- Multi-architecture Docker image building
- AWS ECR integration with automatic repository creation
- Batch processing for multiple applications
- Real-time build status monitoring

### ☁️ AWS Integration

- Cross-account role assumption for secure deployments
- Automatic AWS ECR authentication and management
- Support for multiple AWS regions
- Credential management with session-based authentication
- Real-time AWS credential validation

### ⚓ Kubernetes & Helm Deployment

- **Helm Chart Generation**: Automatic creation of production-ready Helm charts
- **Kubernetes Context Awareness**: Real-time display of current cluster context
- **Interactive Deployment Configuration**: Web-based forms for deployment customization
- **Resource Management**: Configure CPU/Memory limits, replicas, and autoscaling
- **Service & Networking**: Support for ClusterIP, NodePort, LoadBalancer, and Ingress
- **Environment Variables**: Dynamic environment variable management
- **Health Monitoring**: Kubernetes connectivity and Helm release status tracking
- **Deployment Tracking**: Real-time deployment status with success/failure alerts

### 🎛️ Advanced Helm Features

- **Resource Selection**: Choose which Kubernetes resources to deploy (Deployment, Service, ConfigMap, Secret, Ingress, HPA)
- **Horizontal Pod Autoscaling**: Configure auto-scaling based on CPU/memory metrics
- **Ingress Configuration**: Set up external access with custom hostnames
- **Values Management**: Save, edit, and version Helm values files
- **Release Management**: View, upgrade, and manage existing Helm releases
- **Namespace Support**: Deploy to custom namespaces with automatic creation

### 🔍 Monitoring & Observability

- **Real-time Alerts**: Success/failure notifications for all operations
- **Health Checks**: Continuous monitoring of Helm and Kubernetes connectivity
- **Context Display**: Visual indication of current Kubernetes cluster and namespace
- **Deployment History**: Track all deployments and their status
- **Error Handling**: Comprehensive error reporting and troubleshooting

## 🏗️ Architecture

- **Frontend**: React 18 with TypeScript and Tailwind CSS
- **Backend**: FastAPI (Python 3.8+) with async/await support
- **Storage**: File-based configuration (no database required)
- **Container Registry**: AWS ECR with multi-region support
- **Orchestration**: Kubernetes with Helm 3.x
- **Authentication**: AWS STS role-based authentication

## 📁 Project Structure

```
EKS-Axl/
├── backend/                    # FastAPI backend
│   ├── app/
│   │   ├── main.py            # FastAPI application entry point
│   │   ├── routers/           # API endpoints
│   │   │   ├── upload.py      # File upload handling
│   │   │   ├── build.py       # Docker build/push operations
│   │   │   ├── helm.py        # Helm deployment operations
│   │   │   ├── helm_simple.py # Simplified Helm operations
│   │   │   ├── aws_auth.py    # AWS authentication
│   │   │   └── files.py       # File management
│   │   └── services/          # Core business logic
│   │       ├── dockerfile_creation.py  # Dockerfile generation
│   │       ├── build_and_push.py      # Docker operations
│   │       └── helm_service.py        # Helm operations
│   ├── helms/                 # Helm charts and values
│   │   ├── charts/            # Generated Helm charts
│   │   ├── values/            # Helm values files
│   │   ├── templates/         # Helm templates
│   │   └── helm_manager.py    # Helm management utilities
│   ├── uploads/               # Uploaded Excel files
│   ├── output/                # Generated Dockerfiles
│   ├── requirements.txt       # Python dependencies
│   └── .env                   # Environment configuration
├── frontend/                  # React frontend
│   ├── src/
│   │   ├── components/        # React components
│   │   │   ├── FileUpload.tsx      # Excel file upload
│   │   │   ├── ConfigPreview.tsx   # Configuration preview
│   │   │   ├── BuildDashboard.tsx  # Docker build interface
│   │   │   ├── AwsAuthComponent.tsx # AWS authentication
│   │   │   └── HelmCharts.tsx      # Helm deployment interface
│   │   ├── api/               # API client
│   │   │   └── client.ts      # Axios-based API client
│   │   └── App.tsx            # Main application component
│   ├── public/                # Static assets
│   ├── package.json           # Node.js dependencies
│   └── tailwind.config.js     # Tailwind CSS configuration
├── docker-compose.yml         # Docker Compose configuration
├── setup.sh                   # Automated setup script
└── README.md                  # This file
```

## 🚀 Quick Start

### Prerequisites

- **Python 3.8+** with pip
- **Node.js 16+** with npm
- **Docker** and Docker Compose
- **kubectl** configured with cluster access
- **Helm 3.x** installed
- **AWS CLI** configured with appropriate permissions

### Easy Setup (Recommended)

Run the automated setup script:

```bash
chmod +x setup.sh
./setup.sh
```

This will automatically:

- Set up Python virtual environment
- Install all backend dependencies
- Install all frontend dependencies
- Configure environment variables
- Provide startup instructions

### Manual Setup

#### Backend Setup

1. **Navigate to backend directory:**

   ```bash
   cd backend
   ```

2. **Create and activate virtual environment:**

   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**

   ```bash
   cp .env.example .env  # Edit with your configuration
   ```

5. **Start the FastAPI server:**

   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

   🌐 **API Available at:**

   - Main API: `http://localhost:8000`
   - Interactive docs: `http://localhost:8000/docs`
   - OpenAPI spec: `http://localhost:8000/redoc`

#### Frontend Setup

1. **Navigate to frontend directory:**

   ```bash
   cd frontend
   ```

2. **Install dependencies:**

   ```bash
   npm install
   ```

3. **Start React development server:**

   ```bash
   npm start
   ```

   🌐 **Frontend Available at:** `http://localhost:3000`

### Docker Setup (Alternative)

```bash
docker-compose up -d
```

This will start both frontend and backend services with proper networking.

## 📋 Usage Workflow

### 1. 📤 Upload Excel Configuration

- Navigate to the file upload section
- Select your Excel file with application configurations
- Review the parsed configuration data

### 2. 🔐 Configure AWS Authentication (if needed)

- Enter cross-account role ARN for ECR access
- Set session duration and external ID
- Verify credential assumption success

### 3. 🐳 Build & Push Docker Images

- Review generated Dockerfiles
- Build images individually or in batch
- Monitor build progress and push to ECR

### 4. ⚓ Deploy with Helm

- Configure Kubernetes deployment parameters
- Select resources to deploy (Deployment, Service, Ingress, etc.)
- Set resource limits, environment variables, and scaling policies
- Deploy to Kubernetes cluster
- Monitor deployment status and health

### 5. 📊 Monitor & Manage

- View current Kubernetes context and cluster info
- Track Helm releases and their status
- Update configurations and redeploy
- Scale applications and manage resources

## 📊 Excel Configuration Format

### Required Columns:

- **`name`**: Application name (used for Docker image and Helm chart)
- **`port`**: Application port number
- **`base_image`**: Docker base image (e.g., `python:3.9-slim`)

### Optional Columns:

- **`workdir`**: Working directory inside container
- **`copy_pairs`**: Source:destination pairs separated by `;`
- **`run_commands`**: Commands to run during build, separated by `;`
- **`env_vars`**: Environment variables as KEY=VALUE separated by `;`
- **`expose_ports`**: Ports to expose, separated by `;`
- **`entrypoint`**: Container entrypoint command
- **`cmd`**: Default container command

### Example Excel Row:

| name    | port | base_image     | workdir | copy_pairs                                  | run_commands              | env_vars                      |
| ------- | ---- | -------------- | ------- | ------------------------------------------- | ------------------------- | ----------------------------- |
| web-app | 3000 | node:16-alpine | /app    | package.json:/app/package.json;src:/app/src | npm install;npm run build | NODE_ENV=production;PORT=3000 |

## 🔌 API Endpoints

### File Management

- `POST /api/upload-excel` - Upload Excel configuration
- `GET /api/config-preview` - Get configuration preview
- `GET /api/files/{app_name}` - Get application files

### Docker Operations

- `POST /api/generate-dockerfiles` - Generate Dockerfiles
- `GET /api/apps` - List generated applications
- `POST /api/build/{app_name}` - Build specific app
- `POST /api/push/{app_name}` - Push specific app
- `POST /api/build-all` - Build all applications
- `GET /api/dockerfile/{app_name}` - View Dockerfile content

### AWS Authentication

- `POST /api/aws/assume-role` - Assume AWS role
- `GET /api/aws/current-credentials` - Get current credential status
- `POST /api/aws/clear-credentials` - Clear stored credentials

### Helm & Kubernetes

- `POST /api/helm/generate-values` - Generate Helm values from Excel
- `GET /api/helm/apps` - List available Helm applications
- `POST /api/helm/deploy/{app_name}` - Deploy specific application
- `POST /api/helm/deploy-all` - Deploy all applications
- `GET /api/helm/releases` - List Helm releases
- `GET /api/helm/status/{app_name}` - Get application status
- `POST /api/helm/save-config/{app_name}` - Save Helm configuration
- `POST /api/helm/save-and-deploy/{app_name}` - Save config and deploy
- `GET /api/helm/values/{app_name}` - Get Helm values
- `PUT /api/helm/values/{app_name}` - Update Helm values
- `GET /api/helm/health` - Check Helm and Kubernetes connectivity
- `GET /api/helm/kube-context` - Get current Kubernetes context
- `DELETE /api/helm/uninstall/{app_name}` - Uninstall application

## 🔧 Configuration

### Environment Variables (.env)

```bash
# AWS Configuration
AWS_ACCOUNT_ID=123456789012
AWS_DEFAULT_REGION=us-west-2
ECR_REGION=us-west-2

# Docker Configuration
DOCKER_BUILDKIT=1

# Helm Configuration
HELM_TIMEOUT=300s
KUBERNETES_NAMESPACE=default

# API Configuration
API_BASE_URL=http://localhost:8000/api
REACT_APP_API_URL=http://localhost:8000/api
```

### AWS IAM Permissions

Required permissions for ECR operations:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ecr:GetAuthorizationToken",
        "ecr:CreateRepository",
        "ecr:BatchCheckLayerAvailability",
        "ecr:GetDownloadUrlForLayer",
        "ecr:BatchGetImage",
        "ecr:PutImage",
        "ecr:InitiateLayerUpload",
        "ecr:UploadLayerPart",
        "ecr:CompleteLayerUpload"
      ],
      "Resource": "*"
    }
  ]
}
```

### Kubernetes Requirements

- **Kubectl**: Configured with cluster access
- **Helm 3.x**: Installed and configured
- **Cluster Access**: RBAC permissions for deployments, services, ingress
- **Storage Class**: Default storage class for persistent volumes (if needed)

## 🔍 Troubleshooting

### Common Issues

1. **Docker Build Failures**

   - Check Docker daemon is running
   - Verify base image availability
   - Review Dockerfile syntax in output directory

2. **AWS ECR Access Issues**

   - Verify AWS credentials are configured
   - Check IAM permissions for ECR operations
   - Ensure role assumption is working correctly

3. **Kubernetes Connection Issues**

   - Verify kubectl context: `kubectl config current-context`
   - Check cluster connectivity: `kubectl cluster-info`
   - Verify Helm installation: `helm version`

4. **Helm Deployment Failures**
   - Check resource quotas and limits
   - Verify namespace permissions
   - Review Helm values configuration

### Logs and Debugging

- **Backend logs**: Check FastAPI console output
- **Frontend logs**: Open browser developer tools
- **Docker logs**: `docker logs <container_id>`
- **Kubernetes logs**: `kubectl logs <pod_name>`
- **Helm status**: `helm status <release_name>`

## 🤝 Development

### Running in Development Mode

1. **Backend (Terminal 1):**

   ```bash
   cd backend
   source venv/bin/activate
   uvicorn app.main:app --reload --port 8000
   ```

2. **Frontend (Terminal 2):**
   ```bash
   cd frontend
   npm start
   ```

### Code Structure

- **Backend**: Follow FastAPI conventions with routers, services, and models
- **Frontend**: React functional components with TypeScript
- **Styling**: Tailwind CSS utility classes
- **State Management**: React hooks (useState, useEffect)
- **API Client**: Axios with typed interfaces

### Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Commit changes: `git commit -am 'Add feature'`
4. Push to branch: `git push origin feature-name`
5. Create Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For issues, questions, or contributions:

- 📧 Create an issue in the repository
- 💬 Check existing issues and discussions
- 📖 Review API documentation at `/docs` endpoint

---

**EKS Accelerator** - Streamlining the journey from code to Kubernetes deployment 🚀

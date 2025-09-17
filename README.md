# Kubernetes Accelerator

A web-based platform for generating Dockerfiles and building/pushing Docker images to AWS ECR from Excel configurations.

## Architecture

- **Frontend**: React with TypeScript and Tailwind CSS
- **Backend**: FastAPI (Python)
- **Storage**: File-based (no database required)
- **Container Registry**: AWS ECR

## Project Structure

```
Kubernetes_Accelerator/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── main.py         # FastAPI app
│   │   ├── routers/        # API endpoints
│   │   └── services/       # Core business logic
│   ├── uploads/            # Uploaded Excel files
│   ├── output/             # Generated Dockerfiles
│   └── requirements.txt
├── frontend/               # React frontend
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── api/           # API client
│   │   └── ...
│   └── package.json
└── scripts/               # Original Python scripts
```

## Quick Start

### Prerequisites

- Python 3.8+
- Node.js 16+
- Docker
- AWS CLI configured with ECR permissions

### Easy Setup (Recommended)

Run the automated setup script:

```bash
./setup.sh
```

This will automatically:

- Set up the backend virtual environment
- Install all Python dependencies
- Install all Node.js dependencies
- Provide instructions to start both services

### Manual Setup

#### Backend Setup

1. Navigate to backend directory:

   ```bash
   cd backend
   ```

2. Create and activate virtual environment:

   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Start the FastAPI server:

   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

   The API will be available at `http://localhost:8000`
   API docs at `http://localhost:8000/docs`

#### Frontend Setup

1. Navigate to frontend directory:

   ```bash
   cd frontend
   ```

2. Install dependencies:

   ```bash
   npm install
   ```

3. Start the React development server:

   ```bash
   npm start
   ```

   The frontend will be available at `http://localhost:3000`

## Usage

1. **Upload Excel File**: Upload your Excel configuration file with app definitions
2. **Preview Configuration**: Review the parsed configuration data
3. **Generate Dockerfiles**: Create Dockerfiles for all applications
4. **Build Images**: Build Docker images (individual or all at once)
5. **Push to ECR**: Push images to AWS ECR registry

## Excel Configuration Format

Your Excel file should contain columns like:

- `base_image`: Docker base image (required)
- `workdir`: Working directory (optional)
- `copy_pairs`: Source:destination pairs separated by `;`
- `run_commands`: Commands to run, separated by `;`
- `env_vars`: Environment variables as KEY=VALUE separated by `;`
- `expose_ports`: Ports to expose, separated by `;`
- `entrypoint`: Entry point command
- `cmd`: Default command

## API Endpoints

- `POST /api/upload-excel` - Upload Excel configuration
- `GET /api/config-preview` - Get configuration preview
- `POST /api/generate-dockerfiles` - Generate Dockerfiles
- `GET /api/apps` - List generated applications
- `POST /api/build/{app_name}` - Build specific app
- `POST /api/push/{app_name}` - Push specific app
- `POST /api/build-all` - Build all apps
- `GET /api/dockerfile/{app_name}` - View Dockerfile content

## Development

To run both frontend and backend in development mode:

1. Start backend (Terminal 1):

   ```bash
   cd backend
   source venv/bin/activate
   uvicorn app.main:app --reload --port 8000
   ```

2. Start frontend (Terminal 2):
   ```bash
   cd frontend
   npm start
   ```

## AWS Configuration

Make sure your AWS credentials are configured with ECR permissions:

```bash
aws configure
```

Required IAM permissions:

- `ecr:GetAuthorizationToken`
- `ecr:CreateRepository`
- `ecr:BatchCheckLayerAvailability`
- `ecr:GetDownloadUrlForLayer`
- `ecr:BatchGetImage`
- `ecr:PutImage`
- `ecr:InitiateLayerUpload`
- `ecr:UploadLayerPart`
- `ecr:CompleteLayerUpload`

"""
Helm Service for Kubernetes deployment automation
"""
import os
import subprocess
import yaml
import pandas as pd
import asyncio
import json
from typing import List, Dict, Any, Optional
from pathlib import Path
import tempfile
import shutil

class HelmError(Exception):
    """Custom exception for Helm-related errors"""
    pass

class HelmService:
    """Service class for Helm operations"""
    
    def __init__(self):
        # Use the helms directory we created for the new implementation
        self.base_dir = Path(__file__).parent.parent.parent / "helms"
        self.helm_dir = Path("../helm-charts")
        self.template_dir = self.helm_dir / "app-template"
        self.values_dir = self.base_dir / "values"  # Use our new helms/values directory
        self.charts_dir = self.base_dir / "charts"  # Use our new helms/charts directory
        self.ecr_account_id = os.getenv('AWS_ACCOUNT_ID', '088585194665')
        self.ecr_region = os.getenv('ECR_REGION', os.getenv('AWS_DEFAULT_REGION', 'ap-south-1'))
        
        # Ensure directories exist
        self.values_dir.mkdir(parents=True, exist_ok=True)
        self.charts_dir.mkdir(parents=True, exist_ok=True)
    
    async def create_helm_chart(self, app_name: str) -> bool:
        """Create a Helm chart for the application"""
        try:
            chart_dir = self.charts_dir / app_name
            
            if chart_dir.exists():
                print(f"Chart {app_name} already exists")
                return True
            
            # Create the chart using helm create
            await self._run_command(["helm", "create", str(chart_dir)])
            print(f"Created Helm chart: {chart_dir}")
            return True
            
        except Exception as e:
            print(f"Error creating chart for {app_name}: {e}")
            return False
    
    async def check_helm_availability(self) -> bool:
        """Check if Helm is available"""
        try:
            result = await self._run_command(["helm", "version", "--short"], ignore_errors=True)
            return result.returncode == 0
        except Exception:
            return False
    
    async def check_kubernetes_connectivity(self) -> bool:
        """Check if kubectl can connect to cluster"""
        try:
            result = await self._run_command(["kubectl", "cluster-info"], ignore_errors=True)
            return result.returncode == 0
        except Exception:
            return False
    
    async def _run_command(self, command: List[str], cwd: Optional[str] = None, ignore_errors: bool = False) -> subprocess.CompletedProcess:
        """Run shell command asynchronously"""
        try:
            print(f"🔧 Executing: {' '.join(command)}")
            process = await asyncio.create_subprocess_exec(
                *command,
                cwd=cwd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await process.communicate()
            
            result = subprocess.CompletedProcess(
                args=command,
                returncode=process.returncode,
                stdout=stdout.decode(),
                stderr=stderr.decode()
            )
            
            if result.returncode != 0:
                error_msg = f"Command failed: {' '.join(command)}\nReturn code: {result.returncode}\nSTDOUT: {result.stdout}\nSTDERR: {result.stderr}"
                print(f"❌ {error_msg}")
                
                if not ignore_errors:
                    raise HelmError(error_msg)
            else:
                print(f"✅ Command succeeded: {' '.join(command)}")
            
            return result
            
        except FileNotFoundError as fnf:
            error_msg = f"Command not found: {command[0]}. Please ensure it is installed and in PATH."
            print(f"❌ {error_msg}")
            if not ignore_errors:
                raise HelmError(error_msg)
            return subprocess.CompletedProcess(args=command, returncode=127, stdout="", stderr=error_msg)
            
        except Exception as e:
            error_msg = f"Failed to execute command: {' '.join(command)}\nError: {str(e)}"
            print(f"❌ {error_msg}")
            if not ignore_errors:
                raise HelmError(error_msg)
            return subprocess.CompletedProcess(args=command, returncode=1, stdout="", stderr=str(e))
    
    def _generate_app_values(self, app_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate Helm values for a specific application"""
        
        # Extract application details (adjust column names as per your Excel)
        app_name = str(app_data.get('name', app_data.get('app_name', 'unknown-app'))).lower().replace(' ', '-').replace('_', '-')
        app_port = int(app_data.get('port', app_data.get('app_port', 8080)))
        
        # Generate ECR repository URL
        ecr_repository = f"{self.ecr_account_id}.dkr.ecr.{self.ecr_region}.amazonaws.com/{app_name}"
        
        values = {
            'app': {
                'name': app_name,
                'version': 'latest',
                'port': app_port
            },
            'image': {
                'repository': ecr_repository,
                'tag': 'latest',
                'pullPolicy': 'Always'
            },
            'ecr': {
                'enabled': True,
                'accountId': self.ecr_account_id,
                'region': self.ecr_region,
                'secretName': 'ecr-registry-secret'
            },
            'service': {
                'enabled': True,
                'type': 'ClusterIP',
                'port': 80,
                'targetPort': app_port
            },
            'resources': {
                'requests': {
                    'cpu': '100m',
                    'memory': '128Mi'
                },
                'limits': {
                    'cpu': '500m',
                    'memory': '512Mi'
                }
            },
            'autoscaling': {
                'enabled': True,
                'minReplicas': 2,
                'maxReplicas': 10,
                'targetCPUUtilizationPercentage': 70,
                'targetMemoryUtilizationPercentage': 80
            },
            'healthCheck': {
                'enabled': True,
                'livenessProbe': {
                    'httpGet': {
                        'path': '/health',
                        'port': 'http'
                    },
                    'initialDelaySeconds': 30,
                    'periodSeconds': 10
                },
                'readinessProbe': {
                    'httpGet': {
                        'path': '/health',
                        'port': 'http'
                    },
                    'initialDelaySeconds': 5,
                    'periodSeconds': 5
                }
            }
        }
        
        # Add environment variables if present in Excel
        env_vars = []
        for key, value in app_data.items():
            if key.startswith('env_') and pd.notna(value):
                env_name = key.replace('env_', '').upper()
                env_vars.append({'name': env_name, 'value': str(value)})
        
        if env_vars:
            values['env'] = env_vars
        
        return values
    
    async def generate_values_from_excel(self, excel_path: str, force_regenerate: bool = False) -> List[Dict[str, str]]:
        """Generate Helm values files from Excel data"""
        try:
            # Load Excel data
            df = pd.read_excel(excel_path)
            print(f"✅ Loaded Excel file: {excel_path}")
            print(f"📊 Found {len(df)} applications")
            
            generated_files = []
            
            for index, row in df.iterrows():
                try:
                    # Generate values for this app
                    values = self._generate_app_values(row)
                    app_name = values['app']['name']
                    
                    # Create values file
                    values_file = self.values_dir / f"{app_name}-values.yaml"
                    
                    # Skip if file exists and force_regenerate is False
                    if values_file.exists() and not force_regenerate:
                        print(f"⏭️  Skipping {app_name} - values file already exists")
                        continue
                    
                    with open(values_file, 'w') as f:
                        yaml.dump(values, f, default_flow_style=False, indent=2)
                    
                    generated_files.append({
                        'app_name': app_name,
                        'values_file': str(values_file),
                        'ecr_repository': values['image']['repository']
                    })
                    
                    print(f"✅ Created values file for {app_name}: {values_file}")
                    
                except Exception as e:
                    print(f"❌ Error creating values file for row {index}: {e}")
            
            return generated_files
        
        except Exception as e:
            raise HelmError(f"Failed to generate values from Excel: {str(e)}")
    
    async def list_available_apps(self) -> List[Dict[str, Any]]:
        """List all applications with generated Helm values"""
        try:
            apps = []
            
            if not self.values_dir.exists():
                return apps
            
            for values_file in self.values_dir.glob("*-values.yaml"):
                print(f"🔍 Found values file: {values_file}")
                try:
                    with open(values_file, 'r') as f:
                        values = yaml.safe_load(f)
                    print("values", values)
                    app_name = values.get('app', {}).get('name', values_file.stem.replace('-values', ''))
                    
                    apps.append({
                        'name': app_name,
                        'values_file': str(values_file),
                        'image_repository': values.get('image', {}).get('repository', ''),
                        'port': values.get('app', {}).get('port', 8080),
                        'autoscaling_enabled': values.get('autoscaling', {}).get('enabled', False)
                    })
                
                except Exception as e:
                    print(f"❌ Error reading values file {values_file}: {e}")
            print(f"✅ Listed {len(apps)} available apps with generated values")
            print(f"Apps: {apps}")
            return apps
        
        except Exception as e:
            raise HelmError(f"Failed to list available apps: {str(e)}")
    
    async def deploy_application(self, app_name: str, namespace: str = "default", 
                               wait: bool = True, timeout: str = "300s") -> Dict[str, Any]:
        """Deploy a specific application using Helm"""
        try:
            values_file = self.values_dir / f"{app_name}-values.yaml"
            chart_dir = self.charts_dir / app_name
            
            if not values_file.exists():
                raise HelmError(f"Values file not found for {app_name}. Generate values first.")
            
            # Create Helm chart if it doesn't exist
            if not chart_dir.exists():
                print(f"Creating Helm chart for {app_name}")
                await self._run_command(["helm", "create", str(chart_dir)])
            
            # Check if release exists
            try:
                await self._run_command(["helm", "status", app_name, "-n", namespace])
                # Release exists, use upgrade
                command = [
                    "helm", "upgrade", app_name, str(chart_dir),
                    "--values", str(values_file),
                    "--namespace", namespace
                ]
                action = "upgrade"
            except:
                # Release doesn't exist, use install
                
                if namespace != "default":
                    # Ensure namespace exists
                    await self._run_command(["kubectl", "create", "namespace", namespace], cwd=None)
                    command = [
                        "helm", "install", app_name, str(chart_dir),
                        "--values", str(values_file),
                        "--namespace", namespace,
                        "--create-namespace"
                    ]
                else:
                    command = [
                        "helm", "install", app_name, str(chart_dir),
                        "--values", str(values_file),
                        "--namespace", namespace
                    ]
                action = "install"
            
            # if wait:
            #     command.extend(["--wait", "--timeout", timeout])
            
            print(f"Executing: {' '.join(command)}")
            # Execute helm command
            result = await self._run_command(command)
            
            # Get release info
            status_result = await self._run_command(["helm", "status", app_name, "-n", namespace, "-o", "json"])
            status_data = json.loads(status_result.stdout) if status_result.stdout else {}
            
            return {
                "release_name": app_name,
                "namespace": namespace,
                "action": action,
                "status": status_data.get("info", {}).get("status", "deployed"),
                "chart_version": "0.1.0",
                "app_version": "1.0.0"
            }
        
        except Exception as e:
            raise HelmError(f"Failed to deploy {app_name}: {str(e)}")
        
        except Exception as e:
            raise HelmError(f"Failed to deploy {app_name}: {str(e)}")
    
    async def deploy_all_applications(self, namespace: str = "default") -> List[Dict[str, Any]]:
        """Deploy all applications with generated values"""
        try:
            apps = await self.list_available_apps()
            results = []
            
            for app in apps:
                try:
                    app_name = app['name']
                    print(f"🚀 Deploying {app_name}...")
                    
                    deploy_result = await self.deploy_application(
                        app_name=app_name,
                        namespace=namespace,
                        wait=True,
                        timeout="300s"
                    )
                    
                    results.append({
                        "app_name": app_name,
                        "status": "success",
                        "release_info": deploy_result
                    })
                    
                    print(f"✅ {app_name} deployed successfully")
                
                except Exception as e:
                    results.append({
                        "app_name": app.get('name', 'unknown'),
                        "status": "failed",
                        "error": str(e)
                    })
                    print(f"❌ Failed to deploy {app.get('name', 'unknown')}: {e}")
            
            return results
        
        except Exception as e:
            raise HelmError(f"Failed to deploy all applications: {str(e)}")
    
    async def list_releases(self, namespace: str = None) -> List[Dict[str, Any]]:
        """List all Helm releases"""
        try:
            # First check if helm is available in current environment
            helm_check = await self._run_command(["which", "helm"], ignore_errors=True)
            if helm_check.returncode != 0:
                print("❌ Helm is not installed or not in PATH")
                print(f"   Current PATH: {os.environ.get('PATH', 'Not set')[:200]}...")
                print(f"   Virtual env: {os.environ.get('VIRTUAL_ENV', 'None')}")
                print("💡 Install Helm: curl https://get.helm.sh/helm-v3.13.0-linux-amd64.tar.gz | tar -xz")
                return []
            else:
                print(f"✅ Helm found at: {helm_check.stdout.strip()}")
            
            # Check helm version
            version_result = await self._run_command(["helm", "version", "--short"], ignore_errors=True)
            if version_result.returncode != 0:
                print(f"❌ Helm version check failed: {version_result.stderr}")
                return []
            else:
                print(f"✅ Helm version: {version_result.stdout.strip()}")
            
            command = ["helm", "list", "-o", "json"]
            if namespace:
                command.extend(["-n", namespace])
            else:
                command.append("--all-namespaces")
            
            print(f"🔍 Running command: {' '.join(command)}")
            result = await self._run_command(command, ignore_errors=True)
            
            if result.returncode != 0:
                print(f"❌ Helm list command failed with return code {result.returncode}")
                print(f"   STDERR: {result.stderr}")
                
                if "cluster unreachable" in result.stderr.lower() or "connection refused" in result.stderr.lower():
                    print("💡 Kubernetes cluster connectivity issue detected:")
                    print("   - No cluster is running or accessible")
                    print("   - Try: kubectl cluster-info")
                    print("   - Check: kubectl config current-context")
                    if "localhost:8080" in result.stderr:
                        print("   - This suggests no cluster is configured or cluster is down")
                        print("   - For local development, start: Docker Desktop, minikube, or kind")
                elif "forbidden" in result.stderr.lower() or "unauthorized" in result.stderr.lower():
                    print("💡 This looks like a Kubernetes authentication issue")
                    print("   - Check: kubectl auth can-i list pods")
                    print("   - Verify: kubectl config view --minify")
                else:
                    print("💡 Unknown Helm/Kubernetes connectivity issue")
                    print("   - Try: helm version")
                    print("   - Check: kubectl version")
                    
                return []
            
            if not result.stdout.strip():
                print("ℹ️ No Helm releases found (empty output)")
                return []
            
            releases = json.loads(result.stdout)
            print(f"✅ Found {len(releases)} Helm releases")
            return releases
        
        except json.JSONDecodeError as je:
            print(f"❌ Failed to parse Helm output as JSON: {str(je)}")
            print(f"Raw output: {result.stdout if 'result' in locals() else 'No output'}")
            return []
        except Exception as e:
            print(f"❌ Unexpected error listing releases: {str(e)}")
            print(f"   Exception type: {type(e).__name__}")
            return []
    
    async def get_application_status(self, app_name: str, namespace: str = "default") -> Dict[str, Any]:
        """Get status of a specific application"""
        try:
            command = ["helm", "status", app_name, "-n", namespace, "-o", "json"]
            result = await self._run_command(command)
            status_data = json.loads(result.stdout)
            
            return status_data
        
        except Exception as e:
            raise HelmError(f"Failed to get status for {app_name}: {str(e)}")
    
    async def uninstall_application(self, app_name: str, namespace: str = "default") -> Dict[str, Any]:
        """Uninstall a specific application"""
        try:
            command = ["helm", "uninstall", app_name, "-n", namespace]
            result = await self._run_command(command)
            
            return {
                "app_name": app_name,
                "namespace": namespace,
                "status": "uninstalled",
                "output": result.stdout
            }
        
        except Exception as e:
            raise HelmError(f"Failed to uninstall {app_name}: {str(e)}")
    
    async def upgrade_application(self, app_name: str, namespace: str = "default") -> Dict[str, Any]:
        """Upgrade a specific application"""
        try:
            values_file = self.values_dir / f"{app_name}-values.yaml"
            
            if not values_file.exists():
                raise HelmError(f"Values file not found for {app_name}")
            
            command = [
                "helm", "upgrade", app_name,
                str(self.template_dir),
                "--values", str(values_file),
                "--namespace", namespace
            ]
            
            result = await self._run_command(command)
            
            return {
                "app_name": app_name,
                "namespace": namespace,
                "status": "upgraded",
                "output": result.stdout
            }
        
        except Exception as e:
            raise HelmError(f"Failed to upgrade {app_name}: {str(e)}")
    
    async def get_application_values(self, app_name: str) -> Dict[str, Any]:
        """Get Helm values for a specific application"""
        try:
            values_file = self.values_dir / f"{app_name}-values.yaml"
            
            if not values_file.exists():
                raise HelmError(f"Values file not found for {app_name}")
            
            with open(values_file, 'r') as f:
                values = yaml.safe_load(f)
            
            return values
        
        except Exception as e:
            raise HelmError(f"Failed to get values for {app_name}: {str(e)}")
    
    async def update_application_values(self, app_name: str, new_values: Dict[str, Any]) -> Dict[str, Any]:
        """Update Helm values for a specific application"""
        try:
            values_file = self.values_dir / f"{app_name}-values.yaml"
            
            # Convert the new values to proper Helm format
            helm_values = self._convert_to_helm_values(app_name=app_name, config=new_values)
            
            # Save updated values
            with open(values_file, 'w') as f:
                yaml.dump(helm_values, f, default_flow_style=False, indent=2)
            
            print(f"✅ Updated values file: {values_file}")
            
            return {
                "app_name": app_name,
                "status": "updated",
                "values_file": str(values_file)
            }
        
        except Exception as e:
            raise HelmError(f"Failed to update values for {app_name}: {str(e)}")
    
    def _convert_to_helm_values(self, app_name:str ,config: Dict[str, Any]) -> Dict[str, Any]:
        """Convert configuration to proper Helm values format"""
        print("Config:", config)
        
        image_uri = f"{self.ecr_account_id}.dkr.ecr.{self.ecr_region}.amazonaws.com/{app_name}"
        # Extract values from config (handle both camelCase and snake_case)
        replicas = config.get('replicaCount', config.get('replicas', 1))
        image_tag = config.get('image', {}).get('tag') if 'image' in config else config.get('image_tag', 'latest')
        
        # Handle resources
        resources = config.get('resources', {})
        if not resources and any(key.startswith('resources_') for key in config.keys()):
            resources = {
                'requests': {
                    'cpu': config.get('resources_cpu_request', '100m'),
                    'memory': config.get('resources_memory_request', '128Mi')
                },
                'limits': {
                    'cpu': config.get('resources_cpu_limit', '500m'),
                    'memory': config.get('resources_memory_limit', '512Mi')
                }
            }
        
        # Handle autoscaling
        autoscaling = config.get('autoscaling', {})
        if not autoscaling:
            autoscaling = {
                'enabled': config.get('hpa_enabled', False),
                'minReplicas': config.get('hpa_min_replicas', 1),
                'maxReplicas': config.get('hpa_max_replicas', 10),
                'targetCPUUtilizationPercentage': config.get('hpa_target_cpu', 80)
            }
        
        # Handle service
        service = config.get('service', {})
        if not service:
            service = {
                'enabled': True,
                'type': config.get('service_type', 'ClusterIP'),
                'port': 80,
                'targetPort': 8080
            }
        
        # Handle ingress
        ingress = config.get('ingress', {})
        if not ingress:
            ingress_enabled = config.get('ingress_enabled', False)
            ingress_host = config.get('ingress_host', 'example.com')
            ingress = {
                'enabled': ingress_enabled,
                'className': '',
                'annotations': {},
                'hosts': [{
                    'host': ingress_host,
                    'paths': [{'path': '/', 'pathType': 'Prefix'}]
                }] if ingress_enabled else [],
                'tls': []
            }
        
        # Handle environment variables
        env_vars = config.get('env_vars', config.get('env', {}))
        env = []
        if isinstance(env_vars, dict):
            env = [{'name': key, 'value': str(value)} for key, value in env_vars.items()]
        elif isinstance(env_vars, list):
            env = env_vars
        
        return {
            'replicaCount': replicas,
            'image': {
                'repository': image_uri,
                'pullPolicy': 'Always',
                'tag': image_tag
            },
            'imagePullSecrets': [{'name': 'ecr-registry-secret'}],
            'service': service,
            'resources': resources,
            'autoscaling': autoscaling,
            'ingress': ingress,
            'env': env if env else None
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Check Helm and Kubernetes health in the current environment"""
        try:
            # Check Helm availability
            helm_result = await self._run_command(["helm", "version", "--short"], ignore_errors=True)
            helm_available = helm_result.returncode == 0
            helm_error = helm_result.stderr if helm_result.returncode != 0 else None
            
            # Check kubectl availability  
            kubectl_result = await self._run_command(["kubectl", "version", "--client"], ignore_errors=True)
            k8s_connected = kubectl_result.returncode == 0
            kubectl_error = kubectl_result.stderr if kubectl_result.returncode != 0 else None
            
            # Check current kubectl context
            context_result = await self._run_command(["kubectl", "config", "current-context"], ignore_errors=True)
            current_context = context_result.stdout.strip() if context_result.returncode == 0 else "No context set"
            
            # Check if we can actually connect to a cluster (separate from kubectl being installed)
            cluster_result = await self._run_command(["kubectl", "cluster-info", "--request-timeout=3s"], ignore_errors=True)
            cluster_connected = cluster_result.returncode == 0
            cluster_error = cluster_result.stderr if cluster_result.returncode != 0 else None
            
            # Check if template directory exists
            template_exists = self.template_dir.exists()
            
            # Check values directory
            values_dir_exists = self.values_dir.exists()
            values_count = len(list(self.values_dir.glob("*-values.yaml"))) if values_dir_exists else 0
            
            # Provide installation guidance
            install_guidance = {}
            if not helm_available:
                install_guidance["helm"] = {
                    "issue": "Helm not found in current environment",
                    "solutions": [
                        "Install Helm: curl https://get.helm.sh/helm-v3.13.0-linux-amd64.tar.gz | tar -xz && sudo mv linux-amd64/helm /usr/local/bin/",
                        "Or use package manager: brew install helm (macOS) or apt install helm (Ubuntu)",
                        "Verify installation: helm version"
                    ]
                }
            
            if not k8s_connected:
                install_guidance["kubectl"] = {
                    "issue": "kubectl not found in current environment", 
                    "solutions": [
                        "Install kubectl: curl -LO https://storage.googleapis.com/kubernetes-release/release/$(curl -s https://storage.googleapis.com/kubernetes-release/release/stable.txt)/bin/linux/amd64/kubectl",
                        "Or use package manager: brew install kubectl (macOS) or apt install kubectl (Ubuntu)",
                        "Make executable: chmod +x kubectl && sudo mv kubectl /usr/local/bin/",
                        "Configure cluster access: kubectl config set-context"
                    ]
                }
            
            if k8s_connected and not cluster_connected:
                install_guidance["cluster"] = {
                    "issue": f"kubectl found but cannot connect to cluster (current context: {current_context})",
                    "cluster_endpoint": "localhost:8080" if "localhost:8080" in str(cluster_error) else "unknown",
                    "solutions": [
                        "# Check available contexts:",
                        "kubectl config get-contexts",
                        "# Check current context details:",
                        "kubectl config view --minify",
                        "# Set correct context if needed:",
                        "kubectl config use-context <context-name>",
                        "# For local development, you might need to start a cluster:",
                        "# - Docker Desktop with Kubernetes enabled",
                        "# - minikube start",
                        "# - kind create cluster", 
                        "# Test connection:",
                        "kubectl cluster-info"
                    ],
                    "common_issues": [
                        "No Kubernetes cluster running locally",
                        "Wrong kubectl context selected", 
                        "Cluster endpoint unreachable",
                        "Authentication/authorization issues"
                    ]
                }
            
            return {
                "helm_available": helm_available,
                "helm_error": helm_error,
                "kubectl_available": k8s_connected,
                "kubectl_error": kubectl_error,
                "cluster_connected": cluster_connected,
                "cluster_error": cluster_error,
                "current_context": current_context,
                "kubernetes_connected": k8s_connected and cluster_connected,  # Both kubectl and cluster connection
                "template_directory_exists": template_exists,
                "template_directory_path": str(self.template_dir),
                "values_directory_exists": values_dir_exists,
                "values_directory_path": str(self.values_dir),
                "values_files_count": values_count,
                "ecr_account_id": self.ecr_account_id,
                "ecr_region": self.ecr_region,
                "install_guidance": install_guidance,
                "environment_check": {
                    "python_path": os.environ.get("PATH", ""),
                    "virtual_env": os.environ.get("VIRTUAL_ENV", "Not in virtual environment"),
                    "working_directory": os.getcwd()
                }
            }
        
        except Exception as e:
            return {
                "helm_available": False,
                "kubernetes_connected": False,
                "error": str(e)
            }

    async def generate_charts_from_excel(self, excel_path: str, force_regenerate: bool = False) -> List[Dict[str, str]]:
        """Generate complete Helm charts for all applications from Excel data"""
        try:
            # Load Excel data
            df = pd.read_excel(excel_path)
            print(f"✅ Loaded Excel file: {excel_path}")
            print(f"📊 Found {len(df)} applications")
            
            generated_charts = []
            
            for index, row in df.iterrows():
                try:
                    # Generate values for this app
                    values = self._generate_app_values(row)
                    app_name = values['app']['name']
                    
                    chart_dir = self.charts_dir / app_name
                    
                    # Skip if chart exists and not forcing regeneration
                    if chart_dir.exists() and not force_regenerate:
                        print(f"⏭️  Skipping {app_name} - chart already exists")
                        generated_charts.append({
                            'app_name': app_name,
                            'chart_directory': str(chart_dir),
                            'status': 'skipped'
                        })
                        continue
                    
                    # Create complete Helm chart structure
                    chart_created = await self._create_complete_helm_chart(app_name, values)
                    if chart_created:
                        generated_charts.append({
                            'app_name': app_name,
                            'chart_directory': str(chart_dir),
                            'status': 'created'
                        })
                        print(f"✅ Created complete Helm chart for {app_name}")
                    else:
                        generated_charts.append({
                            'app_name': app_name,
                            'chart_directory': str(chart_dir),
                            'status': 'failed'
                        })
                        print(f"❌ Failed to create chart for {app_name}")
                    
                except Exception as e:
                    print(f"❌ Error creating chart for row {index}: {e}")
                    generated_charts.append({
                        'app_name': f'app-{index}',
                        'chart_directory': 'unknown',
                        'status': 'error',
                        'error': str(e)
                    })
            
            return generated_charts
        
        except Exception as e:
            raise HelmError(f"Failed to generate charts from Excel: {str(e)}")
    
    async def _create_complete_helm_chart(self, app_name: str, values: Dict[str, Any]) -> bool:
        """Create a complete Helm chart with all necessary files and templates"""
        try:
            chart_dir = self.charts_dir / app_name
            templates_dir = chart_dir / "templates"
            tests_dir = templates_dir / "tests"
            
            # Create directory structure
            chart_dir.mkdir(parents=True, exist_ok=True)
            templates_dir.mkdir(parents=True, exist_ok=True)
            tests_dir.mkdir(parents=True, exist_ok=True)
            
            # 1. Create Chart.yaml
            chart_yaml = {
                "apiVersion": "v2",
                "name": app_name,
                "description": f"A Helm chart for {app_name} application",
                "type": "application",
                "version": "0.1.0",
                "appVersion": values.get('image', {}).get('tag', '1.0.0')
            }
            
            with open(chart_dir / "Chart.yaml", 'w') as f:
                yaml.dump(chart_yaml, f, default_flow_style=False, indent=2)
            
            # 2. Create values.yaml based on app configuration
            helm_values = self._generate_helm_values_for_chart(app_name, values)
            with open(chart_dir / "values.yaml", 'w') as f:
                yaml.dump(helm_values, f, default_flow_style=False, indent=2)
            
            # 3. Create .helmignore
            helmignore_content = """# Patterns to ignore when building packages.
# This supports shell glob matching, relative path matching, and
# negation (prefixed with !). Only one pattern per line.
.DS_Store
# Common VCS dirs
.git/
.gitignore
.bzr/
.bzrignore
.hg/
.hgignore
.svn/
# Common backup files
*.swp
*.bak
*.tmp
*.orig
*~
# Various IDEs
.project
.idea/
*.tmproj
.vscode/
"""
            with open(chart_dir / ".helmignore", 'w') as f:
                f.write(helmignore_content)
            
            # 4. Create templates
            await self._create_helm_templates(app_name, templates_dir, tests_dir)
            
            print(f"📁 Created complete Helm chart structure for {app_name}")
            return True
            
        except Exception as e:
            print(f"❌ Error creating complete chart for {app_name}: {e}")
            return False
    
    def _generate_helm_values_for_chart(self, app_name: str, app_values: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive Helm values for chart creation"""
        app_port = app_values.get('app', {}).get('port', 8080)
        ecr_repository = app_values.get('image', {}).get('repository', f"{self.ecr_account_id}.dkr.ecr.{self.ecr_region}.amazonaws.com/{app_name}")
        
        return {
            "replicaCount": 1,
            "image": {
                "repository": ecr_repository,
                "pullPolicy": "Always",
                "tag": "latest"
            },
            "imagePullSecrets": [{"name": "ecr-registry-secret"}],
            "nameOverride": "",
            "fullnameOverride": "",
            "serviceAccount": {
                "create": True,
                "automount": True,
                "annotations": {},
                "name": ""
            },
            "podAnnotations": {},
            "podLabels": {},
            "podSecurityContext": {},
            "securityContext": {},
            "service": {
                "type": "ClusterIP",
                "port": 80,
                "targetPort": app_port
            },
            "ingress": {
                "enabled": False,
                "className": "",
                "annotations": {},
                "hosts": [{
                    "host": f"{app_name}.example.local",
                    "paths": [{
                        "path": "/",
                        "pathType": "ImplementationSpecific"
                    }]
                }],
                "tls": []
            },
            "resources": {
                "limits": {
                    "cpu": "500m",
                    "memory": "512Mi"
                },
                "requests": {
                    "cpu": "200m",
                    "memory": "256Mi"
                }
            },
            "livenessProbe": {
                "httpGet": {
                    "path": "/health",
                    "port": "http"
                },
                "initialDelaySeconds": 30,
                "periodSeconds": 10
            },
            "readinessProbe": {
                "httpGet": {
                    "path": "/health", 
                    "port": "http"
                },
                "initialDelaySeconds": 5,
                "periodSeconds": 5
            },
            "autoscaling": {
                "enabled": False,
                "minReplicas": 1,
                "maxReplicas": 10,
                "targetCPUUtilizationPercentage": 80
            },
            "volumes": [],
            "volumeMounts": [],
            "nodeSelector": {},
            "tolerations": [],
            "affinity": {},
            "env": app_values.get('env', []) if app_values.get('env') else []
        }
    
    async def _create_helm_templates(self, app_name: str, templates_dir: Path, tests_dir: Path):
        """Create all Helm template files"""
        
        # 1. Create _helpers.tpl
        helpers_content = f"""{{{{/*
Expand the name of the chart.
*/}}}}
{{{{- define "{app_name}.name" -}}}}
{{{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}}}
{{{{- end }}}}

{{{{/*
Create a default fully qualified app name.
We truncate at 63 chars because some Kubernetes name fields are limited to this (by the DNS naming spec).
If release name contains chart name it will be used as a full name.
*/}}}}
{{{{- define "{app_name}.fullname" -}}}}
{{{{- if .Values.fullnameOverride }}}}
{{{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}}}
{{{{- else }}}}
{{{{- $name := default .Chart.Name .Values.nameOverride }}}}
{{{{- if contains $name .Release.Name }}}}
{{{{- .Release.Name | trunc 63 | trimSuffix "-" }}}}
{{{{- else }}}}
{{{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" }}}}
{{{{- end }}}}
{{{{- end }}}}
{{{{- end }}}}

{{{{/*
Create chart name and version as used by the chart label.
*/}}}}
{{{{- define "{app_name}.chart" -}}}}
{{{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}}}
{{{{- end }}}}

{{{{/*
Common labels
*/}}}}
{{{{- define "{app_name}.labels" -}}}}
helm.sh/chart: {{{{ include "{app_name}.chart" . }}}}
{{{{ include "{app_name}.selectorLabels" . }}}}
{{{{- if .Chart.AppVersion }}}}
app.kubernetes.io/version: {{{{ .Chart.AppVersion | quote }}}}
{{{{- end }}}}
app.kubernetes.io/managed-by: {{{{ .Release.Service }}}}
{{{{- end }}}}

{{{{/*
Selector labels
*/}}}}
{{{{- define "{app_name}.selectorLabels" -}}}}
app.kubernetes.io/name: {{{{ include "{app_name}.name" . }}}}
app.kubernetes.io/instance: {{{{ .Release.Name }}}}
{{{{- end }}}}

{{{{/*
Create the name of the service account to use
*/}}}}
{{{{- define "{app_name}.serviceAccountName" -}}}}
{{{{- if .Values.serviceAccount.create }}}}
{{{{- default (include "{app_name}.fullname" .) .Values.serviceAccount.name }}}}
{{{{- else }}}}
{{{{- default "default" .Values.serviceAccount.name }}}}
{{{{- end }}}}
{{{{- end }}}}
"""
        
        with open(templates_dir / "_helpers.tpl", 'w') as f:
            f.write(helpers_content)
        
        # 2. Create deployment.yaml
        deployment_content = f"""apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{{{ include "{app_name}.fullname" . }}}}
  labels:
    {{{{- include "{app_name}.labels" . | nindent 4 }}}}
spec:
  {{{{- if not .Values.autoscaling.enabled }}}}
  replicas: {{{{ .Values.replicaCount }}}}
  {{{{- end }}}}
  selector:
    matchLabels:
      {{{{- include "{app_name}.selectorLabels" . | nindent 6 }}}}
  template:
    metadata:
      {{{{- with .Values.podAnnotations }}}}
      annotations:
        {{{{- toYaml . | nindent 8 }}}}
      {{{{- end }}}}
      labels:
        {{{{- include "{app_name}.labels" . | nindent 8 }}}}
        {{{{- with .Values.podLabels }}}}
        {{{{- toYaml . | nindent 8 }}}}
        {{{{- end }}}}
    spec:
      {{{{- with .Values.imagePullSecrets }}}}
      imagePullSecrets:
        {{{{- toYaml . | nindent 8 }}}}
      {{{{- end }}}}
      serviceAccountName: {{{{ include "{app_name}.serviceAccountName" . }}}}
      {{{{- with .Values.podSecurityContext }}}}
      securityContext:
        {{{{- toYaml . | nindent 8 }}}}
      {{{{- end }}}}
      containers:
        - name: {{{{ .Chart.Name }}}}
          {{{{- with .Values.securityContext }}}}
          securityContext:
            {{{{- toYaml . | nindent 12 }}}}
          {{{{- end }}}}
          image: "{{{{ .Values.image.repository }}}}:{{{{ .Values.image.tag | default .Chart.AppVersion }}}}"
          imagePullPolicy: {{{{ .Values.image.pullPolicy }}}}
          ports:
            - name: http
              containerPort: {{{{ .Values.service.targetPort }}}}
              protocol: TCP
          {{{{- if .Values.env }}}}
          env:
            {{{{- range .Values.env }}}}
            - name: {{{{ .name }}}}
              value: {{{{ .value | quote }}}}
            {{{{- end }}}}
          {{{{- end }}}}
          {{{{- with .Values.livenessProbe }}}}
          livenessProbe:
            {{{{- toYaml . | nindent 12 }}}}
          {{{{- end }}}}
          {{{{- with .Values.readinessProbe }}}}
          readinessProbe:
            {{{{- toYaml . | nindent 12 }}}}
          {{{{- end }}}}
          {{{{- with .Values.resources }}}}
          resources:
            {{{{- toYaml . | nindent 12 }}}}
          {{{{- end }}}}
          {{{{- with .Values.volumeMounts }}}}
          volumeMounts:
            {{{{- toYaml . | nindent 12 }}}}
          {{{{- end }}}}
      {{{{- with .Values.volumes }}}}
      volumes:
        {{{{- toYaml . | nindent 8 }}}}
      {{{{- end }}}}
      {{{{- with .Values.nodeSelector }}}}
      nodeSelector:
        {{{{- toYaml . | nindent 8 }}}}
      {{{{- end }}}}
      {{{{- with .Values.affinity }}}}
      affinity:
        {{{{- toYaml . | nindent 8 }}}}
      {{{{- end }}}}
      {{{{- with .Values.tolerations }}}}
      tolerations:
        {{{{- toYaml . | nindent 8 }}}}
      {{{{- end }}}}
"""
        
        with open(templates_dir / "deployment.yaml", 'w') as f:
            f.write(deployment_content)
        
        # 3. Create service.yaml
        service_content = f"""apiVersion: v1
kind: Service
metadata:
  name: {{{{ include "{app_name}.fullname" . }}}}
  labels:
    {{{{- include "{app_name}.labels" . | nindent 4 }}}}
spec:
  type: {{{{ .Values.service.type }}}}
  ports:
    - port: {{{{ .Values.service.port }}}}
      targetPort: http
      protocol: TCP
      name: http
  selector:
    {{{{- include "{app_name}.selectorLabels" . | nindent 4 }}}}
"""
        
        with open(templates_dir / "service.yaml", 'w') as f:
            f.write(service_content)
        
        # 4. Create serviceaccount.yaml
        serviceaccount_content = f"""{{{{- if .Values.serviceAccount.create -}}}}
apiVersion: v1
kind: ServiceAccount
metadata:
  name: {{{{ include "{app_name}.serviceAccountName" . }}}}
  labels:
    {{{{- include "{app_name}.labels" . | nindent 4 }}}}
  {{{{- with .Values.serviceAccount.annotations }}}}
  annotations:
    {{{{- toYaml . | nindent 4 }}}}
  {{{{- end }}}}
automountServiceAccountToken: {{{{ .Values.serviceAccount.automount }}}}
{{{{- end }}}}
"""
        
        with open(templates_dir / "serviceaccount.yaml", 'w') as f:
            f.write(serviceaccount_content)
        
        # 5. Create ingress.yaml
        ingress_content = f"""{{{{- if .Values.ingress.enabled -}}}}
{{{{- $fullName := include "{app_name}.fullname" . -}}}}
{{{{- $svcPort := .Values.service.port -}}}}
{{{{- if and .Values.ingress.className (not (hasKey .Values.ingress.annotations "kubernetes.io/ingress.class")) }}}}
  {{{{- $_ := set .Values.ingress.annotations "kubernetes.io/ingress.class" .Values.ingress.className}}}}
{{{{- end }}}}
{{{{- if semverCompare ">=1.19-0" .Capabilities.KubeVersion.GitVersion -}}}}
apiVersion: networking.k8s.io/v1
{{{{- else if semverCompare ">=1.14-0" .Capabilities.KubeVersion.GitVersion -}}}}
apiVersion: networking.k8s.io/v1beta1
{{{{- else -}}}}
apiVersion: extensions/v1beta1
{{{{- end }}}}
kind: Ingress
metadata:
  name: {{{{ $fullName }}}}
  labels:
    {{{{- include "{app_name}.labels" . | nindent 4 }}}}
  {{{{- with .Values.ingress.annotations }}}}
  annotations:
    {{{{- toYaml . | nindent 4 }}}}
  {{{{- end }}}}
spec:
  {{{{- if and .Values.ingress.className (semverCompare ">=1.18-0" .Capabilities.KubeVersion.GitVersion) }}}}
  ingressClassName: {{{{ .Values.ingress.className }}}}
  {{{{- end }}}}
  {{{{- if .Values.ingress.tls }}}}
  tls:
    {{{{- range .Values.ingress.tls }}}}
    - hosts:
        {{{{- range .hosts }}}}
        - {{{{ . | quote }}}}
        {{{{- end }}}}
      secretName: {{{{ .secretName }}}}
    {{{{- end }}}}
  {{{{- end }}}}
  rules:
    {{{{- range .Values.ingress.hosts }}}}
    - host: {{{{ .host | quote }}}}
      http:
        paths:
          {{{{- range .paths }}}}
          - path: {{{{ .path }}}}
            {{{{- if and .pathType (semverCompare ">=1.18-0" $.Capabilities.KubeVersion.GitVersion) }}}}
            pathType: {{{{ .pathType }}}}
            {{{{- end }}}}
            backend:
              {{{{- if semverCompare ">=1.19-0" $.Capabilities.KubeVersion.GitVersion }}}}
              service:
                name: {{{{ $fullName }}}}
                port:
                  number: {{{{ $svcPort }}}}
              {{{{- else }}}}
              serviceName: {{{{ $fullName }}}}
              servicePort: {{{{ $svcPort }}}}
              {{{{- end }}}}
          {{{{- end }}}}
    {{{{- end }}}}
{{{{- end }}}}
"""
        
        with open(templates_dir / "ingress.yaml", 'w') as f:
            f.write(ingress_content)
        
        # 6. Create hpa.yaml
        hpa_content = f"""{{{{- if .Values.autoscaling.enabled }}}}
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: {{{{ include "{app_name}.fullname" . }}}}
  labels:
    {{{{- include "{app_name}.labels" . | nindent 4 }}}}
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: {{{{ include "{app_name}.fullname" . }}}}
  minReplicas: {{{{ .Values.autoscaling.minReplicas }}}}
  maxReplicas: {{{{ .Values.autoscaling.maxReplicas }}}}
  metrics:
    {{{{- if .Values.autoscaling.targetCPUUtilizationPercentage }}}}
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: {{{{ .Values.autoscaling.targetCPUUtilizationPercentage }}}}
    {{{{- end }}}}
    {{{{- if .Values.autoscaling.targetMemoryUtilizationPercentage }}}}
    - type: Resource
      resource:
        name: memory
        target:
          type: Utilization
          averageUtilization: {{{{ .Values.autoscaling.targetMemoryUtilizationPercentage }}}}
    {{{{- end }}}}
{{{{- end }}}}
"""
        
        with open(templates_dir / "hpa.yaml", 'w') as f:
            f.write(hpa_content)
        
        # 7. Create NOTES.txt
        notes_content = f"""1. Get the application URL by running these commands:
{{{{- if .Values.ingress.enabled }}}}
{{{{- range $host := .Values.ingress.hosts }}}}
  {{{{- range .paths }}}}
  http{{{{ if $.Values.ingress.tls }}}}s{{{{ end }}}}://{{{{ $host.host }}}}{{{{ .path }}}}
  {{{{- end }}}}
{{{{- end }}}}
{{{{- else if contains "NodePort" .Values.service.type }}}}
  export NODE_PORT=$(kubectl get --namespace {{{{ .Release.Namespace }}}} -o jsonpath="{{.spec.ports[0].nodePort}}" services {{{{ include "{app_name}.fullname" . }}}})
  export NODE_IP=$(kubectl get nodes --namespace {{{{ .Release.Namespace }}}} -o jsonpath="{{.items[0].status.addresses[0].address}}")
  echo http://$NODE_IP:$NODE_PORT
{{{{- else if contains "LoadBalancer" .Values.service.type }}}}
     NOTE: It may take a few minutes for the LoadBalancer IP to be available.
           You can watch the status of by running 'kubectl get --namespace {{{{ .Release.Namespace }}}} svc -w {{{{ include "{app_name}.fullname" . }}}}'
  export SERVICE_IP=$(kubectl get svc --namespace {{{{ .Release.Namespace }}}} {{{{ include "{app_name}.fullname" . }}}} --template "{{{{ range (index .status.loadBalancer.ingress 0) }}}}{{{{.}}}}{{{{ end }}}}")
  echo http://$SERVICE_IP:{{{{ .Values.service.port }}}}
{{{{- else if contains "ClusterIP" .Values.service.type }}}}
  export POD_NAME=$(kubectl get pods --namespace {{{{ .Release.Namespace }}}} -l "app.kubernetes.io/name={{{{ include "{app_name}.name" . }}}},app.kubernetes.io/instance={{{{ .Release.Name }}}}" -o jsonpath="{{.items[0].metadata.name}}")
  export CONTAINER_PORT=$(kubectl get pod --namespace {{{{ .Release.Namespace }}}} $POD_NAME -o jsonpath="{{.spec.containers[0].ports[0].containerPort}}")
  echo "Visit http://127.0.0.1:8080 to use your application"
  kubectl --namespace {{{{ .Release.Namespace }}}} port-forward $POD_NAME 8080:$CONTAINER_PORT
{{{{- end }}}}
"""
        
        with open(templates_dir / "NOTES.txt", 'w') as f:
            f.write(notes_content)
        
        # 8. Create test-connection.yaml in tests directory
        test_content = f"""apiVersion: v1
kind: Pod
metadata:
  name: "{{{{ include "{app_name}.fullname" . }}}}-test-connection"
  labels:
    {{{{- include "{app_name}.labels" . | nindent 4 }}}}
  annotations:
    "helm.sh/hook": test
spec:
  restartPolicy: Never
  containers:
    - name: wget
      image: busybox
      command: ['wget']
      args: ['{{{{ include "{app_name}.fullname" . }}}}:{{{{ .Values.service.port }}}}']
"""
        
        with open(tests_dir / "test-connection.yaml", 'w') as f:
            f.write(test_content)
        
        print(f"📝 Created all Helm templates for {app_name}")
        return True

# Utility functions for backward compatibility
async def generate_helm_values_from_excel(excel_path: str, output_dir: str = None, force_regenerate: bool = False) -> List[Dict[str, str]]:
    """Generate Helm values from Excel - utility function"""
    helm_service = HelmService()
    return await helm_service.generate_values_from_excel(excel_path, force_regenerate)

async def deploy_application_with_helm(app_name: str, namespace: str = "default") -> Dict[str, Any]:
    """Deploy application with Helm - utility function"""
    helm_service = HelmService()
    return await helm_service.deploy_application(app_name, namespace)

async def get_helm_releases(namespace: str = None) -> List[Dict[str, Any]]:
    """Get Helm releases - utility function"""
    helm_service = HelmService()
    return await helm_service.list_releases(namespace)
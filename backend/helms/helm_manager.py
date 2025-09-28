# """
# Simple Helm Manager for Kubernetes deployments
# Clean implementation with clear error handling and logging
# """
# import os
# import subprocess
# import yaml
# import json
# from typing import Dict, List, Any, Optional
# from pathlib import Path
# import tempfile
# import logging

# # Configure logging
# logging.basicConfig(level=logging.INFO)
# logger = logging.getLogger(__name__)

# class HelmManager:
#     """Simple Helm manager for application deployments"""
    
#     def __init__(self):
#         self.charts_dir = Path(__file__).parent / "charts"
#         self.values_dir = Path(__file__).parent / "values"
#         self.templates_dir = Path(__file__).parent / "templates"
        
#         # Create directories if they don't exist
#         self.charts_dir.mkdir(exist_ok=True)
#         self.values_dir.mkdir(exist_ok=True)
#         self.templates_dir.mkdir(exist_ok=True)
        
#         # Default ECR configuration
#         self.ecr_account_id = os.getenv('AWS_ACCOUNT_ID', '088585194665')
#         self.ecr_region = os.getenv('AWS_REGION', 'ap-south-1')
    
#     def check_helm_installed(self) -> bool:
#         """Check if Helm is installed and available"""
#         try:
#             result = subprocess.run(['helm', 'version'], capture_output=True, text=True)
#             return result.returncode == 0
#         except FileNotFoundError:
#             logger.error("Helm is not installed or not in PATH")
#             return False
    
#     def check_kubernetes_connection(self) -> bool:
#         """Check if kubectl can connect to Kubernetes cluster"""
#         try:
#             result = subprocess.run(['kubectl', 'cluster-info'], capture_output=True, text=True)
#             return result.returncode == 0
#         except FileNotFoundError:
#             logger.error("kubectl is not installed or not in PATH")
#             return False
    
#     def create_helm_chart(self, app_name: str) -> bool:
#         """Create a new Helm chart for an application"""
#         try:
#             chart_path = self.charts_dir / app_name
#             if chart_path.exists():
#                 logger.info(f"Chart {app_name} already exists at {chart_path}")
#                 return True
            
#             # Create Helm chart using helm create command
#             result = subprocess.run(
#                 ['helm', 'create', str(chart_path)],
#                 capture_output=True,
#                 text=True,
#                 cwd=self.charts_dir.parent
#             )
            
#             if result.returncode == 0:
#                 logger.info(f"Successfully created Helm chart for {app_name}")
#                 return True
#             else:
#                 logger.error(f"Failed to create Helm chart: {result.stderr}")
#                 return False
                
#         except Exception as e:
#             logger.error(f"Error creating Helm chart for {app_name}: {str(e)}")
#             return False
    
#     def generate_values_file(self, app_name: str, config: Dict[str, Any]) -> Optional[Path]:
#         """Generate values.yaml file for an application"""
#         try:
#             values_data = self._build_helm_values(app_name, config)
#             values_file = self.values_dir / f"{app_name}-values.yaml"
            
#             with open(values_file, 'w') as f:
#                 yaml.dump(values_data, f, default_flow_style=False, indent=2)
            
#             logger.info(f"Generated values file: {values_file}")
#             return values_file
            
#         except Exception as e:
#             logger.error(f"Error generating values file for {app_name}: {str(e)}")
#             return None
    
#     def _build_helm_values(self, app_name: str, config: Dict[str, Any]) -> Dict[str, Any]:
#         """Build Helm values dictionary from configuration"""
        
#         # Extract configuration with defaults
#         replicas = config.get('replicas', 1)
#         image_tag = config.get('image_tag', 'latest')
#         cpu_request = config.get('resources_cpu_request', '100m')
#         cpu_limit = config.get('resources_cpu_limit', '500m')
#         memory_request = config.get('resources_memory_request', '128Mi')
#         memory_limit = config.get('resources_memory_limit', '512Mi')
#         service_type = config.get('service_type', 'ClusterIP')
#         env_vars = config.get('env_vars', {})
        
#         # HPA configuration
#         hpa_enabled = config.get('hpa_enabled', False)
#         hpa_min_replicas = config.get('hpa_min_replicas', 1)
#         hpa_max_replicas = config.get('hpa_max_replicas', 10)
#         hpa_target_cpu = config.get('hpa_target_cpu', 80)
        
#         # Ingress configuration
#         ingress_enabled = config.get('ingress_enabled', False)
#         ingress_host = config.get('ingress_host', f"{app_name}.example.com")
        
#         # Selected resources
#         selected_resources = config.get('selected_resources', ['Deployment', 'Service'])
        
#         values = {
#             'nameOverride': app_name,
#             'fullnameOverride': app_name,
            
#             'replicaCount': replicas,
            
#             'image': {
#                 'repository': f"{self.ecr_account_id}.dkr.ecr.{self.ecr_region}.amazonaws.com/{app_name}",
#                 'pullPolicy': 'Always',
#                 'tag': image_tag
#             },
            
#             'imagePullSecrets': [
#                 {'name': 'ecr-registry-secret'}
#             ],
            
#             'service': {
#                 'type': service_type,
#                 'port': 80,
#                 'targetPort': 8080,
#                 'enabled': 'Service' in selected_resources
#             },
            
#             'resources': {
#                 'limits': {
#                     'cpu': cpu_limit,
#                     'memory': memory_limit
#                 },
#                 'requests': {
#                     'cpu': cpu_request,
#                     'memory': memory_request
#                 }
#             },
            
#             'autoscaling': {
#                 'enabled': hpa_enabled,
#                 'minReplicas': hpa_min_replicas,
#                 'maxReplicas': hpa_max_replicas,
#                 'targetCPUUtilizationPercentage': hpa_target_cpu
#             },
            
#             'ingress': {
#                 'enabled': ingress_enabled,
#                 'className': '',
#                 'annotations': {},
#                 'hosts': [
#                     {
#                         'host': ingress_host,
#                         'paths': [
#                             {
#                                 'path': '/',
#                                 'pathType': 'Prefix'
#                             }
#                         ]
#                     }
#                 ],
#                 'tls': []
#             }
#         }
        
#         # Add environment variables if provided
#         if env_vars:
#             values['env'] = [
#                 {'name': key, 'value': value}
#                 for key, value in env_vars.items()
#             ]
        
#         return values
    
#     def deploy_application(self, app_name: str, config: Dict[str, Any], namespace: str = 'default') -> bool:
#         """Deploy an application using Helm"""
#         try:
#             # Check prerequisites
#             if not self.check_helm_installed():
#                 raise Exception("Helm is not installed")
            
#             if not self.check_kubernetes_connection():
#                 raise Exception("Cannot connect to Kubernetes cluster")
            
#             # Create or update chart
#             if not self.create_helm_chart(app_name):
#                 raise Exception(f"Failed to create chart for {app_name}")
            
#             # Generate values file
#             values_file = self.generate_values_file(app_name, config)
#             if not values_file:
#                 raise Exception(f"Failed to generate values file for {app_name}")
            
#             # Deploy using Helm
#             chart_path = self.charts_dir / app_name
            
#             # Check if release already exists
#             existing_release = self._check_release_exists(app_name, namespace)
            
#             if existing_release:
#                 # Upgrade existing release
#                 command = [
#                     'helm', 'upgrade', app_name, str(chart_path),
#                     '-f', str(values_file),
#                     '--namespace', namespace,
#                     '--wait',
#                     '--timeout=300s'
#                 ]
#                 action = 'upgrade'
#             else:
#                 # Install new release
#                 command = [
#                     'helm', 'install', app_name, str(chart_path),
#                     '-f', str(values_file),
#                     '--namespace', namespace,
#                     '--create-namespace',
#                     '--wait',
#                     '--timeout=300s'
#                 ]
#                 action = 'install'
            
#             logger.info(f"Running Helm {action} command: {' '.join(command)}")
            
#             result = subprocess.run(command, capture_output=True, text=True)
            
#             if result.returncode == 0:
#                 logger.info(f"Successfully deployed {app_name}")
#                 logger.info(f"Helm output: {result.stdout}")
#                 return True
#             else:
#                 logger.error(f"Helm deployment failed: {result.stderr}")
#                 return False
                
#         except Exception as e:
#             logger.error(f"Error deploying {app_name}: {str(e)}")
#             return False
    
#     def _check_release_exists(self, release_name: str, namespace: str) -> bool:
#         """Check if a Helm release already exists"""
#         try:
#             result = subprocess.run(
#                 ['helm', 'list', '-q', '--namespace', namespace],
#                 capture_output=True,
#                 text=True
#             )
            
#             if result.returncode == 0:
#                 releases = result.stdout.strip().split('\n')
#                 return release_name in releases
            
#             return False
            
#         except Exception:
#             return False
    
#     def get_release_status(self, app_name: str, namespace: str = 'default') -> Optional[Dict[str, Any]]:
#         """Get the status of a Helm release"""
#         try:
#             result = subprocess.run(
#                 ['helm', 'status', app_name, '--namespace', namespace, '--output', 'json'],
#                 capture_output=True,
#                 text=True
#             )
            
#             if result.returncode == 0:
#                 return json.loads(result.stdout)
#             else:
#                 logger.warning(f"Release {app_name} not found: {result.stderr}")
#                 return None
                
#         except Exception as e:
#             logger.error(f"Error getting release status for {app_name}: {str(e)}")
#             return None
    
#     def uninstall_application(self, app_name: str, namespace: str = 'default') -> bool:
#         """Uninstall an application using Helm"""
#         try:
#             result = subprocess.run(
#                 ['helm', 'uninstall', app_name, '--namespace', namespace],
#                 capture_output=True,
#                 text=True
#             )
            
#             if result.returncode == 0:
#                 logger.info(f"Successfully uninstalled {app_name}")
#                 return True
#             else:
#                 logger.error(f"Failed to uninstall {app_name}: {result.stderr}")
#                 return False
                
#         except Exception as e:
#             logger.error(f"Error uninstalling {app_name}: {str(e)}")
#             return False
    
#     def list_releases(self, namespace: str = 'default') -> List[Dict[str, Any]]:
#         """List all Helm releases"""
#         try:
#             result = subprocess.run(
#                 ['helm', 'list', '--namespace', namespace, '--output', 'json'],
#                 capture_output=True,
#                 text=True
#             )
            
#             if result.returncode == 0:
#                 return json.loads(result.stdout)
#             else:
#                 logger.error(f"Failed to list releases: {result.stderr}")
#                 return []
                
#         except Exception as e:
#             logger.error(f"Error listing releases: {str(e)}")
#             return []
    
#     def save_configuration(self, app_name: str, config: Dict[str, Any]) -> bool:
#         """Save configuration without deploying"""
#         try:
#             values_file = self.generate_values_file(app_name, config)
#             if values_file:
#                 logger.info(f"Configuration saved for {app_name}")
#                 return True
#             return False
#         except Exception as e:
#             logger.error(f"Error saving configuration for {app_name}: {str(e)}")
#             return False
    
#     def get_health_status(self) -> Dict[str, Any]:
#         """Get health status of Helm and Kubernetes connectivity"""
#         return {
#             'helm_available': self.check_helm_installed(),
#             'kubernetes_connected': self.check_kubernetes_connection(),
#             'charts_directory': str(self.charts_dir),
#             'values_directory': str(self.values_dir)
#         }
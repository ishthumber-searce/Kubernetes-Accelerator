"""
EKS Terraform Service
Handles EKS cluster creation, management, and integration with existing services
"""
import os
import json
import asyncio
import subprocess
import tempfile
import shutil
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

from app.models.eks_models import (
    SimpleEKSConfiguration, 
    EKSClusterStatus,
    EKSDeploymentResponse,
    TerraformState,
    TerraformError,
    ClusterNotFoundError,
    ClusterAlreadyExistsError
)

# Load environment variables
load_dotenv()

class EKSTerraformService:
    """Service class for EKS cluster operations using Terraform"""
    
    def __init__(self):
        self.base_dir = Path(__file__).parent.parent.parent
        self.terraform_template_dir = self.base_dir / "terraform" / "eks-cluster-template"
        self.terraform_clusters_dir = self.base_dir / "terraform" / "clusters"
        self.kubeconfig_dir = self.base_dir / "kubeconfigs"
        
        # Ensure directories exist
        self.terraform_clusters_dir.mkdir(parents=True, exist_ok=True)
        self.kubeconfig_dir.mkdir(parents=True, exist_ok=True)
        
        # AWS configuration from environment
        self.aws_region = os.getenv('AWS_DEFAULT_REGION', 'ap-south-1')
        self.aws_account_id = os.getenv('AWS_ACCOUNT_ID')
        
    async def create_cluster(self, eks_config: SimpleEKSConfiguration) -> Dict[str, Any]:
        """
        Create EKS cluster infrastructure only
        No application building or deployment - pure infrastructure creation
        """
        try:
            print(f"🚀 Starting EKS cluster creation for {eks_config.cluster_name}")
            print(f"🏗️ Creating infrastructure: cluster, node groups, IAM roles")
            
            # 1. Check if cluster already exists
            if await self._cluster_exists(eks_config.cluster_name):
                print(f"⚠️ EKS cluster {eks_config.cluster_name} already exists")
                return await self._get_existing_cluster_info(eks_config.cluster_name)
            
            # 2. Generate Terraform configuration
            cluster_dir = await self._generate_terraform_config(eks_config)
            print(f"✅ Generated Terraform configuration in {cluster_dir}")
            
            # 3. Initialize Terraform
            await self._run_terraform_init(cluster_dir)
            print("✅ Terraform initialized")
            
            # 4. Plan Terraform changes
            plan_output = await self._run_terraform_plan(cluster_dir)
            print("✅ Terraform plan completed")
            
            # 5. Apply Terraform configuration
            apply_output = await self._run_terraform_apply(cluster_dir)
            print("✅ EKS cluster created successfully")
            
            # 6. Get cluster outputs
            cluster_outputs = await self._get_terraform_outputs(cluster_dir)
            
            # 7. Generate and save kubeconfig
            kubeconfig_path = await self._generate_kubeconfig(eks_config.cluster_name, cluster_outputs)
            print(f"✅ Kubeconfig saved to {kubeconfig_path}")
            
            # 8. Update kubectl context using AWS CLI
            await self._update_kubeconfig_with_aws_cli(eks_config.cluster_name, eks_config.region)
            print("✅ kubectl context updated with AWS CLI")
            
            return {
                "status": "success",
                "cluster_name": eks_config.cluster_name,
                "cluster_endpoint": cluster_outputs.get("cluster_endpoint"),
                "cluster_version": cluster_outputs.get("cluster_version"),
                "node_group_status": cluster_outputs.get("node_group_status"),
                "kubeconfig_path": str(kubeconfig_path),
                "kubeconfig_updated": True,
                "kubectl_context": f"arn:aws:eks:{eks_config.region}:*:cluster/{eks_config.cluster_name}",
                "terraform_outputs": cluster_outputs,
                "created_at": datetime.now().isoformat(),
                "next_steps": {
                    "kubectl_ready": "kubectl is now configured to use this EKS cluster",
                    "helm_ready": "Helm can now deploy applications to this cluster",
                    "verify_connection": "Run 'kubectl cluster-info' to verify connection"
                }
            }
            
        except Exception as e:
            print(f"❌ EKS cluster creation failed: {str(e)}")
            raise TerraformError(f"Failed to create EKS cluster: {str(e)}")
    
    async def destroy_cluster(self, cluster_name: str) -> Dict[str, Any]:
        """Destroy an existing EKS cluster and all associated resources"""
        try:
            cluster_dir = self.terraform_clusters_dir / cluster_name
            
            if not cluster_dir.exists():
                raise TerraformError(f"Cluster directory '{cluster_name}' not found")
            
            print(f"🗑️ Starting destruction of EKS cluster: {cluster_name}")
            
            # 1. Initialize Terraform (in case it's needed)
            await self._run_terraform_init(cluster_dir)
            print("✅ Terraform initialized")
            
            # 2. Run terraform destroy
            destroy_output = await self._run_terraform_destroy(cluster_dir)
            print("✅ EKS cluster destroyed successfully")
            
            # 3. Clean up kubeconfig
            kubeconfig_path = self.kubeconfig_dir / f"{cluster_name}-kubeconfig.yaml"
            if kubeconfig_path.exists():
                kubeconfig_path.unlink()
                print(f"✅ Removed kubeconfig: {kubeconfig_path}")
            
            # 4. Remove cluster directory and all Terraform files
            import shutil
            if cluster_dir.exists():
                shutil.rmtree(cluster_dir)
                print(f"✅ Removed cluster directory: {cluster_dir}")
            
            # 5. Update kubectl context to remove the deleted cluster
            await self._remove_kubectl_context(cluster_name)
            
            return {
                "status": "success",
                "cluster_name": cluster_name,
                "message": f"EKS cluster '{cluster_name}' and all associated resources have been destroyed",
                "destroyed_at": datetime.now().isoformat(),
                "destroy_output": destroy_output.get("destroy_output", "")
            }
            
        except Exception as e:
            print(f"❌ EKS cluster destruction failed: {str(e)}")
            raise TerraformError(f"Failed to destroy EKS cluster: {str(e)}")

    async def _generate_terraform_config(self, eks_config: SimpleEKSConfiguration) -> Path:
        """Generate Terraform configuration for the specific cluster"""
        cluster_dir = self.terraform_clusters_dir / eks_config.cluster_name
        cluster_dir.mkdir(parents=True, exist_ok=True)
        
        # Copy template files
        for template_file in ["main.tf", "variables.tf", "outputs.tf", "versions.tf"]:
            src = self.terraform_template_dir / template_file
            dst = cluster_dir / template_file
            if src.exists():
                shutil.copy2(src, dst)
        
        # Generate terraform.tfvars
        tfvars_content = self._generate_tfvars(eks_config)
        tfvars_path = cluster_dir / "terraform.tfvars"
        with open(tfvars_path, 'w') as f:
            f.write(tfvars_content)
        
        # Generate backend configuration (local state for now)
        backend_content = self._generate_backend_config(eks_config.cluster_name)
        backend_path = cluster_dir / "backend.tf"
        with open(backend_path, 'w') as f:
            f.write(backend_content)
        
        return cluster_dir
    
    def _generate_tfvars(self, eks_config: SimpleEKSConfiguration) -> str:
        """Generate terraform.tfvars content from EKS configuration"""
        instance_types_str = '["' + '", "'.join(eks_config.node_group.instance_types) + '"]'
        subnet_ids_str = '["' + '", "'.join(eks_config.existing_infrastructure.subnet_ids) + '"]'
        security_group_ids_str = '["' + '", "'.join(eks_config.existing_infrastructure.security_group_ids) + '"]'
        
        return f'''# Terraform variables for EKS cluster: {eks_config.cluster_name}
# Generated by KubernetesAccelerator on {datetime.now().isoformat()}

# Basic Configuration
aws_region          = "{eks_config.region}"
cluster_name        = "{eks_config.cluster_name}"
kubernetes_version  = "{eks_config.kubernetes_version.value}"

# Existing Infrastructure
vpc_id              = "{eks_config.existing_infrastructure.vpc_id}"
subnet_ids          = {subnet_ids_str}
security_group_ids  = {security_group_ids_str}

# Node Group Configuration
node_group_name     = "{eks_config.node_group.name}"
instance_types      = {instance_types_str}
node_desired_size   = {eks_config.node_group.desired_size}
node_max_size       = {eks_config.node_group.max_size}
node_min_size       = {eks_config.node_group.min_size}
disk_size          = {eks_config.node_group.disk_size}

# Feature Flags
enable_logging      = {str(eks_config.enable_logging).lower()}
enable_spot_instances = {str(eks_config.enable_spot_instances).lower()}

# Additional Tags
additional_tags = {{
  "Environment" = "development"
  "CreatedBy"   = "KubernetesAccelerator"
  "Applications" = "{','.join(eks_config.applications_to_deploy)}"
}}
'''
    
    def _generate_backend_config(self, cluster_name: str) -> str:
        """Generate backend configuration for Terraform state"""
        return f'''# Backend configuration for {cluster_name}
# Using local backend for development
# TODO: Consider using S3 backend for production

terraform {{
  backend "local" {{
    path = "terraform.tfstate"
  }}
}}
'''
    
    async def _run_terraform_command(
        self, 
        command: List[str], 
        cwd: Path,
        capture_output: bool = True
    ) -> subprocess.CompletedProcess:
        """Run terraform command asynchronously"""
        full_command = ["terraform"] + command
        print(f"🔧 Running: {' '.join(full_command)} in {cwd}")
        
        # Set environment variables for AWS
        env = os.environ.copy()
        env.update({
            'AWS_REGION': self.aws_region,
            'AWS_DEFAULT_REGION': self.aws_region,
        })
        
        # Add AWS credentials if available
        if os.getenv('AWS_ACCESS_KEY_ID'):
            env['AWS_ACCESS_KEY_ID'] = os.getenv('AWS_ACCESS_KEY_ID')
        if os.getenv('AWS_SECRET_ACCESS_KEY'):
            env['AWS_SECRET_ACCESS_KEY'] = os.getenv('AWS_SECRET_ACCESS_KEY')
        if os.getenv('AWS_SESSION_TOKEN'):
            env['AWS_SESSION_TOKEN'] = os.getenv('AWS_SESSION_TOKEN')
        
        try:
            if capture_output:
                process = await asyncio.create_subprocess_exec(
                    *full_command,
                    cwd=cwd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    env=env
                )
                stdout, stderr = await process.communicate()
                
                result = subprocess.CompletedProcess(
                    args=full_command,
                    returncode=process.returncode,
                    stdout=stdout.decode(),
                    stderr=stderr.decode()
                )
            else:
                process = await asyncio.create_subprocess_exec(
                    *full_command,
                    cwd=cwd,
                    env=env
                )
                returncode = await process.wait()
                result = subprocess.CompletedProcess(
                    args=full_command,
                    returncode=returncode,
                    stdout="",
                    stderr=""
                )
            
            # Handle terraform plan -detailed-exitcode special case
            # Exit codes: 0 = no changes, 1 = error, 2 = changes present
            if "plan" in command and "-detailed-exitcode" in command:
                if result.returncode == 1:  # Only treat exit code 1 as error for plan
                    error_msg = f"Terraform command failed: {' '.join(full_command)}\\nSTDERR: {result.stderr}\\nSTDOUT: {result.stdout}"
                    print(f"❌ {error_msg}")
                    raise TerraformError(error_msg)
            elif result.returncode != 0:
                error_msg = f"Terraform command failed: {' '.join(full_command)}\\nSTDERR: {result.stderr}\\nSTDOUT: {result.stdout}"
                print(f"❌ {error_msg}")
                raise TerraformError(error_msg)
            
            print(f"✅ Terraform command completed: {' '.join(command)}")
            return result
            
        except Exception as e:
            error_msg = f"Failed to execute terraform command: {' '.join(full_command)}\\nError: {str(e)}"
            print(f"❌ {error_msg}")
            raise TerraformError(error_msg)
    
    async def _run_terraform_init(self, cluster_dir: Path) -> None:
        """Initialize Terraform in cluster directory"""
        await self._run_terraform_command(["init"], cluster_dir)
    
    async def _run_terraform_plan(self, cluster_dir: Path) -> Dict[str, Any]:
        """Run terraform plan and return output"""
        result = await self._run_terraform_command(
            ["plan", "-out=tfplan", "-detailed-exitcode"], 
            cluster_dir
        )
        
        # Get plan in JSON format for analysis
        plan_result = await self._run_terraform_command(
            ["show", "-json", "tfplan"], 
            cluster_dir
        )
        
        try:
            plan_data = json.loads(plan_result.stdout)
            return {
                "plan_output": result.stdout,
                "plan_data": plan_data,
                "changes_present": result.returncode == 2  # terraform plan returns 2 if changes
            }
        except json.JSONDecodeError:
            return {
                "plan_output": result.stdout,
                "plan_data": {},
                "changes_present": True
            }
    
    async def _run_terraform_apply(self, cluster_dir: Path) -> Dict[str, Any]:
        """Apply terraform configuration"""
        result = await self._run_terraform_command(
            ["apply", "-auto-approve", "tfplan"], 
            cluster_dir
        )
        
        return {
            "apply_output": result.stdout,
            "returncode": result.returncode
        }
    
    async def _run_terraform_destroy(self, cluster_dir: Path) -> Dict[str, Any]:
        """Destroy terraform infrastructure"""
        result = await self._run_terraform_command(
            ["destroy", "-auto-approve"], 
            cluster_dir
        )
        
        return {
            "destroy_output": result.stdout,
            "returncode": result.returncode
        }
    
    async def _get_terraform_outputs(self, cluster_dir: Path) -> Dict[str, Any]:
        """Get terraform outputs as JSON"""
        result = await self._run_terraform_command(
            ["output", "-json"], 
            cluster_dir
        )
        
        try:
            outputs = json.loads(result.stdout)
            # Extract values from terraform output format
            extracted_outputs = {}
            for key, value_data in outputs.items():
                extracted_outputs[key] = value_data.get("value")
            
            return extracted_outputs
        except json.JSONDecodeError as e:
            print(f"❌ Failed to parse terraform outputs: {e}")
            return {}
    
    async def _generate_kubeconfig(self, cluster_name: str, cluster_outputs: Dict[str, Any]) -> Path:
        """Generate kubeconfig file for the cluster"""
        kubeconfig_path = self.kubeconfig_dir / f"{cluster_name}-kubeconfig.yaml"
        
        kubeconfig_data = cluster_outputs.get("kubeconfig_data", {})
        endpoint = kubeconfig_data.get("cluster_endpoint")
        ca_data = kubeconfig_data.get("cluster_certificate_authority_data")
        region = kubeconfig_data.get("region", self.aws_region)
        
        kubeconfig_content = f"""apiVersion: v1
clusters:
- cluster:
    certificate-authority-data: {ca_data}
    server: {endpoint}
  name: {cluster_name}
contexts:
- context:
    cluster: {cluster_name}
    user: {cluster_name}
  name: {cluster_name}
current-context: {cluster_name}
kind: Config
preferences: {{}}
users:
- name: {cluster_name}
  user:
    exec:
      apiVersion: client.authentication.k8s.io/v1beta1
      command: aws
      args:
        - eks
        - get-token
        - --cluster-name
        - {cluster_name}
        - --region
        - {region}
"""
        
        with open(kubeconfig_path, 'w') as f:
            f.write(kubeconfig_content)
        
        return kubeconfig_path
    
    async def _update_kubeconfig_with_aws_cli(self, cluster_name: str, region: str) -> None:
        """Update kubeconfig using AWS CLI to set kubectl context for the new EKS cluster"""
        try:
            print(f"🔧 Updating kubeconfig for cluster {cluster_name} in region {region}")
            
            # Run aws eks update-kubeconfig command
            env = os.environ.copy()
            
            # Add AWS credentials to environment if available
            if os.getenv('AWS_ACCESS_KEY_ID'):
                env['AWS_ACCESS_KEY_ID'] = os.getenv('AWS_ACCESS_KEY_ID')
            if os.getenv('AWS_SECRET_ACCESS_KEY'):
                env['AWS_SECRET_ACCESS_KEY'] = os.getenv('AWS_SECRET_ACCESS_KEY')
            if os.getenv('AWS_SESSION_TOKEN'):
                env['AWS_SESSION_TOKEN'] = os.getenv('AWS_SESSION_TOKEN')
            
            process = await asyncio.create_subprocess_exec(
                "aws", "eks", "update-kubeconfig", 
                "--name", cluster_name,
                "--region", region,
                env=env,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                print(f"✅ Successfully updated kubeconfig for cluster {cluster_name}")
                print(f"   Output: {stdout.decode().strip()}")
                
                # Verify kubectl can connect to the cluster
                await self._verify_kubectl_connection(cluster_name)
            else:
                error_msg = stderr.decode().strip()
                print(f"❌ Failed to update kubeconfig: {error_msg}")
                raise Exception(f"AWS CLI update-kubeconfig failed: {error_msg}")
                
        except Exception as e:
            print(f"❌ Failed to update kubeconfig with AWS CLI: {str(e)}")
            raise Exception(f"Failed to update kubeconfig: {str(e)}")
    
    async def _verify_kubectl_connection(self, cluster_name: str) -> None:
        """Verify kubectl can connect to the EKS cluster"""
        try:
            process = await asyncio.create_subprocess_exec(
                "kubectl", "cluster-info",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                print(f"✅ kubectl successfully connected to cluster {cluster_name}")
                print(f"   Cluster info: {stdout.decode().strip()}")
            else:
                print(f"⚠️ kubectl connection verification failed: {stderr.decode().strip()}")
                
        except Exception as e:
            print(f"⚠️ Failed to verify kubectl connection: {str(e)}")
    
    async def _remove_kubectl_context(self, cluster_name: str) -> None:
        """Remove kubectl context for the deleted cluster"""
        try:
            # Get all contexts to find the one for this cluster
            process = await asyncio.create_subprocess_exec(
                "kubectl", "config", "get-contexts", "-o", "name",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                contexts = stdout.decode().strip().split('\n')
                cluster_context = None
                
                # Find context that matches this cluster
                for context in contexts:
                    if cluster_name in context:
                        cluster_context = context
                        break
                
                if cluster_context:
                    # Delete the context
                    delete_process = await asyncio.create_subprocess_exec(
                        "kubectl", "config", "delete-context", cluster_context,
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE
                    )
                    
                    await delete_process.communicate()
                    
                    if delete_process.returncode == 0:
                        print(f"✅ Removed kubectl context: {cluster_context}")
                    else:
                        print(f"⚠️ Failed to remove kubectl context: {cluster_context}")
                else:
                    print(f"ℹ️ No kubectl context found for cluster: {cluster_name}")
            
        except Exception as e:
            print(f"⚠️ Failed to remove kubectl context: {str(e)}")

    async def _update_kubectl_context(self, kubeconfig_path: Path) -> None:
        """Update kubectl to use the new cluster context"""
        try:
            # Set KUBECONFIG environment variable
            env = os.environ.copy()
            env['KUBECONFIG'] = str(kubeconfig_path)
            
            # Test kubectl connectivity
            result = await asyncio.create_subprocess_exec(
                "kubectl", "cluster-info",
                env=env,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            await result.communicate()
            
            if result.returncode == 0:
                print("✅ kubectl connectivity verified")
            else:
                print("⚠️ kubectl connectivity test failed, but kubeconfig was generated")
                
        except Exception as e:
            print(f"⚠️ Failed to test kubectl connectivity: {e}")
    
    async def _cluster_exists(self, cluster_name: str) -> bool:
        """Check if EKS cluster already exists"""
        cluster_dir = self.terraform_clusters_dir / cluster_name
        state_file = cluster_dir / "terraform.tfstate"
        
        if not state_file.exists():
            return False
        
        # Check if cluster exists in AWS
        try:
            env = os.environ.copy()
            result = await asyncio.create_subprocess_exec(
                "aws", "eks", "describe-cluster", 
                "--name", cluster_name,
                "--region", self.aws_region,
                env=env,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            await result.communicate()
            return result.returncode == 0
            
        except Exception:
            return False
    
    async def _get_existing_cluster_info(self, cluster_name: str) -> Dict[str, Any]:
        """Get information about existing cluster"""
        cluster_dir = self.terraform_clusters_dir / cluster_name
        
        try:
            cluster_outputs = await self._get_terraform_outputs(cluster_dir)
            # Clean up kubeconfig file
            kubeconfig_path = self.kubeconfig_dir / f"{cluster_name}-kubeconfig.yaml"
            
            return {
                "status": "exists",
                "cluster_name": cluster_name,
                "cluster_endpoint": cluster_outputs.get("cluster_endpoint"),
                "cluster_version": cluster_outputs.get("cluster_version"),
                "kubeconfig_path": str(kubeconfig_path) if kubeconfig_path.exists() else None,
                "terraform_outputs": cluster_outputs,
                "message": "Cluster already exists, using existing configuration"
            }
        except Exception as e:
            raise ClusterNotFoundError(f"Cluster {cluster_name} state inconsistent: {str(e)}")
    
    async def get_cluster_status(self, cluster_name: str) -> EKSClusterStatus:
        """Get current status of EKS cluster"""
        try:
            env = os.environ.copy()
            result = await asyncio.create_subprocess_exec(
                "aws", "eks", "describe-cluster",
                "--name", cluster_name,
                "--region", self.aws_region,
                env=env,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await result.communicate()
            
            if result.returncode != 0:
                raise ClusterNotFoundError(f"Cluster {cluster_name} not found in AWS")
            
            cluster_data = json.loads(stdout.decode())["cluster"]
            
            return EKSClusterStatus(
                cluster_name=cluster_name,
                status=cluster_data["status"],
                endpoint=cluster_data.get("endpoint"),
                version=cluster_data.get("version"),
                platform_version=cluster_data.get("platformVersion"),
                created_at=cluster_data.get("createdAt"),
                terraform_state_path=str(self.terraform_clusters_dir / cluster_name / "terraform.tfstate")
            )
            
        except ClusterNotFoundError:
            # Re-raise ClusterNotFoundError as-is
            raise
        except Exception as e:
            raise TerraformError(f"Failed to get cluster status: {str(e)}")
    
    async def list_clusters(self) -> List[Dict[str, Any]]:
        """List all managed EKS clusters"""
        clusters = []
        
        for cluster_dir in self.terraform_clusters_dir.iterdir():
            if cluster_dir.is_dir() and (cluster_dir / "terraform.tfstate").exists():
                try:
                    status = await self.get_cluster_status(cluster_dir.name)
                    clusters.append(status.dict())
                except Exception as e:
                    clusters.append({
                        "cluster_name": cluster_dir.name,
                        "status": "unknown",
                        "error": str(e)
                    })
        
        return clusters
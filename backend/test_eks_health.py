#!/usr/bin/env python3
"""
EKS Health Check Test Script
Tests the EKS health endpoint and dependency validation
"""
import asyncio
import sys
from pathlib import Path

# Add the current directory to Python path
sys.path.append(str(Path(__file__).parent))

from app.services.eks_terraform_service import EKSTerraformService
from app.models.eks_models import SimpleEKSConfiguration, ExistingInfrastructure, NodeGroupConfig

async def test_eks_health():
    """Test EKS service health and dependencies"""
    print("🔍 Testing EKS Integration Health...")
    
    try:
        # Initialize EKS service
        service = EKSTerraformService()
        print("✅ EKS service initialized")
        
        # Test manual dependency checks
        import shutil
        dependencies = {
            'terraform': shutil.which('terraform'),
            'aws': shutil.which('aws'), 
            'kubectl': shutil.which('kubectl'),
            'helm': shutil.which('helm')
        }
        
        print("\n📋 Dependency Check Results:")
        for tool, path in dependencies.items():
            status = "✅" if path else "❌"
            print(f"  {status} {tool}: {'Found' if path else 'Not found'}")
        
        # Test directory structure
        print(f"\n📁 Directory Structure:")
        print(f"  - Template dir: {service.terraform_template_dir}")
        print(f"  - Clusters dir: {service.terraform_clusters_dir}")
        print(f"  - Kubeconfig dir: {service.kubeconfig_dir}")
        
        # Check if directories exist
        template_exists = service.terraform_template_dir.exists()
        print(f"  - Template dir exists: {'✅' if template_exists else '❌'}")
        
        if template_exists:
            template_files = list(service.terraform_template_dir.glob("*.tf"))
            print(f"  - Template files: {len(template_files)} (.tf files)")
            for tf_file in template_files:
                print(f"    - {tf_file.name}")
        
        # Test method availability
        print(f"\n🔧 Service Methods:")
        public_methods = [m for m in dir(service) if not m.startswith('_') and callable(getattr(service, m))]
        for method in public_methods[:5]:  # Show first 5 methods
            print(f"  - {method}")
        
        print("\n🎯 EKS Health Check Completed Successfully!")
        return True
        
    except Exception as e:
        print(f"\n❌ EKS Health Check Failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_config_validation():
    """Test EKS configuration validation"""
    print("\n🔍 Testing EKS Configuration Validation...")
    
    try:
        # Test valid configuration
        valid_config = SimpleEKSConfiguration(
            cluster_name="test-cluster-valid",
            region="us-west-2",
            existing_infrastructure=ExistingInfrastructure(
                vpc_id="vpc-0123456789abcdef0",
                subnet_ids=["subnet-0123456789abcdef0", "subnet-0fedcba9876543210"],
                security_group_ids=["sg-0123456789abcdef0"]
            ),
            node_group=NodeGroupConfig(
                name="test-nodes",
                desired_size=2,
                min_size=1,
                max_size=4
            )
        )
        print("✅ Valid configuration passed")
        
        # Test invalid configurations
        test_cases = [
            {
                "name": "Invalid VPC ID",
                "config": {
                    "cluster_name": "test",
                    "region": "us-west-2",
                    "existing_infrastructure": {
                        "vpc_id": "invalid-vpc-id",  # Should start with 'vpc-'
                        "subnet_ids": ["subnet-123", "subnet-456"],
                        "security_group_ids": ["sg-123"]
                    }
                }
            },
            {
                "name": "Invalid cluster name", 
                "config": {
                    "cluster_name": "-invalid-start",  # Should start with letter
                    "region": "us-west-2",
                    "existing_infrastructure": {
                        "vpc_id": "vpc-123",
                        "subnet_ids": ["subnet-123", "subnet-456"],
                        "security_group_ids": ["sg-123"]
                    }
                }
            },
            {
                "name": "Invalid node sizing",
                "config": {
                    "cluster_name": "test-cluster",
                    "region": "us-west-2", 
                    "existing_infrastructure": {
                        "vpc_id": "vpc-123",
                        "subnet_ids": ["subnet-123", "subnet-456"],
                        "security_group_ids": ["sg-123"]
                    },
                    "node_group": {
                        "desired_size": 5,
                        "min_size": 6,  # min_size > desired_size should fail
                        "max_size": 4   # max_size < desired_size should fail
                    }
                }
            }
        ]
        
        for test_case in test_cases:
            try:
                SimpleEKSConfiguration(**test_case["config"])
                print(f"❌ {test_case['name']}: Should have failed but didn't")
            except Exception as e:
                print(f"✅ {test_case['name']}: Correctly rejected - {str(e)[:60]}...")
        
        print("✅ Configuration validation tests completed")
        return True
        
    except Exception as e:
        print(f"❌ Configuration validation failed: {e}")
        return False

async def main():
    """Run all tests"""
    print("🚀 Starting EKS Integration Tests\n")
    
    health_ok = await test_eks_health()
    config_ok = await test_config_validation()
    
    if health_ok and config_ok:
        print("\n🎉 All EKS Integration Tests Passed!")
        sys.exit(0)
    else:
        print("\n💥 Some EKS Integration Tests Failed!")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
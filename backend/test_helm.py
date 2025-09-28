#!/usr/bin/env python3
"""
Simple test script for the new Helm implementation
"""
import sys
import os
import json
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from helms.helm_manager import HelmManager

def test_helm_manager():
    """Test the basic functionality of HelmManager"""
    print("🧪 Testing HelmManager...")
    
    # Initialize the manager
    helm_manager = HelmManager()
    print(f"✅ HelmManager initialized")
    print(f"   Charts directory: {helm_manager.charts_dir}")
    print(f"   Values directory: {helm_manager.values_dir}")
    
    # Test health check
    print("\n🔍 Running health checks...")
    health = helm_manager.get_health_status()
    for key, value in health.items():
        status = "✅" if value else "❌"
        print(f"   {status} {key}: {value}")
    
    # Test configuration generation
    print("\n📝 Testing configuration generation...")
    test_config = {
        "replicas": 2,
        "image_tag": "v1.0.0",
        "resources_cpu_request": "200m",
        "resources_cpu_limit": "1000m",
        "resources_memory_request": "256Mi",
        "resources_memory_limit": "1Gi",
        "hpa_enabled": True,
        "hpa_min_replicas": 2,
        "hpa_max_replicas": 10,
        "hpa_target_cpu": 70,
        "service_type": "ClusterIP",
        "ingress_enabled": True,
        "ingress_host": "test-app.example.com",
        "env_vars": {
            "DATABASE_URL": "postgres://localhost:5432/testdb",
            "DEBUG": "false"
        },
        "selected_resources": ["Deployment", "Service", "HorizontalPodAutoscaler", "Ingress"]
    }
    
    app_name = "test-app"
    values_file = helm_manager.generate_values_file(app_name, test_config)
    
    if values_file and values_file.exists():
        print(f"   ✅ Values file created: {values_file}")
        with open(values_file, 'r') as f:
            values_content = f.read()
        print("   📄 Generated values.yaml:")
        print("   " + "\n   ".join(values_content.split("\n")[:20]))  # Show first 20 lines
        if len(values_content.split("\n")) > 20:
            print("   ... (truncated)")
    else:
        print("   ❌ Failed to create values file")
        return False
    
    # Test save configuration
    print(f"\n💾 Testing save configuration...")
    save_result = helm_manager.save_configuration(app_name, test_config)
    print(f"   {'✅' if save_result else '❌'} Save configuration: {save_result}")
    
    # Test chart creation (will use helm create if available)
    if health['helm_available']:
        print(f"\n📊 Testing chart creation...")
        chart_result = helm_manager.create_helm_chart(app_name)
        print(f"   {'✅' if chart_result else '❌'} Create chart: {chart_result}")
        
        if chart_result:
            chart_path = helm_manager.charts_dir / app_name
            print(f"   📁 Chart created at: {chart_path}")
    
    print("\n🎉 Test completed!")
    return True

def test_api_models():
    """Test that our API models work correctly with the expected data"""
    print("\n🧪 Testing API models...")
    
    # Simulate the data that comes from the frontend
    frontend_data = {
        "replicas": 1,
        "image_tag": "latest",
        "resources_cpu_request": "100m",
        "resources_cpu_limit": "500m",
        "resources_memory_request": "128Mi",
        "resources_memory_limit": "512Mi",
        "hpa_enabled": False,
        "hpa_min_replicas": 1,
        "hpa_max_replicas": 10,
        "hpa_target_cpu": 80,
        "service_type": "ClusterIP",
        "ingress_enabled": False,
        "ingress_host": "app-2.example.com",
        "env_vars": {},
        "selected_resources": ["Deployment", "Service"]
    }
    
    try:
        # Test that our HelmConfig model can parse this data
        sys.path.append('/Users/ish.thumber/Downloads/Ish/Eks-axl/backend')
        from app.routers.helm_simple import HelmConfig
        
        config = HelmConfig(**frontend_data)
        print("   ✅ Frontend data successfully parsed by HelmConfig model")
        print(f"   📊 Config: replicas={config.replicas}, image_tag={config.image_tag}")
        
        # Test conversion to dictionary
        config_dict = config.dict()
        print("   ✅ Successfully converted to dictionary")
        
        return True
    except Exception as e:
        print(f"   ❌ Error parsing frontend data: {str(e)}")
        return False

if __name__ == "__main__":
    print("🚀 Starting Helm Implementation Tests")
    print("=" * 50)
    
    success = True
    success &= test_helm_manager()
    success &= test_api_models()
    
    print("\n" + "=" * 50)
    if success:
        print("✅ All tests passed!")
    else:
        print("❌ Some tests failed!")
    
    sys.exit(0 if success else 1)
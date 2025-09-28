#!/usr/bin/env python3
"""
Test the fixed Helm service implementation
"""
import sys
import os
import asyncio
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.helm_service import HelmService

async def test_fixed_helm_service():
    """Test the fixed Helm service"""
    print("🧪 Testing Fixed Helm Service...")
    
    helm_service = HelmService()
    print(f"✅ HelmService initialized")
    print(f"   Values directory: {helm_service.values_dir}")
    print(f"   Charts directory: {helm_service.charts_dir}")
    
    # Test health check
    print("\n🔍 Running health checks...")
    health = await helm_service.health_check()
    for key, value in health.items():
        status = "✅" if value else "❌"
        print(f"   {status} {key}: {value}")
    
    # Test configuration saving with frontend-like data
    print("\n📝 Testing configuration saving...")
    frontend_config = {
        "replicas": 2,
        "image_tag": "v1.2.3",
        "resources_cpu_request": "200m",
        "resources_cpu_limit": "1000m",
        "resources_memory_request": "256Mi", 
        "resources_memory_limit": "1Gi",
        "hpa_enabled": True,
        "hpa_min_replicas": 2,
        "hpa_max_replicas": 8,
        "hpa_target_cpu": 70,
        "service_type": "NodePort",
        "ingress_enabled": True,
        "ingress_host": "test-app.example.com",
        "env_vars": {
            "NODE_ENV": "production",
            "DEBUG": "false"
        },
        "selected_resources": ["Deployment", "Service", "HorizontalPodAutoscaler", "Ingress"],
        "app_name": "test-fixed-app"
    }
    
    app_name = "test-fixed-app"
    
    try:
        save_result = await helm_service.update_application_values(app_name, frontend_config)
        print(f"   ✅ Configuration saved: {save_result}")
        
        # Check if values file was created
        values_file = helm_service.values_dir / f"{app_name}-values.yaml"
        if values_file.exists():
            print(f"   ✅ Values file created: {values_file}")
            with open(values_file, 'r') as f:
                content = f.read()
            print("   📄 Values file content (first 500 chars):")
            print("   " + content[:500].replace("\n", "\n   "))
            
        else:
            print(f"   ❌ Values file not found: {values_file}")
            
    except Exception as e:
        print(f"   ❌ Error saving configuration: {e}")
    
    # Test chart creation
    if health.get('helm_available'):
        print(f"\n📊 Testing chart creation...")
        try:
            chart_result = await helm_service.create_helm_chart(app_name)
            print(f"   {'✅' if chart_result else '❌'} Chart creation: {chart_result}")
            
            chart_dir = helm_service.charts_dir / app_name
            if chart_dir.exists():
                print(f"   📁 Chart directory: {chart_dir}")
                chart_files = list(chart_dir.rglob("*"))
                print(f"   📄 Chart files count: {len(chart_files)}")
            
        except Exception as e:
            print(f"   ❌ Error creating chart: {e}")
    
    print("\n🎉 Test completed!")

if __name__ == "__main__":
    asyncio.run(test_fixed_helm_service())
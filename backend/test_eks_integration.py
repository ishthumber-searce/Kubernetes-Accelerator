#!/usr/bin/env python3
"""
EKS Integration Test Suite
Comprehensive testing of EKS pipeline without creating AWS resources
"""
import asyncio
import json
import sys
import requests
from pathlib import Path

BASE_URL = "http://localhost:8000/api"

def test_api_request(method: str, endpoint: str, data: dict = None, expected_status: int = 200) -> dict:
    """Make API request and validate response"""
    url = f"{BASE_URL}{endpoint}"
    
    try:
        if method.upper() == "GET":
            response = requests.get(url, timeout=10)
        elif method.upper() == "POST":
            response = requests.post(url, json=data, timeout=10)
        else:
            raise ValueError(f"Unsupported method: {method}")
        
        print(f"  📡 {method} {endpoint} -> {response.status_code}")
        
        if response.status_code != expected_status:
            print(f"  ❌ Expected status {expected_status}, got {response.status_code}")
            if response.text:
                print(f"  📄 Response: {response.text[:200]}...")
            return {"success": False, "status_code": response.status_code}
        
        try:
            result = response.json()
            print(f"  ✅ Success")
            return {"success": True, "data": result, "status_code": response.status_code}
        except json.JSONDecodeError:
            print(f"  ✅ Success (non-JSON response)")
            return {"success": True, "data": response.text, "status_code": response.status_code}
            
    except requests.exceptions.RequestException as e:
        print(f"  ❌ Request failed: {e}")
        return {"success": False, "error": str(e)}

def run_test_suite():
    """Run comprehensive EKS API test suite"""
    print("🚀 Starting EKS Integration Test Suite")
    print("=" * 60)
    
    tests_passed = 0
    tests_failed = 0
    
    # Test 1: Health Check
    print("\n🔍 Test 1: EKS Health Check")
    result = test_api_request("GET", "/eks/health")
    if result["success"]:
        tests_passed += 1
        health_data = result["data"]
        print(f"  📊 Status: {health_data.get('status', 'unknown')}")
        checks = health_data.get('checks', {})
        for tool, available in checks.items():
            status = "✅" if available else "❌"
            print(f"    {status} {tool}: {available}")
    else:
        tests_failed += 1
    
    # Test 2: Valid Configuration Validation
    print("\n🔍 Test 2: Valid Configuration Validation")
    valid_config = {
        "cluster_name": "test-validation-cluster",
        "region": "us-west-2",
        "kubernetes_version": "1.28",
        "existing_infrastructure": {
            "vpc_id": "vpc-0123456789abcdef0",
            "subnet_ids": ["subnet-0123456789abcdef0", "subnet-0fedcba9876543210"],
            "security_group_ids": ["sg-0123456789abcdef0"]
        },
        "node_group": {
            "name": "test-nodes",
            "instance_types": ["t3.medium"],
            "desired_size": 2,
            "min_size": 1,
            "max_size": 4,
            "disk_size": 20
        }
    }
    
    result = test_api_request("POST", "/eks/validate-config", valid_config)
    if result["success"]:
        tests_passed += 1
        validation_data = result["data"]
        print(f"  📊 Valid: {validation_data.get('valid', False)}")
        print(f"  💰 Cost: {validation_data.get('estimated_cost', 'unknown')}")
    else:
        tests_failed += 1
    
    # Test 3: Invalid Configuration Validation
    print("\n🔍 Test 3: Invalid Configuration Validation")
    invalid_config = {
        "cluster_name": "-invalid-name",
        "region": "us-west-2",
        "existing_infrastructure": {
            "vpc_id": "invalid-vpc",
            "subnet_ids": ["subnet-123"],
            "security_group_ids": ["sg-123"]
        }
    }
    
    result = test_api_request("POST", "/eks/validate-config", invalid_config, expected_status=422)
    if result["success"]:
        tests_passed += 1
        print(f"  ✅ Correctly rejected invalid configuration")
    else:
        tests_failed += 1
    
    # Test 4: Cluster Listing
    print("\n🔍 Test 4: Cluster Listing")
    result = test_api_request("GET", "/eks/clusters")
    if result["success"]:
        tests_passed += 1
        cluster_data = result["data"]
        total_clusters = cluster_data.get('total_clusters', 0)
        print(f"  📊 Total clusters: {total_clusters}")
    else:
        tests_failed += 1
    
    # Test 5: Cluster Status (Non-existent)
    print("\n🔍 Test 5: Non-existent Cluster Status")
    result = test_api_request("GET", "/eks/clusters/non-existent-cluster/status", expected_status=404)
    if result["success"]:
        tests_passed += 1
        print(f"  ✅ Correctly returned 404 for non-existent cluster")
    else:
        tests_failed += 1
    
    # Test 6: Build and Deploy Request Validation (without execution)
    print("\n🔍 Test 6: Build and Deploy Request Structure")
    build_deploy_request = {
        "apps_to_build": ["backend", "sample-app"],
        "eks_config": valid_config,
        "force_recreate_cluster": False
    }
    
    # We won't actually call this endpoint since it would try to build/deploy
    # But we can validate the structure in Python
    try:
        from app.routers.eks import BuildAndDeployRequest
        request_obj = BuildAndDeployRequest(**build_deploy_request)
        tests_passed += 1
        print(f"  ✅ BuildAndDeployRequest validation passed")
        print(f"    📦 Apps: {request_obj.apps_to_build}")
        print(f"    🏗️ Cluster: {request_obj.eks_config.cluster_name}")
        print(f"    🔄 Force recreate: {request_obj.force_recreate_cluster}")
    except Exception as e:
        tests_failed += 1
        print(f"  ❌ BuildAndDeployRequest validation failed: {e}")
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 Test Results Summary")
    print("=" * 60)
    total_tests = tests_passed + tests_failed
    success_rate = (tests_passed / total_tests * 100) if total_tests > 0 else 0
    
    print(f"✅ Tests Passed: {tests_passed}")
    print(f"❌ Tests Failed: {tests_failed}")
    print(f"📈 Success Rate: {success_rate:.1f}%")
    
    if tests_failed == 0:
        print("\n🎉 All EKS Integration Tests Passed!")
        print("✅ EKS API endpoints are functioning correctly")
        print("✅ Request/response validation is working")
        print("✅ Error handling is proper")
        print("✅ Ready for production deployment testing")
        return True
    else:
        print(f"\n💥 {tests_failed} test(s) failed")
        print("❌ Review failed tests before proceeding")
        return False

if __name__ == "__main__":
    # Check if server is running
    try:
        response = requests.get(f"{BASE_URL}/eks/health", timeout=5)
        if response.status_code == 200:
            print("✅ FastAPI server is running")
        else:
            print("❌ Server responded but with unexpected status")
            sys.exit(1)
    except requests.exceptions.RequestException:
        print("❌ FastAPI server is not accessible at http://localhost:8000")
        print("Please start the server with: uvicorn app.main:app --reload --port 8000")
        sys.exit(1)
    
    success = run_test_suite()
    sys.exit(0 if success else 1)
#!/bin/bash
# EKS Integration Test Suite using curl
# Tests all EKS endpoints without creating AWS resources

BASE_URL="http://localhost:8000/api"
TESTS_PASSED=0
TESTS_FAILED=0

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log_test() {
    echo -e "${BLUE}🔍 $1${NC}"
}

log_success() {
    echo -e "  ${GREEN}✅ $1${NC}"
    ((TESTS_PASSED++))
}

log_failure() {
    echo -e "  ${RED}❌ $1${NC}"
    ((TESTS_FAILED++))
}

log_info() {
    echo -e "  ${YELLOW}📊 $1${NC}"
}

# Test function
test_endpoint() {
    local method=$1
    local endpoint=$2
    local data=$3
    local expected_status=${4:-200}
    local test_name=$5
    
    echo "  📡 $method $endpoint"
    
    if [ "$method" = "GET" ]; then
        response=$(curl -s -w "HTTPSTATUS:%{http_code}" "$BASE_URL$endpoint")
    else
        response=$(curl -s -w "HTTPSTATUS:%{http_code}" -X "$method" -H "Content-Type: application/json" -d "$data" "$BASE_URL$endpoint")
    fi
    
    # Extract HTTP status code
    http_code=$(echo "$response" | tr -d '\n' | sed -e 's/.*HTTPSTATUS://')
    # Extract body
    body=$(echo "$response" | sed -e 's/HTTPSTATUS:.*//g')
    
    if [ "$http_code" -eq "$expected_status" ]; then
        log_success "$test_name (Status: $http_code)"
        if [ -n "$body" ] && [ "$body" != "" ]; then
            # Try to pretty print JSON if possible
            echo "$body" | python3 -m json.tool 2>/dev/null | head -5 | sed 's/^/    /' || echo "    Response: ${body:0:100}..."
        fi
        return 0
    else
        log_failure "$test_name (Expected: $expected_status, Got: $http_code)"
        echo "    Response: ${body:0:200}..."
        return 1
    fi
}

echo "🚀 Starting EKS Integration Test Suite"
echo "=============================="

# Check if server is running
log_test "Checking if FastAPI server is running"
if curl -s "$BASE_URL/eks/health" > /dev/null; then
    log_success "Server is accessible"
else
    log_failure "Server is not accessible"
    echo "Please start the server with: uvicorn app.main:app --reload --port 8000"
    exit 1
fi

echo ""
log_test "Test 1: EKS Health Check"
test_endpoint "GET" "/eks/health" "" 200 "Health endpoint accessible"

echo ""
log_test "Test 2: Valid Configuration Validation"
valid_config='{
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
}'
test_endpoint "POST" "/eks/validate-config" "$valid_config" 200 "Valid config validation"

echo ""
log_test "Test 3: Invalid Configuration Validation"
invalid_config='{
  "cluster_name": "-invalid-name",
  "region": "us-west-2",
  "existing_infrastructure": {
    "vpc_id": "invalid-vpc",
    "subnet_ids": ["subnet-123"],
    "security_group_ids": ["sg-123"]
  }
}'
test_endpoint "POST" "/eks/validate-config" "$invalid_config" 422 "Invalid config rejection"

echo ""
log_test "Test 4: Cluster Listing"
test_endpoint "GET" "/eks/clusters" "" 200 "Cluster listing"

echo ""
log_test "Test 5: Non-existent Cluster Status"
test_endpoint "GET" "/eks/clusters/non-existent-cluster/status" "" 404 "Non-existent cluster status"

echo ""
log_test "Test 6: OpenAPI Documentation"
if curl -s -I "$BASE_URL/../docs" | grep "200 OK" > /dev/null; then
    log_success "OpenAPI docs accessible"
else
    log_failure "OpenAPI docs not accessible"
fi

echo ""
log_test "Test 7: API Root Endpoint"
test_endpoint "GET" "/../" "" 200 "Root endpoint"

echo ""
echo "=============================="
echo "📊 Test Results Summary"
echo "=============================="

TOTAL_TESTS=$((TESTS_PASSED + TESTS_FAILED))
if [ $TOTAL_TESTS -gt 0 ]; then
    SUCCESS_RATE=$(( TESTS_PASSED * 100 / TOTAL_TESTS ))
else
    SUCCESS_RATE=0
fi

echo -e "${GREEN}✅ Tests Passed: $TESTS_PASSED${NC}"
echo -e "${RED}❌ Tests Failed: $TESTS_FAILED${NC}"
echo -e "${YELLOW}📈 Success Rate: $SUCCESS_RATE%${NC}"

if [ $TESTS_FAILED -eq 0 ]; then
    echo ""
    echo "🎉 All EKS Integration Tests Passed!"
    echo "✅ EKS API endpoints are functioning correctly"
    echo "✅ Request/response validation is working"  
    echo "✅ Error handling is proper"
    echo "✅ Ready for production deployment testing"
    exit 0
else
    echo ""
    echo "💥 $TESTS_FAILED test(s) failed"
    echo "❌ Review failed tests before proceeding"
    exit 1
fi
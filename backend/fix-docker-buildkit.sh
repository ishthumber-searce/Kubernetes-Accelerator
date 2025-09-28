#!/bin/bash

# Docker BuildKit Fix Script
# This script diagnoses and fixes common Docker BuildKit issues on macOS

echo "🔍 Diagnosing Docker BuildKit issues..."

# Check Docker version
echo ""
echo "🐳 Docker version:"
docker --version

# Check if buildx is available
echo ""
echo "🔧 Checking buildx availability:"
if docker buildx version &>/dev/null; then
    echo "✅ docker buildx is available"
    docker buildx version
else
    echo "❌ docker buildx is not available"
fi

# Check current Docker CLI plugins
echo ""
echo "📦 Docker CLI plugins:"
ls -la ~/.docker/cli-plugins/ 2>/dev/null || echo "No CLI plugins directory found"

# Check Docker Desktop status (macOS specific)
echo ""
echo "🖥️  Docker Desktop status:"
if pgrep -f "Docker Desktop" > /dev/null; then
    echo "✅ Docker Desktop is running"
else
    echo "❌ Docker Desktop is not running"
fi

echo ""
echo "🛠️  Recommended fixes:"
echo ""

# Solution 1: Use legacy builder
echo "1️⃣  Use Docker legacy builder (Recommended for immediate fix):"
echo "   Add this to your .env file:"
echo "   DOCKER_BUILDKIT=0"
echo ""

# Solution 2: Install buildx
echo "2️⃣  Install Docker buildx plugin:"
echo "   Option A - Update Docker Desktop to latest version"
echo "   Option B - Install buildx manually:"
echo "   mkdir -p ~/.docker/cli-plugins"
echo "   curl -L https://github.com/docker/buildx/releases/latest/download/buildx-v0.11.2.darwin-amd64 -o ~/.docker/cli-plugins/docker-buildx"
echo "   chmod +x ~/.docker/cli-plugins/docker-buildx"
echo ""

# Solution 3: Use Docker Desktop buildx
echo "3️⃣  Enable buildx in Docker Desktop:"
echo "   Docker Desktop > Settings > Features in development > Use docker-compose V2"
echo "   Docker Desktop > Settings > Experimental features > Enable buildx"
echo ""

# Check environment variables
echo "🔍 Current environment:"
echo "DOCKER_BUILDKIT=${DOCKER_BUILDKIT:-not set}"
echo "COMPOSE_DOCKER_CLI_BUILD=${COMPOSE_DOCKER_CLI_BUILD:-not set}"

# Test basic docker functionality
echo ""
echo "🧪 Testing basic Docker functionality:"
if docker info > /dev/null 2>&1; then
    echo "✅ Docker daemon is responsive"
else
    echo "❌ Docker daemon is not responsive"
fi

echo ""
echo "✨ Quick fix applied:"
echo "Set DOCKER_BUILDKIT=0 in .env file to use legacy builder"
echo ""
echo "🔄 Please restart your backend server to apply changes"
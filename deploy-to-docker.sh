#!/bin/bash

# Deploy Firewall Dashboard to Docker
# This script transfers files and rebuilds the Docker container

set -e

echo "🔥 Firewall Dashboard - Docker Deployment"
echo "=========================================="
echo ""

# Configuration
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SAMPLE_REQUESTS_DIR="${PROJECT_DIR}/sample_requests"
DOCKER_CONTAINER="firewall_dashboard"

echo "📂 Project directory: ${PROJECT_DIR}"
echo "📁 Sample requests: ${SAMPLE_REQUESTS_DIR}"
echo ""

# Step 1: Check if Docker is running
echo "Step 1: Checking Docker..."
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker Desktop first."
    exit 1
fi

if ! docker info &> /dev/null; then
    echo "❌ Docker is not running. Please start Docker Desktop."
    exit 1
fi

echo "✓ Docker is running"
echo ""

# Step 2: Build or rebuild the Docker image
echo "Step 2: Building Docker image..."
cd "${PROJECT_DIR}"
docker compose build

echo "✓ Docker image built"
echo ""

# Step 3: Create sample_requests directory if it doesn't exist
echo "Step 3: Preparing data directory..."
mkdir -p "${SAMPLE_REQUESTS_DIR}"

# Copy existing Excel files to sample_requests directory
if [ -f "${PROJECT_DIR}"/*.xlsx ]; then
    echo "Copying existing Excel files to sample_requests directory..."
    cp "${PROJECT_DIR}"/*.xlsx "${SAMPLE_REQUESTS_DIR}/" 2>/dev/null || true
fi

echo "✓ Data directory prepared"
echo ""

# Step 4: Start the Docker container
echo "Step 4: Starting Docker container..."
docker compose up -d

echo "✓ Container started"
echo ""

# Step 5: Wait for service to be ready
echo "Step 5: Waiting for service to be ready..."
sleep 5

# Check if service is running
if docker ps | grep -q "${DOCKER_CONTAINER}"; then
    echo "✓ Container is running"
else
    echo "❌ Container failed to start. Check logs with: docker compose logs"
    exit 1
fi

echo ""
echo "=========================================="
echo "🎉 Deployment Complete!"
echo ""
echo "📊 Access the dashboard at: http://localhost:8080"
echo "📁 Upload directory: ${SAMPLE_REQUESTS_DIR}"
echo ""
echo "Useful commands:"
echo "  - View logs: docker compose logs -f"
echo "  - Stop: docker compose down"
echo "  - Restart: docker compose restart"
echo "  - Upload files: Copy .xlsx files to ${SAMPLE_REQUESTS_DIR}"
echo "  - Or use the web interface at http://localhost:8080"
echo ""

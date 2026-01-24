#!/bin/bash
# Build Lambda deployment package using Docker
# Uses Amazon Linux 2 to ensure GLIBC compatibility with Lambda runtime

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "Building Lambda package for Amazon Linux 2 (x86_64)..."

# Clean previous build
rm -rf lambda-package
mkdir -p lambda-package

# Use Amazon Linux 2 with Python 3.11 (same as Lambda runtime)
# Install manylinux2014 compatible wheels (GLIBC 2.17)
docker run --rm --platform linux/amd64 \
  -v "$SCRIPT_DIR":/app \
  -w /app \
  public.ecr.aws/sam/build-python3.11:latest \
  pip install --no-cache-dir \
    --platform manylinux2014_x86_64 \
    --only-binary=:all: \
    -r requirements.txt \
    -t lambda-package/

# Copy source code
cp src/*.py lambda-package/

echo "Lambda package built successfully in: $SCRIPT_DIR/lambda-package"
echo ""
echo "Contents:"
ls -la lambda-package/*.py
echo ""
echo "To deploy, run:"
echo "  cd ../base-infra/cdk"
echo "  npx cdk deploy three-tier-chat-api-dev -c oktaDomain=<domain> -c oktaClientId=<client_id>"

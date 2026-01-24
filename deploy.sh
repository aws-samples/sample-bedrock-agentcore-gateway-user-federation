#!/bin/bash
#
# Three-Tier Chat App - Single Click Deploy Script
# Deploys all infrastructure via CDK and configures Gateway Target via CLI
#
# Usage:
#   ./deploy.sh                          # Uses environment variables
#   ./deploy.sh --okta-domain xxx --okta-client-id yyy
#   ./deploy.sh --env-file .env.deploy
#
# Required Configuration (via env vars, parameters, or env file):
#   OKTA_DOMAIN      - Okta domain (e.g., trial-6385053.okta.com)
#   OKTA_CLIENT_ID   - Okta application client ID
#
# Optional Configuration:
#   AWS_REGION       - AWS region (default: us-east-1)
#   ENVIRONMENT      - Environment name (default: dev)
#

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log_info() { echo -e "${GREEN}[INFO]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

# Default values
AWS_REGION="${AWS_REGION:-us-east-1}"
ENVIRONMENT="${ENVIRONMENT:-dev}"

# Parse command line arguments
while [[ $# -gt 0 ]]; do
  case $1 in
    --okta-domain)
      OKTA_DOMAIN="$2"
      shift 2
      ;;
    --okta-client-id)
      OKTA_CLIENT_ID="$2"
      shift 2
      ;;
    --region)
      AWS_REGION="$2"
      shift 2
      ;;
    --environment)
      ENVIRONMENT="$2"
      shift 2
      ;;
    --env-file)
      if [[ -f "$2" ]]; then
        log_info "Loading configuration from $2"
        source "$2"
      else
        log_error "Environment file not found: $2"
        exit 1
      fi
      shift 2
      ;;
    --skip-lambda-build)
      SKIP_LAMBDA_BUILD=true
      shift
      ;;
    --skip-frontend-build)
      SKIP_FRONTEND_BUILD=true
      shift
      ;;
    --skip-cdk)
      SKIP_CDK=true
      shift
      ;;
    --skip-target)
      SKIP_TARGET=true
      shift
      ;;
    --help)
      echo "Usage: $0 [OPTIONS]"
      echo ""
      echo "Options:"
      echo "  --okta-domain DOMAIN      Okta domain (or set OKTA_DOMAIN env var)"
      echo "  --okta-client-id ID       Okta client ID (or set OKTA_CLIENT_ID env var)"
      echo "  --region REGION           AWS region (default: us-east-1)"
      echo "  --environment ENV         Environment name (default: dev)"
      echo "  --env-file FILE           Load configuration from file"
      echo "  --skip-lambda-build       Skip Secured API Lambda package build"
      echo "  --skip-frontend-build     Skip frontend build (npm run build)"
      echo "  --skip-cdk                Skip CDK deployment"
      echo "  --skip-target             Skip Gateway Target creation"
      echo "  --help                    Show this help message"
      exit 0
      ;;
    *)
      log_error "Unknown option: $1"
      exit 1
      ;;
  esac
done

# Validate required configuration
if [[ -z "$OKTA_DOMAIN" ]]; then
  log_error "OKTA_DOMAIN is required. Set via --okta-domain or OKTA_DOMAIN env var"
  exit 1
fi

if [[ -z "$OKTA_CLIENT_ID" ]]; then
  log_error "OKTA_CLIENT_ID is required. Set via --okta-client-id or OKTA_CLIENT_ID env var"
  exit 1
fi

log_info "=== Three-Tier Chat App Deployment ==="
log_info "Okta Domain: $OKTA_DOMAIN"
log_info "Okta Client ID: $OKTA_CLIENT_ID"
log_info "AWS Region: $AWS_REGION"
log_info "Environment: $ENVIRONMENT"
echo ""

# Step 1: Build Lambda Package (Secured API)
if [[ "$SKIP_LAMBDA_BUILD" != "true" ]]; then
  log_info "Step 1: Building Secured API Lambda package..."
  if [[ -f "$SCRIPT_DIR/api/build-lambda.sh" ]]; then
    "$SCRIPT_DIR/api/build-lambda.sh"
  else
    log_warn "Lambda build script not found, skipping..."
  fi
else
  log_info "Step 1: Skipping Lambda build (--skip-lambda-build)"
fi
echo ""

# Step 2: Build Frontend
if [[ "$SKIP_FRONTEND_BUILD" != "true" ]]; then
  log_info "Step 2: Building frontend..."
  cd "$SCRIPT_DIR/frontend"

  # Install dependencies if needed
  if [[ ! -d "node_modules" ]]; then
    log_info "Installing frontend dependencies..."
    npm install
  fi

  # Build production bundle
  npm run build
  cd "$SCRIPT_DIR"
else
  log_info "Step 2: Skipping frontend build (--skip-frontend-build)"
fi
echo ""

# Step 3: Deploy CDK Stacks
if [[ "$SKIP_CDK" != "true" ]]; then
  log_info "Step 3: Deploying CDK stacks..."
  cd "$SCRIPT_DIR/base-infra/cdk"

  # Install dependencies if needed
  if [[ ! -d "node_modules" ]]; then
    log_info "Installing CDK dependencies..."
    npm install
  fi

  # Deploy all stacks
  npx cdk deploy --all \
    -c oktaDomain="$OKTA_DOMAIN" \
    -c oktaClientId="$OKTA_CLIENT_ID" \
    --require-approval never

  cd "$SCRIPT_DIR"
else
  log_info "Step 3: Skipping CDK deployment (--skip-cdk)"
fi

# Capture stack outputs
log_info "Retrieving stack outputs..."

API_URL=$(aws cloudformation describe-stacks \
  --stack-name "three-tier-chat-api-$ENVIRONMENT" \
  --region "$AWS_REGION" \
  --query 'Stacks[0].Outputs[?OutputKey==`HttpApiUrl`].OutputValue' \
  --output text 2>/dev/null || echo "")

GATEWAY_ID=$(aws cloudformation describe-stacks \
  --stack-name "three-tier-chat-agentcore-$ENVIRONMENT" \
  --region "$AWS_REGION" \
  --query 'Stacks[0].Outputs[?OutputKey==`GatewayId`].OutputValue' \
  --output text 2>/dev/null || echo "")

GATEWAY_URL=$(aws cloudformation describe-stacks \
  --stack-name "three-tier-chat-agentcore-$ENVIRONMENT" \
  --region "$AWS_REGION" \
  --query 'Stacks[0].Outputs[?OutputKey==`GatewayUrl`].OutputValue' \
  --output text 2>/dev/null || echo "")

GATEWAY_ROLE_ARN=$(aws cloudformation describe-stacks \
  --stack-name "three-tier-chat-agentcore-$ENVIRONMENT" \
  --region "$AWS_REGION" \
  --query 'Stacks[0].Outputs[?OutputKey==`GatewayExecutionRoleArn`].OutputValue' \
  --output text 2>/dev/null || echo "")

BACKEND_URL=$(aws cloudformation describe-stacks \
  --stack-name "three-tier-chat-backend-$ENVIRONMENT" \
  --region "$AWS_REGION" \
  --query 'Stacks[0].Outputs[?OutputKey==`BackendServiceUrl`].OutputValue' \
  --output text 2>/dev/null || echo "")

CLOUDFRONT_URL=$(aws cloudformation describe-stacks \
  --stack-name "three-tier-chat-app-$ENVIRONMENT" \
  --region "$AWS_REGION" \
  --query 'Stacks[0].Outputs[?OutputKey==`CloudFrontUrl`].OutputValue' \
  --output text 2>/dev/null || echo "")

echo ""

# Step 4: Create/Update Gateway Target
if [[ "$SKIP_TARGET" != "true" ]]; then
  log_info "Step 4: Configuring Gateway Target..."

  if [[ -z "$GATEWAY_ID" || -z "$API_URL" ]]; then
    log_error "Missing Gateway ID or API URL. CDK deployment may have failed."
    exit 1
  fi

  # Remove trailing slash from API URL
  API_URL="${API_URL%/}"

  # Check if target exists
  EXISTING_TARGET=$(agentcore gateway list-mcp-gateway-targets \
    --id "$GATEWAY_ID" \
    --region "$AWS_REGION" 2>&1 | grep -o '"targetId": "[^"]*"' | head -1 | cut -d'"' -f4 || echo "")

  if [[ -n "$EXISTING_TARGET" ]]; then
    log_info "Deleting existing target: $EXISTING_TARGET"
    agentcore gateway delete-mcp-gateway-target \
      --id "$GATEWAY_ID" \
      --target-id "$EXISTING_TARGET" \
      --region "$AWS_REGION" || true
    sleep 5
  fi

  # Prepare OpenAPI schema with server URL
  SCHEMA_FILE="$SCRIPT_DIR/base-infra/cdk/lib/schemas/user-profile-openapi.json"
  if [[ ! -f "$SCHEMA_FILE" ]]; then
    log_error "OpenAPI schema not found: $SCHEMA_FILE"
    exit 1
  fi

  SCHEMA_WITH_SERVER=$(cat "$SCHEMA_FILE" | jq -c ". + {servers: [{url: \"$API_URL\"}]}")
  SCHEMA_STRING=$(echo "$SCHEMA_WITH_SERVER" | jq -R -s .)

  # Get Gateway ARN
  GATEWAY_ARN="arn:aws:bedrock-agentcore:$AWS_REGION:$(aws sts get-caller-identity --query Account --output text):gateway/$GATEWAY_ID"

  log_info "Creating Gateway Target..."
  log_info "  Gateway: $GATEWAY_ID"
  log_info "  API URL: $API_URL"

  agentcore gateway create-mcp-gateway-target \
    --gateway-arn "$GATEWAY_ARN" \
    --gateway-url "$GATEWAY_URL" \
    --role-arn "$GATEWAY_ROLE_ARN" \
    --name "UserProfileAPI" \
    --target-type "openApiSchema" \
    --target-payload "{\"inlinePayload\": $SCHEMA_STRING}" \
    --credentials '{"api_key": "dummy-value", "credential_location": "HEADER", "credential_parameter_name": "X-Dummy-Key"}' \
    --region "$AWS_REGION"

  log_info "Gateway Target created successfully!"
else
  log_info "Step 4: Skipping Gateway Target creation (--skip-target)"
fi
echo ""

# Summary
log_info "=== Deployment Complete ==="
echo ""
echo "Stack Outputs:"
echo "  CloudFront URL:     $CLOUDFRONT_URL"
echo "  Backend URL:        $BACKEND_URL"
echo "  Secured API URL:    $API_URL"
echo "  AgentCore Gateway:  $GATEWAY_ID"
echo ""
echo "Application is now deployed and accessible at:"
echo "  $CLOUDFRONT_URL"
echo ""
echo "For local development:"
echo "  1. Copy frontend/.env.example to frontend/.env"
echo "  2. Copy backend/.env.example to backend/.env"
echo "  3. Update with local URLs (localhost:3000, localhost:5002)"

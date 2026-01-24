# Utility Scripts

Helper scripts for testing.

> **Note:** Deployment is handled by `deploy.sh` in the project root or CDK directly. Gateway Target is created via `agentcore` CLI.

## Scripts

### test-agent.py

Tests the AgentCore agent with JWT authentication.

**Required environment variables:**

| Variable | Description |
|----------|-------------|
| `AGENT_ARN` | AgentCore Runtime ARN (from CDK outputs) |
| `AWS_REGION` | AWS region (default: us-east-1) |

```bash
# Set required environment variable
export AGENT_ARN=$(aws cloudformation describe-stacks \
  --stack-name three-tier-chat-agentcore-dev \
  --query 'Stacks[0].Outputs[?OutputKey==`RuntimeArn`].OutputValue' \
  --output text)

# Run test
python test-agent.py <JWT_TOKEN>
```

**How to get JWT token:**
1. Start frontend: `cd frontend && npm install && npm start`
2. Login at http://localhost:3000
3. Open browser console (F12)
4. Run: `await window.oktaAuth.getIdToken()`
5. Copy the token

## Prerequisites

- Python 3.11+
- AWS CLI configured (`aws configure`)
- boto3 installed (`pip install boto3`)
- Valid Okta JWT token (for testing)

## Deployment

All infrastructure deployment is handled by CDK:

```bash
cd ../cdk

# Set required environment variables
export OKTA_DOMAIN=your-domain.okta.com
export OKTA_CLIENT_ID=your-client-id

# Deploy all stacks
cdk deploy --all

# Or deploy individually
cdk deploy three-tier-chat-api-dev
cdk deploy three-tier-chat-agentcore-dev
cdk deploy three-tier-chat-app-dev
```

## Related Documentation

- [CDK README](../cdk/README.md) - Infrastructure deployment
- [Deployment Guide](../../docs/DEPLOYMENT.md) - Full deployment instructions
- [AgentCore README](../../agentcore/README.md) - Agent documentation

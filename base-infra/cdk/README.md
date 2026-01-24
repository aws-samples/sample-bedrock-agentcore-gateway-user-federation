# Three-Tier Chat App CDK Deployment

This CDK project deploys the infrastructure for a Three-Tier Chat App with AgentCore Gateway and Okta User Federation.

## Architecture

```mermaid
flowchart TB
    subgraph Stack1["Stack 1: API Infrastructure"]
        API_Lambda[Secured API Lambda]
        API_GW[HTTP API Gateway]
        JWT[JWT Authorizer - Okta]
        CW1[CloudWatch Logs]
        XR1[X-Ray Tracing]
    end

    subgraph Stack2["Stack 2: AgentCore Infrastructure"]
        Interceptor[Gateway Interceptor Lambda]
        GW_Role[AgentCore Gateway Role]
        Setup[Gateway Setup Script]
        CW2[CloudWatch Logs]
        XR2[X-Ray Tracing]
    end

    subgraph Stack3["Stack 3: Application"]
        S3[S3 Bucket - Frontend]
        CF[CloudFront Distribution]
        Deploy[Frontend Deployment]
    end

    Stack2 -->|exports API URL| Stack1
    Stack1 -->|exports API URL| Stack3
```

## File Structure

```
base-infra/cdk/
├── bin/
│   └── app.ts                              # Main entry point
├── lib/
│   ├── config/
│   │   └── app-config.ts                   # Configuration interface & loader
│   ├── constructs/
│   │   ├── secured-api-lambda.ts           # Secured API Lambda construct
│   │   ├── interceptor-lambda.ts           # Interceptor Lambda construct
│   │   ├── jwt-http-api.ts                 # HTTP API with JWT construct
│   │   └── static-website.ts               # S3 + CloudFront construct
│   └── stacks/
│       ├── api-infrastructure-stack.ts     # Stack 1
│       ├── agentcore-infrastructure-stack.ts # Stack 2
│       └── application-stack.ts            # Stack 3
├── lambda/
│   └── interceptor/
│       └── index.py                        # Interceptor code
├── cdk.json
├── package.json
├── tsconfig.json
└── README.md
```

## Features

- **X-Ray Tracing**: Enabled on all Lambda functions
- **CloudWatch Logs**: Dedicated log groups with 2-week retention
- **JWT Authentication**: Okta-based validation at Gateway and API Gateway
- **Gateway Interceptor**: Extracts user JWT and forwards to downstream APIs
- **Static Website Hosting**: S3 + CloudFront for frontend

## Prerequisites

1. AWS CLI configured with credentials
2. Node.js 18+ and npm
3. AWS CDK CLI: `npm install -g aws-cdk`
4. Python 3.11+ for AgentCore setup script
5. Okta Application configured

## Configuration Parameters

| Parameter | Context Key | Env Variable | Required | Description |
|-----------|-------------|--------------|----------|-------------|
| App Name | `appName` | `APP_NAME` | No (default: `three-tier-chat`) | Prefix for all resources |
| Environment | `environment` | `ENVIRONMENT` | No (default: `dev`) | dev/staging/prod |
| Okta Domain | `oktaDomain` | `OKTA_DOMAIN` | **Yes** | e.g., `trial-6385053.okta.com` |
| Okta Client ID | `oktaClientId` | `OKTA_CLIENT_ID` | **Yes** | Okta app client ID |
| Okta Issuer | `oktaIssuer` | `OKTA_ISSUER` | No (derived) | OAuth issuer URL |
| Allowed Origins | `allowedOrigins` | `ALLOWED_ORIGINS` | No (default: localhost) | CORS origins |

## Deployment

### Step 1: Install Dependencies

```bash
cd base-infra/cdk
npm install
```

### Step 2: Set Configuration

```bash
export OKTA_DOMAIN=your-domain.okta.com
export OKTA_CLIENT_ID=your-client-id
export CDK_DEFAULT_ACCOUNT=your-aws-account-id
export CDK_DEFAULT_REGION=us-east-1
```

### Step 3: Deploy All Stacks

```bash
cdk synth   # Validate templates
cdk deploy --all  # Deploy all stacks
```

Or deploy individually:

```bash
cdk deploy three-tier-chat-api-dev
cdk deploy three-tier-chat-agentcore-dev
cdk deploy three-tier-chat-app-dev
```

### Step 4: Setup AgentCore Gateway

```bash
python ../scripts/setup-agentcore-gateway.py \
  --gateway-name three-tier-chat-gateway \
  --okta-issuer https://$OKTA_DOMAIN/oauth2/default \
  --okta-client-id $OKTA_CLIENT_ID \
  --interceptor-lambda-arn <from-stack-output> \
  --api-url <from-stack-output> \
  --role-arn <from-stack-output> \
  --region us-east-1
```

## Verification

### Stack 1 Health Check

```bash
curl -s $(aws cloudformation describe-stacks --stack-name three-tier-chat-api-dev \
  --query "Stacks[0].Outputs[?contains(OutputKey,'HttpApiUrl')].OutputValue" --output text)api/health
```

### Stack 2 Interceptor Verification

```bash
aws lambda get-function --function-name three-tier-chat-gateway-interceptor
```

### Stack 3 Frontend Verification

```bash
curl -I $(aws cloudformation describe-stacks --stack-name three-tier-chat-app-dev \
  --query "Stacks[0].Outputs[?contains(OutputKey,'CloudFrontUrl')].OutputValue" --output text)
```

## Viewing Logs

```bash
# Interceptor Lambda
aws logs tail /aws/lambda/three-tier-chat-gateway-interceptor --follow

# Secured API Lambda
aws logs tail /aws/lambda/three-tier-chat-secured-api --follow

# API Gateway
aws logs tail /aws/apigateway/three-tier-chat-api --follow
```

## Clean Up

```bash
cdk destroy --all
```

## Useful CDK Commands

* `npm run build`   compile typescript to js
* `npm run watch`   watch for changes and compile
* `npx cdk deploy`  deploy this stack
* `npx cdk diff`    compare deployed stack with current state
* `npx cdk synth`   emits the synthesized CloudFormation template

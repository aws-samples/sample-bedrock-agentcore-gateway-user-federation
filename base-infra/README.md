# Base Infrastructure

**Purpose**: Infrastructure code and deployment automation
**Technology**: AWS CDK (TypeScript)
**Components**: CDK stacks, utility scripts

---

## Overview

This directory contains infrastructure as code for deploying the three-tier chat application to AWS:

- **CDK**: Infrastructure definitions for all AWS resources
- **Scripts**: Utility scripts for AgentCore Gateway setup and testing

---

## Directory Structure

```
base-infra/
├── cdk/                       # AWS CDK infrastructure
│   ├── bin/                   # CDK app entry point
│   ├── lib/
│   │   ├── config/            # Configuration loader
│   │   ├── constructs/        # Reusable CDK constructs
│   │   └── stacks/            # Stack definitions
│   ├── lambda/                # Lambda function code
│   ├── package.json           # CDK dependencies
│   └── cdk.json               # CDK configuration
│
├── scripts/                   # Utility scripts
│   ├── setup-agentcore-gateway.py  # Gateway setup after CDK deploy
│   ├── test-agent.py          # Test agent invocation
│   └── README.md              # Scripts documentation
│
└── README.md                  # This file
```

---

## Architecture

```mermaid
flowchart TB
    subgraph Stack1["Stack 1: API Infrastructure"]
        Lambda1[Secured API Lambda]
        APIGW[HTTP API Gateway]
        JWT[JWT Authorizer]
    end

    subgraph Stack2["Stack 2: AgentCore Infrastructure"]
        Lambda2[Interceptor Lambda]
        Role[Gateway Execution Role]
    end

    subgraph Stack3["Stack 3: Application"]
        S3[S3 Bucket]
        CF[CloudFront]
    end

    Stack2 -->|exports API URL| Stack1
    Stack1 -->|exports API URL| Stack3
```

---

## Deployment

All infrastructure is deployed using AWS CDK:

```bash
cd cdk

# Install dependencies
npm install

# Set required environment variables
export OKTA_DOMAIN=your-domain.okta.com
export OKTA_CLIENT_ID=your-client-id

# Bootstrap CDK (first time only)
cdk bootstrap aws://ACCOUNT_ID/REGION

# Deploy all stacks
cdk deploy --all
```

### Post-Deployment

After CDK deployment, set up the AgentCore Gateway:

```bash
cd scripts
python setup-agentcore-gateway.py \
  --gateway-name three-tier-chat-gateway \
  --okta-issuer https://$OKTA_DOMAIN/oauth2/default \
  --okta-client-id $OKTA_CLIENT_ID \
  --interceptor-lambda-arn <from-cdk-output> \
  --api-url <from-cdk-output> \
  --role-arn <from-cdk-output> \
  --region us-east-1
```

---

## CDK Stacks

| Stack | Resources |
|-------|-----------|
| **API Infrastructure** | Secured API Lambda, HTTP API Gateway, JWT Authorizer |
| **AgentCore Infrastructure** | Interceptor Lambda, Gateway Execution Role |
| **Application** | S3 Bucket, CloudFront Distribution |

---

## Useful Commands

```bash
cdk synth       # Synthesize CloudFormation template
cdk diff        # Show differences with deployed stack
cdk deploy      # Deploy stack
cdk destroy     # Destroy stack
cdk list        # List all stacks
```

---

## Related Documentation

- [CDK README](cdk/README.md) - Detailed CDK deployment instructions
- [Scripts README](scripts/README.md) - Utility scripts documentation
- [Deployment Guide](../docs/DEPLOYMENT.md) - Full deployment guide

---

*Part of the Three-Tier Chat Application monorepo*

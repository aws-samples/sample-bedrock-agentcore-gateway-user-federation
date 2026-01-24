---
layout: default
title: Home
nav_order: 1
description: "Expose OAuth 2.0-secured APIs as MCP tools for AI agents while preserving user authentication context"
permalink: /
---

# Amazon Bedrock AgentCore Gateway User Federation

This sample demonstrates how to expose existing OAuth 2.0-secured APIs as MCP (Model Context Protocol) tools for AI agents while preserving user authentication context using Amazon Bedrock AgentCore Gateway Interceptors.

## Key Features

- **USER_FEDERATION pattern** - JWT propagation through the entire request chain
- **Three-layer JWT validation** - Runtime, Gateway, and API Gateway
- **Gateway Interceptor** - Authorization header injection to downstream APIs
- **CUSTOM_JWT authorizer** - Works with any OIDC provider (Okta, Auth0, Azure AD, Amazon Cognito)

## Documentation

| Guide | Description |
|-------|-------------|
| [Architecture](ARCHITECTURE.md) | System architecture and component overview |
| [Setup](SETUP.md) | Local development setup guide |
| [Deployment](DEPLOYMENT.md) | AWS deployment instructions |
| [Security](SECURITY.md) | Security considerations and best practices |

## Quick Start

```bash
git clone https://github.com/aws-samples/sample-bedrock-agentcore-gateway-user-federation.git
cd sample-bedrock-agentcore-gateway-user-federation
./deploy.sh
```

See the [Setup Guide](SETUP.md) for detailed instructions.

## Architecture Overview

The solution uses Amazon Bedrock AgentCore Gateway with a custom Interceptor Lambda to bridge the gap between AI agent tool calls and your OAuth-protected APIs. The Gateway validates incoming JWTs but doesn't automatically forward them to downstream targets. The Interceptor Lambda handles this critical step.

### Components

| Component | Purpose |
|-----------|---------|
| Amazon CloudFront | Hosts frontend and routes API requests |
| AWS App Runner | Backend service that invokes AgentCore |
| Amazon Bedrock AgentCore Runtime | Hosts and executes the AI agent |
| Amazon Bedrock AgentCore Gateway | MCP server exposing APIs as tools |
| Interceptor Lambda | Extracts JWT and injects into outbound requests |
| Amazon API Gateway | HTTP API with JWT authorizer |

## Security

This project implements defense-in-depth security with JWT validation at multiple layers. See the [Security Guide](SECURITY.md) for details.

## License

This library is licensed under the MIT-0 License. See the [LICENSE](https://github.com/aws-samples/sample-bedrock-agentcore-gateway-user-federation/blob/main/LICENSE) file.

## Contributing

See [CONTRIBUTING](https://github.com/aws-samples/sample-bedrock-agentcore-gateway-user-federation/blob/main/CONTRIBUTING.md) for information on how to contribute to this project.

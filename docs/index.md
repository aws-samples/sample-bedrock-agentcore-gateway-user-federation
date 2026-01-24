---
layout: default
title: Home
---

# Amazon Bedrock AgentCore Gateway User Federation

This sample demonstrates how to expose existing OAuth 2.0-secured APIs as MCP (Model Context Protocol) tools for AI agents while preserving user authentication context using Amazon Bedrock AgentCore Gateway Interceptors.

## Key Features

- **USER_FEDERATION pattern** for JWT propagation through the entire request chain
- **Three-layer JWT validation** at Runtime, Gateway, and API Gateway
- **Gateway Interceptor** for Authorization header injection
- **CUSTOM_JWT authorizer** configuration for OIDC providers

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

## Architecture Overview

The solution uses Amazon Bedrock AgentCore Gateway with a custom Interceptor Lambda to bridge the gap between AI agent tool calls and your OAuth-protected APIs.

![Architecture](https://raw.githubusercontent.com/aws-samples/sample-bedrock-agentcore-gateway-user-federation/main/docs/architecture-diagram.png)

## License

This library is licensed under the MIT-0 License. See the [LICENSE](https://github.com/aws-samples/sample-bedrock-agentcore-gateway-user-federation/blob/main/LICENSE) file.

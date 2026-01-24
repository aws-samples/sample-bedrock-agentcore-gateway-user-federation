# AgentCore Agent Layer

**Layer**: AI Agent
**Technology**: AWS Bedrock AgentCore
**Purpose**: AI-powered conversational agent with USER_FEDERATION

---

## Overview

The AgentCore agent provides AI-powered chat capabilities with access to user-specific data through JWT federation.

**Key Feature**: USER_FEDERATION allows the agent to call secured APIs using the user's original authentication context.

---

## Directory Structure

```
agentcore/
├── agents/
│   └── userassistant/
│       ├── src/
│       │   ├── main.py            # Agent entrypoint with ADOT tracing
│       │   ├── mcp_client/        # MCP client for Gateway connection
│       │   └── model/             # Bedrock model configuration
│       ├── test/                  # Unit tests
│       ├── Dockerfile             # Container with OpenTelemetry
│       ├── pyproject.toml         # Python dependencies
│       └── .bedrock_agentcore.yaml # CLI configuration
└── README.md
```

---

## Agent Capabilities

The AgentCore agent can:
- Answer questions about user's profile data
- Retrieve conversation history
- Access food preferences
- Provide context-aware responses

### Sample Queries

```
User: "What's my date of birth?"
Agent: "Your date of birth is March 22, 1992."

User: "What are my food preferences?"
Agent: "For winter, you prefer Hot Soup, Warm Stews, and Hot Chocolate."

User: "What conversations have I had recently?"
Agent: "You had 3 recent conversations about Product Research, Budget Planning, and Team Coordination."
```

---

## USER_FEDERATION with AgentCore Gateway

### Architecture

```mermaid
sequenceDiagram
    participant User
    participant Okta
    participant Backend
    participant Runtime as AgentCore Runtime
    participant Agent
    participant Gateway as AgentCore Gateway
    participant API as Secured API

    User->>Okta: Login
    Okta->>User: JWT Token

    User->>Backend: Send message + JWT
    Backend->>Runtime: Invoke (JWT forwarded)
    Runtime->>Runtime: Validate JWT
    Runtime->>Agent: Invoke with JWT context

    Agent->>Gateway: MCP Tool Call + JWT
    Gateway->>Gateway: Validate JWT (CUSTOM_JWT)
    Gateway->>API: HTTP Request + Federated JWT
    API->>API: Validate JWT
    API->>Gateway: User Data
    Gateway->>Agent: Tool Result
    Agent->>Runtime: Response
    Runtime->>Backend: Agent Response
    Backend->>User: Display Message
```

### Gateway Layers

**AgentCore Gateway (AWS Managed)**:
- AWS-managed MCP Gateway service
- Validates JWT using CUSTOM_JWT authorizer
- Federates user credentials to Lambda targets
- Configured via CDK in `base-infra/cdk/lib/stacks/agentcore-infrastructure-stack.ts`

**API Gateway (AWS)**:
- AWS managed HTTP API
- Routes requests to Secured API Lambda
- JWT validation via Okta

### Benefits

1. **Security**: Agent uses user's own credentials
2. **Authorization**: API enforces same access controls
3. **Audit**: Actions logged under user's identity
4. **Simplicity**: No separate agent authentication

---

## Configuration

### Required Environment Variables

The agent requires the following environment variables:

| Variable | Required | Description |
|----------|----------|-------------|
| `GATEWAY_URL` | **Yes** | AgentCore Gateway MCP endpoint URL |

Example:
```bash
export GATEWAY_URL=https://your-gateway-id.gateway.bedrock-agentcore.us-east-1.amazonaws.com/mcp
```

The `GATEWAY_URL` is output by the CDK deployment:
```bash
# Get from CDK outputs
aws cloudformation describe-stacks \
  --stack-name three-tier-chat-agentcore-dev \
  --query 'Stacks[0].Outputs[?OutputKey==`GatewayUrl`].OutputValue' \
  --output text
```

### Agent Configuration (.bedrock_agentcore.yaml)

```yaml
name: userassistant
runtime: strands
model: anthropic.claude-sonnet-4-5-20250929-v1:0

# USER_FEDERATION enabled
federation:
  type: USER_FEDERATION
  oauth_provider: okta

# Tools/APIs the agent can call
tools:
  - name: secured_api
    endpoint: https://api-gateway-url/api/user/complete
    authentication: federated_jwt
```

### Backend Configuration

```bash
# backend/.env
AGENTCORE_AGENT_ARN=arn:aws:bedrock-agentcore:region:account:runtime/agent-id
AGENTCORE_REGION=us-east-1
```

---

## Deployment

### Using AgentCore CLI

```bash
cd agents/userassistant

# Deploy agent
agentcore deploy

# Get agent ARN
agentcore info

# Test agent
agentcore invoke --message "Hello"
```

### Using CDK

```bash
cd ../base-infra/cdk

# Deploy AgentCore stack
cdk deploy AgentCoreStack
```

---

## Testing Locally

### Test Agent Invocation

```bash
# Get JWT token from Okta (use browser login flow)
JWT_TOKEN="your_jwt_token_here"

# Invoke agent via backend
curl -X POST http://localhost:5002/api/agent/invoke \
  -H "Authorization: Bearer ${JWT_TOKEN}" \
  -H "X-ID-Token: ${JWT_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What is my date of birth?",
    "session_id": "test-session-123"
  }'
```

---

## Agent Implementation

### Prompt Engineering

The agent is configured with system prompts to:
- Understand user context
- Call secured API when needed
- Format responses clearly
- Handle errors gracefully

### Tools Configuration

The agent has access to:
- **Secured API**: User profile, conversations, preferences
- **Session Management**: Maintains conversation context

### Response Format

```json
{
  "response": "Your date of birth is March 22, 1992.",
  "session_id": "session-user-uuid",
  "metadata": {
    "user_email": "user@example.com",
    "agent_id": "userassistant_Agent-xxx"
  }
}
```

---

## Monitoring

### CloudWatch Logs

Agent invocations logged to CloudWatch:

```bash
# View logs
aws logs tail /aws/bedrock-agentcore/agent-id --follow
```

### Metrics

Monitor:
- Invocation count
- Response latency
- Error rate
- API call success rate

---

## Troubleshooting

### Agent Not Responding

- Check agent ARN in backend/.env
- Verify USER_FEDERATION is enabled
- Check CloudWatch logs for errors

### JWT Validation Fails

- Ensure JWT is valid (not expired)
- Verify Okta issuer configuration
- Check Secured API accepts federated JWT

### API Calls Failing

- Verify agent has permission to call API
- Check API endpoint URL is correct
- Ensure API is deployed and healthy

---

## Limitations

### POC Limitations

- Single agent instance
- Mock data only
- Basic conversation tracking
- No persistent memory

### Production Considerations

- Scale agent for multiple users
- Add real database
- Implement conversation persistence
- Add advanced tools/capabilities
- Set up monitoring and alerts

---

## Security

### JWT Federation

- JWT signature verified by secured API
- Token expiration enforced
- User identity preserved through chain
- No shared credentials needed

### API Access

- Agent only accesses allowed endpoints
- User's access controls apply
- All actions audited under user identity

---

## Future Enhancements

- [ ] Add more tools (calendar, email, etc.)
- [ ] Implement long-term memory
- [ ] Add multi-turn conversation tracking
- [ ] Integrate with more data sources
- [ ] Add streaming responses
- [ ] Implement function calling

---

## Related Documentation

- [Architecture Overview](../docs/ARCHITECTURE.md)
- [Deployment Guide](../docs/DEPLOYMENT.md)
- [Backend README](../backend/README.md)
- [API README](../api/README.md)

---

*Part of the Three-Tier Chat Application monorepo*

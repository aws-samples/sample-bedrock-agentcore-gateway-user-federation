# Amazon Bedrock AgentCore Gateway User Federation

[![GitHub](https://img.shields.io/badge/github-aws--samples-blue.svg?style=flat&logo=github)](https://github.com/aws-samples/sample-bedrock-agentcore-gateway-user-federation)
[![License](https://img.shields.io/badge/license-MIT--0-brightgreen)](LICENSE)
[![Documentation](https://img.shields.io/badge/docs-GitHub%20Pages-blue)](https://aws-samples.github.io/sample-bedrock-agentcore-gateway-user-federation/)

[![AWS](https://img.shields.io/badge/AWS-Bedrock%20AgentCore-orange?logo=amazon-aws)](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is.html)
[![Strands Agents](https://img.shields.io/badge/Strands-Agents-purple)](https://github.com/strands-agents/strands-agents)
[![MCP](https://img.shields.io/badge/MCP-Model%20Context%20Protocol-green)](https://modelcontextprotocol.io/)
[![JWT](https://img.shields.io/badge/JWT-black?logo=JSON%20web%20tokens)](https://jwt.io/)
[![Claude](https://img.shields.io/badge/Claude-D97757?logo=claude&logoColor=white)](https://www.anthropic.com/claude)

[![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python&logoColor=white)](https://www.python.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-AWS%20CDK-blue?logo=typescript&logoColor=white)](https://aws.amazon.com/cdk/)
[![React](https://img.shields.io/badge/React-Frontend-61DAFB?logo=react&logoColor=black)](https://react.dev/)

Expose OAuth 2.0-secured APIs as MCP tools for AI agents while preserving user authentication context using Amazon Bedrock AgentCore Gateway Interceptors.

## Key Features

- **USER_FEDERATION pattern** - JWT propagation through the entire request chain
- **Three-layer JWT validation** - Runtime, Gateway, and API Gateway
- **Gateway Interceptor** - Authorization header injection to downstream APIs
- **CUSTOM_JWT authorizer** - Works with any OIDC provider (Okta, Auth0, Azure AD, Amazon Cognito)

---

## Quick Start

```bash
# 1. Clone repository
git clone https://github.com/aws-samples/sample-bedrock-agentcore-gateway-user-federation.git
cd sample-bedrock-agentcore-gateway-user-federation

# 2. Configure environment (see docs/SETUP.md)
cp frontend/.env.example frontend/.env
cp backend/.env.example backend/.env
cp api/.env.example api/.env

# 3. Start services (3 terminals)

# Terminal 1 - Frontend
cd frontend && npm install && npm start

# Terminal 2 - Backend
cd backend && python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && python src/app.py

# Terminal 3 - API
cd api && python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && python src/api.py
```

**Access**: http://localhost:3000

---

## Project Structure

```
three-tier-chat-app/
├── docs/                   # Project documentation
│   ├── README.md           # Architecture overview
│   ├── SETUP.md            # Setup guide
│   ├── DEPLOYMENT.md       # AWS deployment
│   ├── ARCHITECTURE.md     # Detailed architecture & diagrams
│   └── SECURITY.md         # Security guidelines
│
├── frontend/               # React application (Port 3000)
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── App.js          # Main app
│   │   └── index.js        # Entry point
│   ├── package.json
│   └── .env.example
│
├── backend/                # Backend proxy (Port 5002)
│   ├── src/
│   │   └── app.py          # Flask application
│   ├── requirements.txt
│   └── .env.example
│
├── api/                    # Secured API (Port 5001)
│   ├── src/
│   │   ├── api.py          # Flask application
│   │   └── user_database.py # Mock database
│   ├── requirements.txt
│   └── .env.example
│
├── agentcore/              # AgentCore agent
│   ├── agents/
│   │   └── userassistant/  # User assistant agent
│   └── README.md
│
├── base-infra/             # Infrastructure
│   ├── cdk/                # AWS CDK stacks
│   ├── scripts/            # Utility scripts
│   └── README.md
│
└── README.md               # This file
```

---

## Architecture

```mermaid
flowchart LR
    User([User]) --> Frontend[Frontend<br/>React + Okta]
    Frontend -->|JWT| Backend[Backend<br/>Flask]
    Backend --> API[Secured API<br/>Lambda]
    Backend --> Agent[AgentCore<br/>AI Agent]
    Agent -.->|Federated JWT| API
```

**Data Flow:** `User → Frontend → Backend → API / AgentCore → Response`

See **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)** for detailed sequence diagrams, security headers, and tracing.

---

## Features

### Authentication & Security
- Okta SSO with Authorization Code + PKCE flow
- JWT signature verification at each layer
- CORS restricted to specific origins
- Security headers (HSTS, CSP, etc.)
- No secrets in code (.env files gitignored)

### User Experience
- Modern React UI with responsive design
- AI-powered chat with AgentCore
- User profile display
- API flow comparison demo

### AI Capabilities
- Context-aware responses using Claude
- USER_FEDERATION (agent uses user's JWT)
- Access to user-specific data
- Session management

### POC Features
- Mock database (no infrastructure setup required)
- Debug mode enabled
- Detailed error messages for development

---

## Documentation

| Document | Description |
|----------|-------------|
| [docs/SETUP.md](docs/SETUP.md) | Getting started guide |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | AWS deployment instructions |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Detailed architecture diagrams |
| [docs/SECURITY.md](docs/SECURITY.md) | Security guidelines |

### Component Documentation

- [frontend/README.md](frontend/README.md) - React application
- [backend/README.md](backend/README.md) - Backend proxy service
- [api/README.md](api/README.md) - Secured API layer
- [agentcore/README.md](agentcore/README.md) - AgentCore agent
- [base-infra/README.md](base-infra/README.md) - Infrastructure

---

## Technology Stack

| Layer | Technologies |
|-------|-------------|
| **Frontend** | React 18, Okta React SDK, Axios, React Router |
| **Backend** | Python 3.11, Flask 3.0, PyJWT 2.8 |
| **API** | Python 3.11, Flask (Lambda-ready), Mock DB |
| **Infrastructure** | AWS CDK, Lambda, S3, CloudFront, API Gateway |
| **AI** | AWS Bedrock AgentCore, Claude |

---

## Development

### Prerequisites
- Node.js 18+
- Python 3.10+
- Okta account
- AWS account (for AgentCore)

### Local Development

Each service runs independently:

```bash
# Frontend (http://localhost:3000)
cd frontend && npm install && npm start

# Backend (http://localhost:5002)
cd backend && pip install -r requirements.txt && python src/app.py

# API (http://localhost:5001)
cd api && pip install -r requirements.txt && python src/api.py
```

---

## Deployment

### AWS Deployment

```bash
cd base-infra/cdk

# Install dependencies
npm install

# Bootstrap CDK (first time only)
cdk bootstrap aws://ACCOUNT_ID/REGION

# Deploy all stacks
cdk deploy --all
```

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for detailed instructions.

---

## Security

This is an **educational project** demonstrating cloud-native architecture patterns.

**Implemented:**
- No secrets in git (.env files gitignored)
- JWT signatures verified at each layer
- No sensitive data in console logs
- AWS credentials protected

**Deferred for Production:**
- Rate limiting
- Input validation
- CSRF protection
- Real database

For production deployments, follow security best practices:
- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [AWS Security Best Practices](https://aws.amazon.com/security/security-resources/)
- [Okta Security Best Practices](https://developer.okta.com/docs/concepts/security-best-practices/)

See [docs/SECURITY.md](docs/SECURITY.md) for detailed security guidelines.

---

## Troubleshooting

**Port Already in Use:**
```bash
lsof -ti:3000  # Find process
kill -9 <PID>  # Kill process
```

**Okta Authentication Fails:**
- Verify redirect URIs in Okta dashboard
- Check OKTA_ISSUER includes `/oauth2/default`
- Ensure PKCE is enabled

**CORS Errors:**
- Verify ALLOWED_ORIGINS in backend/.env
- Check backend is running
- Clear browser cache

---

## Roadmap

### Current (POC)
- [x] Okta SSO authentication
- [x] Three-tier architecture
- [x] AgentCore integration with USER_FEDERATION
- [x] AWS CDK infrastructure (alpha constructs for AgentCore)
- [x] Distributed tracing with OpenTelemetry/ADOT
- [x] Mock database
- [x] Security review

### Future (Production)
- [ ] Real database (DynamoDB/RDS)
- [ ] Rate limiting & input validation
- [ ] Comprehensive test suite
- [ ] CI/CD pipeline
- [ ] Monitoring & alerting

---

## Contact

**Abhijeet Patil**
GitHub: [@prajwalendra](https://github.com/prajwalendra)

## Security

See [CONTRIBUTING](CONTRIBUTING.md#security-issue-notifications) for more information.

## License

This library is licensed under the MIT-0 License. See the LICENSE file.


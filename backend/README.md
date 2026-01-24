# Backend Proxy Service

**Layer**: Backend / Proxy
**Technology**: Python Flask
**Port**: 5002 (local)
**Purpose**: JWT validation and request proxying

---

## Overview

The backend proxy service sits between the frontend and secured API, providing:

- **JWT Token Validation**: Verifies Okta JWT signatures
- **Request Proxying**: Forwards authenticated requests to secured API
- **AgentCore Integration**: Handles AI agent invocations with JWT federation
- **Security Layer**: CORS, security headers, rate limiting (production)

---

## Architecture

```mermaid
flowchart LR
    subgraph Auth["Authentication"]
        User([User]) -->|1. Login| Okta[Okta IdP]
        Okta -->|2. JWT| Frontend[Frontend]
    end

    subgraph BackendLayer["Backend Proxy (This Layer)"]
        Frontend -->|3. JWT| Backend[Backend Proxy]
        Backend -->|4. Validate JWT| Validate[JWT Validation]
    end

    subgraph Downstream["Downstream Services"]
        Backend -->|5. Forward JWT| API[Secured API]
        Backend -->|5. Forward JWT| Runtime[AgentCore Runtime]
    end
```

---

## Directory Structure

```
backend/
├── src/
│   └── app.py           # Main Flask application
├── requirements.txt     # Python dependencies
├── .env.example         # Environment template
└── README.md            # This file
```

---

## Setup

### 1. Install Dependencies

```bash
# Create virtual environment
python3 -m venv .venv

# Activate virtual environment
source .venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your configuration
vim .env
```

**Required Environment Variables**:
```bash
# Okta Configuration
OKTA_ISSUER=https://your-domain.okta.com/oauth2/default
OKTA_CLIENT_ID=your_client_id

# AgentCore Configuration
AGENTCORE_AGENT_ARN=arn:aws:bedrock-agentcore:region:account:runtime/agent-id
AGENTCORE_REGION=us-east-1

# Secured API Configuration
SECURED_API_URL=http://localhost:5001

# CORS Configuration
ALLOWED_ORIGINS=http://localhost:3000

# Backend Configuration
BACKEND_PORT=5002
FLASK_ENV=development
```

### 3. Run Server

```bash
# Activate virtual environment
source .venv/bin/activate

# Start server
python src/app.py
```

Server runs on http://localhost:5002

---

## API Endpoints

### Health Check
```http
GET /api/health
```

**Response**:
```json
{
  "status": "healthy"
}
```

### Get User Profile (Proxy)
```http
GET /api/user/profile
Headers:
  Authorization: Bearer {access_token}
  X-ID-Token: {id_token}
```

**Response**:
```json
{
  "success": true,
  "data": {
    "personal_info": {...},
    "account_info": {...},
    "recent_conversations": [...],
    "food_preferences": {...}
  }
}
```

### Invoke AgentCore Agent
```http
POST /api/agent/invoke
Headers:
  Authorization: Bearer {access_token}
  X-ID-Token: {id_token}
Content-Type: application/json

Body:
{
  "message": "What's my date of birth?",
  "session_id": "optional-session-id"
}
```

**Response**:
```json
{
  "response": "Your date of birth is...",
  "session_id": "session-user-uuid",
  "metadata": {
    "user_email": "user@example.com",
    "agent_id": "userassistant_Agent-xxx"
  }
}
```

---

## Key Features

### 1. JWT Token Validation

Validates Okta JWT tokens using JWKS:

```python
def validate_jwt(token):
    # Fetch Okta public keys (cached 1 hour)
    jwks = get_okta_jwks()

    # Verify signature, expiration, audience, issuer
    claims = jwt.decode(
        token,
        signing_key,
        algorithms=['RS256'],
        audience=[OKTA_CLIENT_ID, 'api://default'],
        issuer=OKTA_ISSUER,
        options={
            'verify_signature': True,
            'verify_exp': True,
            'verify_aud': True,
            'verify_iss': True
        }
    )
    return claims
```

### 2. JWKS Caching

Caches Okta public keys for 1 hour to reduce external API calls:

```python
_jwks_cache = None
_jwks_cache_time = 0
JWKS_CACHE_TTL = 3600  # 1 hour
```

### 3. Security Headers

Adds security headers to all responses:

```python
@app.after_request
def add_security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    return response
```

### 4. CORS Configuration

Restricts CORS to specific origins:

```python
ALLOWED_ORIGINS = os.getenv('ALLOWED_ORIGINS').split(',')
CORS(app, resources={
    r"/api/*": {
        "origins": ALLOWED_ORIGINS,
        "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization", "X-ID-Token"],
        "supports_credentials": True
    }
})
```

---

## Development

### Running Tests

```bash
# Activate venv
source .venv/bin/activate

# Run tests (if available)
pytest tests/
```

### Debugging

Enable debug logging:

```python
# In src/app.py
logging.basicConfig(level=logging.DEBUG)
```

### Code Style

Follow PEP 8 guidelines:

```bash
# Install linting tools
pip install pylint black

# Format code
black src/app.py

# Check code quality
pylint src/app.py
```

---

## Deployment

### Local Development
- Run with Flask development server
- Debug mode enabled
- Hot reload on code changes

### Production (AWS Lambda)
```bash
# Create deployment package
mkdir -p package
pip install -r requirements.txt -t package/
cp -r src/* package/

# Create zip
cd package
zip -r ../backend-lambda.zip .
cd ..

# Upload to AWS Lambda
aws lambda update-function-code \
  --function-name chat-backend \
  --zip-file fileb://backend-lambda.zip
```

---

## Troubleshooting

### Port Already in Use
```bash
# Find process
lsof -ti:5002

# Kill process
kill -9 <PID>
```

### JWT Validation Fails
- Check Okta issuer URL (must include /oauth2/default)
- Verify client ID matches Okta application
- Ensure token hasn't expired
- Check JWKS endpoint is reachable

### CORS Errors
- Verify ALLOWED_ORIGINS includes frontend URL
- Check frontend is sending correct headers
- Ensure OPTIONS requests are allowed

---

## Dependencies

```txt
flask==3.0.0              # Web framework
flask-cors==4.0.0         # CORS support
pyjwt==2.8.0              # JWT validation
cryptography==42.0.0      # Cryptographic operations
requests==2.32.3          # HTTP requests
python-dotenv==1.0.0      # Environment variable loading
boto3==1.34.0             # AWS SDK (for Lambda)
```

---

## Security Considerations

### POC/Development
- ✅ JWT signature verification enabled
- ✅ CORS restricted to specific origins
- ✅ Security headers applied
- ✅ No secrets in code

### Production Additions
- [ ] Enable rate limiting
- [ ] Add input validation
- [ ] Implement CSRF protection
- [ ] Use AWS Secrets Manager
- [ ] Add comprehensive logging
- [ ] Set FLASK_ENV=production

---

## Related Documentation

- [Architecture Overview](../docs/ARCHITECTURE.md)
- [Setup Guide](../docs/SETUP.md)
- [Security Guidelines](../docs/SECURITY.md)

---

*Part of the Three-Tier Chat Application monorepo*

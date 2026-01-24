# Secured API Layer

**Layer**: API / Data Access
**Technology**: Python Flask (Lambda-ready)
**Port**: 5001 (local)
**Purpose**: User-specific data access with JWT authentication

---

## Overview

The secured API provides authenticated access to user-specific data including:
- Personal information (name, DOB, timezone)
- Conversation history
- Seasonal food preferences
- Account details

**Security**: All endpoints require valid Okta JWT tokens with signature verification.

---

## Architecture

```mermaid
flowchart LR
    subgraph Auth["Authentication"]
        User([User]) -->|1. Login| Okta[Okta IdP]
        Okta -->|2. JWT| Frontend[Frontend]
    end

    subgraph App["Application Flow"]
        Frontend -->|3. JWT| Backend[Backend Proxy]
        Backend -->|4. JWT| API
    end

    subgraph AgentFlow["Agent Flow"]
        Backend -->|3. JWT| Runtime[AgentCore Runtime]
        Runtime -->|4. JWT| Gateway[AgentCore Gateway]
        Gateway -->|5. Federated JWT| API
    end

    subgraph SecuredAPI["Secured API (This Layer)"]
        API[Secured API] -->|6. Validate JWT| Validate[JWT Validation]
        Validate -->|7. Query| DB[(Mock Database)]
    end
```

---

## Directory Structure

```
api/
├── src/
│   ├── api.py              # Main Flask application
│   └── user_database.py    # In-memory database (POC)
├── requirements.txt        # Python dependencies
├── .env.example            # Environment template
└── README.md               # This file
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

# API Configuration
SECURED_API_PORT=5001
FLASK_ENV=development

# CORS Configuration
ALLOWED_ORIGINS=http://localhost:3000
```

### 3. Run Server

```bash
# Activate virtual environment
source .venv/bin/activate

# Start server
python src/api.py
```

Server runs on http://localhost:5001

---

## API Endpoints

### Health Check
```http
GET /api/health
```

**Response**:
```json
{
  "status": "healthy",
  "service": "secured-api",
  "version": "2.0",
  "features": ["user_profile", "conversations", "food_preferences"]
}
```

### Get User Profile
```http
GET /api/user/profile
Headers:
  Authorization: Bearer {id_token}
```

**Response**:
```json
{
  "success": true,
  "data": {
    "user_id": "user-001",
    "email": "user@example.com",
    "name": "User Name",
    "date_of_birth": "1992-03-22",
    "timezone": "America/Los_Angeles",
    "account_type": "Premium"
  },
  "retrieved_at": 1642700000.0
}
```

### Get Conversation History
```http
GET /api/user/conversations
Headers:
  Authorization: Bearer {id_token}
```

**Response**:
```json
{
  "success": true,
  "data": {
    "conversations": [
      {
        "id": "conv-001",
        "timestamp": "2026-01-20T10:30:00",
        "topic": "Product Research",
        "summary": "Researching cloud options",
        "message_count": 15
      }
    ],
    "count": 3
  }
}
```

### Get Food Preferences
```http
GET /api/user/food-preferences?season=winter
Headers:
  Authorization: Bearer {id_token}
```

**Response**:
```json
{
  "success": true,
  "data": {
    "season": "winter",
    "preferences": ["Hot Soup", "Warm Stews", "Hot Chocolate"]
  },
  "current_season": "winter"
}
```

### Get Complete Profile
```http
GET /api/user/complete
Headers:
  Authorization: Bearer {id_token}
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
  },
  "message": "Complete user profile retrieved successfully"
}
```

### API Documentation
```http
GET /api/docs
```

Returns OpenAPI-style documentation for all endpoints.

---

## Key Features

### 1. JWT Token Validation

Full signature verification with Okta JWKS:

```python
def validate_jwt(token):
    # Fetch Okta public keys
    jwks = get_okta_jwks()

    # Decode and verify
    claims = jwt.decode(
        token,
        signing_key,
        algorithms=['RS256'],
        audience=[OKTA_CLIENT_ID, 'api://default'],
        issuer=OKTA_ISSUER,
        options={
            'verify_signature': True,  # ✅ Always enabled
            'verify_exp': True,
            'verify_aud': True,
            'verify_iss': True
        }
    )
    return claims
```

### 2. User Context Extraction

Extracts user email from JWT token claims:

```python
@app.route('/api/user/profile')
@require_token
def get_user_profile():
    # User email automatically extracted from JWT
    token_email = request.token_claims.get('email')

    # Fetch user-specific data
    user = get_user_by_email(token_email)
    return jsonify(user)
```

### 3. Mock Database (POC)

In-memory mock data for POC/development:

```python
# user_database.py
USERS_DB = {
    "sarah.chen@example.com": {
        "user_id": "user-001",
        "name": "Sarah Chen",
        "date_of_birth": "1992-03-22",
        # ... more fields
    }
}
```

**Note**: Replace with real database (DynamoDB/RDS) for production.

### 4. Security Headers

Same security headers as backend for defense in depth:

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

---

## In-Memory Data (POC)

This POC uses in-memory mock data instead of a real database. No infrastructure setup required.

### Test Users

Available test users:

```python
"sarah.chen@example.com"       - Premium account, US Pacific
"marcus.johnson@example.com"   - Standard account, US Eastern
"priya.sharma@example.com"     - Premium account, India
"james.rodriguez@example.com"  - Enterprise account, US Central
"yuki.tanaka@example.com"      - Premium account, Japan
"emma.mueller@example.com"     - Standard account, Germany
"ahmed.hassan@example.com"     - Premium account, UK
"maria.silva@example.com"      - Standard account, Brazil
"david.kim@example.com"        - Enterprise account, US Mountain
"sophie.leblanc@example.com"   - Premium account, France
```

### Adding Users

To add a new test user, edit `src/user_database.py`:

```python
USERS_DB["new.user@example.com"] = {
    "user_id": "user-011",
    "email": "new.user@example.com",
    "name": "New User",
    "date_of_birth": "1990-01-01",
    "timezone": "America/New_York",
    "account_type": "Standard",
    # ... more fields
}
```

---

## Development

### Testing Endpoints

```bash
# Health check
curl http://localhost:5001/api/health

# Get profile (requires JWT)
curl -H "Authorization: Bearer YOUR_JWT_TOKEN" \
     http://localhost:5001/api/user/profile

# Get conversations
curl -H "Authorization: Bearer YOUR_JWT_TOKEN" \
     http://localhost:5001/api/user/conversations
```

### Debugging

Enable debug logging:

```python
# In src/api.py
logging.basicConfig(level=logging.DEBUG)
```

---

## Deployment

### AWS Lambda Deployment

```bash
# Create deployment package
mkdir -p package
pip install -r requirements.txt -t package/
cp -r src/* package/

# Create zip
cd package
zip -r ../api-lambda.zip .
cd ..

# Create Lambda function
aws lambda create-function \
  --function-name chat-secured-api \
  --runtime python3.14 \
  --role arn:aws:iam::ACCOUNT_ID:role/lambda-execution-role \
  --handler api.lambda_handler \
  --zip-file fileb://api-lambda.zip \
  --environment Variables={
    OKTA_ISSUER=https://your-domain.okta.com/oauth2/default,
    OKTA_CLIENT_ID=your_client_id,
    ALLOWED_ORIGINS=https://your-cloudfront-domain.cloudfront.net
  }
```

### API Gateway Integration

```bash
# Create API Gateway
# Integrate with Lambda function
# Enable CORS
# Deploy to stage (e.g., "prod")

# Result: https://api-id.execute-api.region.amazonaws.com/prod/api/*
```

---

## Migrating to Real Database

### DynamoDB Example

```python
import boto3

dynamodb = boto3.resource('dynamodb')
users_table = dynamodb.Table('users')

def get_user_by_email(email):
    response = users_table.get_item(Key={'email': email})
    return response.get('Item')
```

### PostgreSQL/RDS Example

```python
import psycopg2

conn = psycopg2.connect(
    host=os.getenv('DB_HOST'),
    database=os.getenv('DB_NAME'),
    user=os.getenv('DB_USER'),
    password=os.getenv('DB_PASSWORD')
)

def get_user_by_email(email):
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
    return cursor.fetchone()
```

---

## Dependencies

```txt
flask==3.0.0              # Web framework
flask-cors==4.0.0         # CORS support
pyjwt==2.8.0              # JWT validation
cryptography==42.0.0      # Cryptographic operations
requests==2.32.3          # HTTP requests
python-dotenv==1.0.0      # Environment variable loading
```

---

## Security Considerations

### Current (POC)
- ✅ JWT signature verification enabled
- ✅ CORS restricted
- ✅ Security headers applied
- ✅ User context from token
- ✅ No secrets in code

### Production Additions
- [ ] Replace mock database with encrypted real database
- [ ] Add input validation
- [ ] Enable rate limiting per user
- [ ] Add audit logging
- [ ] Implement data retention policies
- [ ] Add field-level encryption for PII

---

## Related Documentation

- [Architecture Overview](../docs/ARCHITECTURE.md)
- [Setup Guide](../docs/SETUP.md)
- [Security Guidelines](../docs/SECURITY.md)
- [Backend README](../backend/README.md)

---

*Part of the Three-Tier Chat Application monorepo*

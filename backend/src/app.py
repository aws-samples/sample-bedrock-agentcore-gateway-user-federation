"""
Backend API - Flask Application for Frontend Communication
==========================================================

This module serves as the backend layer in the three-tier architecture:
Frontend (React) → Backend (this) → AgentCore/Secured API

Primary Responsibilities:
------------------------
1. Accept requests from the React frontend
2. Validate JWT tokens from Okta
3. Proxy requests to the Secured API (for direct data access)
4. Invoke AgentCore agent (for AI-powered responses)
5. Add security headers and handle CORS

Why a Separate Backend?
----------------------
1. Security: Frontend can't safely store secrets (API keys, etc.)
2. CORS: Backend can proxy requests, avoiding CORS issues
3. Aggregation: Combine multiple API calls into one response
4. Auth flow: Handle token exchange and validation server-side
5. Logging: Centralized request logging with trace IDs

Deployment Options:
------------------
- AWS App Runner: Container-based, auto-scaling (used in this project)
- AWS Lambda: Serverless, pay-per-request
- ECS Fargate: Container orchestration for complex workloads
- EC2: Traditional VM-based deployment

Environment Variables:
---------------------
- OKTA_ISSUER: Okta authorization server URL
- OKTA_CLIENT_ID: Okta application client ID
- SECURED_API_URL: URL of the Secured API (Lambda + API Gateway)
- AGENTCORE_AGENT_ARN: ARN of the AgentCore agent to invoke
- AGENTCORE_REGION: AWS region for AgentCore (default: us-east-1)
- ALLOWED_ORIGINS: Comma-separated list of allowed CORS origins
- PORT/BACKEND_PORT: Port to listen on (default: 5002)
"""

from flask import Flask, request, jsonify, g, has_request_context
from flask_cors import CORS
import requests
import json
import os
import logging
import uuid
import base64
from functools import wraps
from dotenv import load_dotenv

# Load environment variables from .env file (for local development)
load_dotenv()


# =============================================================================
# Custom Logging with Trace ID
# =============================================================================
# Trace IDs help correlate logs across services. When a request flows through
# Frontend → Backend → AgentCore → API, each service logs the same trace ID.
class TraceFormatter(logging.Formatter):
    """
    Custom log formatter that includes trace ID from Flask request context.

    This enables distributed tracing - you can search logs by trace ID
    to see the full request flow across all services.

    Example log output:
        2024-01-15 10:30:45 INFO [abc12345] Invoking agent for user@example.com
    """
    def format(self, record):
        if has_request_context():
            # Get trace ID from Flask's g object (set by before_request)
            record.trace_id = getattr(g, 'trace_id', '-')[:8]
        else:
            record.trace_id = '-'
        return super().format(record)


# Configure logging with custom formatter
handler = logging.StreamHandler()
handler.setFormatter(TraceFormatter(
    fmt='%(asctime)s %(levelname)s [%(trace_id)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
))

root_logger = logging.getLogger()
root_logger.setLevel(logging.INFO)
root_logger.handlers = [handler]

logger = logging.getLogger(__name__)

# =============================================================================
# Flask Application Setup
# =============================================================================
app = Flask(__name__)

# =============================================================================
# CORS Configuration
# =============================================================================
# CORS (Cross-Origin Resource Sharing) controls which domains can call this API.
# Since the frontend is served from CloudFront and backend from App Runner,
# they have different origins - CORS must explicitly allow this.
#
# In production, ALLOWED_ORIGINS should be set to your CloudFront domain.
# The wildcard pattern *.cloudfront.net is used for flexibility during development.
ALLOWED_ORIGINS = os.getenv('ALLOWED_ORIGINS', 'http://localhost:3000,https://*.cloudfront.net').split(',')
CORS(app, resources={
    r"/api/*": {
        "origins": ALLOWED_ORIGINS,
        "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization", "X-ID-Token", "X-Request-ID"],
        "expose_headers": ["Content-Length", "X-Request-ID"],
        "supports_credentials": True,
        "max_age": 3600  # Cache preflight response for 1 hour
    }
})

# =============================================================================
# Configuration
# =============================================================================
OKTA_ISSUER = os.getenv('OKTA_ISSUER')
OKTA_CLIENT_ID = os.getenv('OKTA_CLIENT_ID')
SECURED_API_URL = os.getenv('SECURED_API_URL', 'http://localhost:5001')


# =============================================================================
# Request Middleware
# =============================================================================
@app.before_request
def set_trace_id():
    """
    Set trace ID for request correlation across services.

    Trace ID sources (in order of preference):
    1. X-Amzn-Trace-Id: Set by AWS services (ALB, API Gateway, etc.)
    2. X-Request-ID: Common header for request tracking
    3. Generated UUID: Fallback if no trace ID provided

    The trace ID is stored in Flask's g object and included in all logs.
    """
    g.trace_id = (
        request.headers.get('X-Amzn-Trace-Id') or
        request.headers.get('X-Request-ID') or
        str(uuid.uuid4())
    )


# =============================================================================
# JWT Utilities
# =============================================================================
def decode_jwt_payload(token):
    """
    Decode JWT payload without signature verification.

    SECURITY NOTE: This function does NOT validate the JWT signature!
    In this architecture, JWT validation is handled by:
    - API Gateway JWT Authorizer (for Secured API)
    - AgentCore Runtime (for agent invocations)

    We only decode the payload to extract user claims (email, sub, etc.)
    for logging and request routing purposes.

    JWT Structure:
        header.payload.signature (base64url encoded, dot-separated)

    Args:
        token: JWT string (without 'Bearer ' prefix)

    Returns:
        dict: Decoded payload with claims, or None if invalid format
    """
    try:
        parts = token.split('.')
        if len(parts) != 3:
            return None

        payload = parts[1]
        # Base64url requires padding to be multiple of 4
        payload += '=' * (4 - len(payload) % 4)
        decoded = base64.urlsafe_b64decode(payload)
        return json.loads(decoded)

    except Exception as e:
        logger.error(f"Failed to decode JWT: {e}")
        return None


# =============================================================================
# Authentication Decorator
# =============================================================================
def require_auth(f):
    """
    Decorator to require authentication on protected endpoints.

    This decorator:
    1. Checks for Authorization header (access token)
    2. Optionally uses X-ID-Token (ID token with user info)
    3. Decodes token to extract user claims
    4. Attaches claims to request object for use in handlers

    Okta Token Types:
    - Access Token: Used to authorize API requests
    - ID Token: Contains user identity claims (email, name, etc.)

    The frontend sends both tokens:
    - Authorization: Bearer <access_token>
    - X-ID-Token: <id_token>

    We prefer the ID token for user info since it contains email claims.

    Returns:
        401: If Authorization header is missing
        401: If token cannot be decoded
        Proceeds to handler: If authentication succeeds
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization')
        id_token = request.headers.get('X-ID-Token')

        if not auth_header:
            logger.warning("Missing Authorization header")
            return jsonify({'error': 'Missing authentication'}), 401

        # Prefer ID token (has email claim) over access token
        token_to_decode = id_token if id_token else auth_header.replace('Bearer ', '')
        claims = decode_jwt_payload(token_to_decode)

        if not claims:
            logger.warning("Token decode failed")
            return jsonify({'error': 'Invalid token format'}), 401

        # Attach claims to request for use in route handlers
        request.user_claims = claims
        request.id_token = id_token or token_to_decode
        return f(*args, **kwargs)

    return decorated_function


# =============================================================================
# Security Headers Middleware
# =============================================================================
@app.after_request
def add_security_headers(response):
    """
    Add security headers to all responses.

    These headers protect against common web vulnerabilities:

    X-Content-Type-Options: nosniff
        Prevents MIME type sniffing attacks

    X-Frame-Options: DENY
        Prevents clickjacking by blocking iframe embedding

    X-XSS-Protection: 1; mode=block
        Enables browser XSS filter (legacy browsers)

    Referrer-Policy: strict-origin-when-cross-origin
        Controls referrer information sent with requests

    Strict-Transport-Security (HSTS)
        Forces HTTPS for all future requests (1 year)
    """
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    return response


# =============================================================================
# API Endpoints
# =============================================================================

@app.route('/api/health', methods=['GET'])
def health():
    """
    Health check endpoint (no authentication required).

    Used by:
    - App Runner health checks
    - Load balancer health probes
    - Monitoring systems

    Returns:
        200: Service is healthy
    """
    return jsonify({'status': 'healthy', 'service': 'backend'})


@app.route('/api/user/profile', methods=['GET'])
@require_auth
def get_user_profile_proxy():
    """
    Proxy endpoint for user profile from Secured API.

    This endpoint demonstrates the proxy pattern:
    1. Frontend calls Backend (this endpoint)
    2. Backend forwards request to Secured API with user's JWT
    3. Secured API returns user-specific data
    4. Backend returns response to Frontend

    Why proxy instead of direct Frontend → Secured API?
    - Backend can add logging, metrics, caching
    - Simplifies frontend code
    - Centralizes error handling
    - Can aggregate multiple API calls

    Returns:
        200: User profile data from Secured API
        500: If Secured API request fails
    """
    try:
        user_email = request.user_claims.get('email', 'unknown')
        logger.info(f"Fetching profile for {user_email} from {SECURED_API_URL}")

        # Forward request to Secured API with user's JWT
        api_response = requests.get(
            f"{SECURED_API_URL}/api/user/complete",
            headers={
                'Authorization': f'Bearer {request.id_token}',
                'Content-Type': 'application/json',
                'X-Amzn-Trace-Id': g.trace_id  # Forward trace ID for correlation
            },
            timeout=10
        )
        api_response.raise_for_status()
        return jsonify(api_response.json()), api_response.status_code

    except requests.exceptions.RequestException as e:
        logger.error(f"Secured API request failed: {e}")
        return jsonify({
            'success': False,
            'error': 'Failed to reach secured API'
        }), 500

    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500


@app.route('/api/agent/invoke', methods=['POST'])
@require_auth
def invoke_agent():
    """
    Invoke AgentCore agent with user's message.

    This is the main endpoint for AI-powered interactions. It:
    1. Receives user message from frontend
    2. Forwards to AgentCore Runtime with user's JWT
    3. AgentCore validates JWT and invokes the agent
    4. Agent processes message, potentially calling tools via MCP Gateway
    5. Response is returned to frontend

    Request Body:
        {
            "message": "What are my food preferences?",
            "session_id": "optional-session-id"
        }

    AgentCore Authentication:
    ------------------------
    AgentCore validates the JWT against Okta before invoking the agent.
    This ensures only authenticated users can use the agent.

    The JWT is also passed to the agent, which forwards it to the MCP Gateway
    for USER_FEDERATION - allowing the agent to access user-specific data.

    Session Management:
    ------------------
    Sessions enable multi-turn conversations. The session_id:
    - If provided and valid (33+ chars), reuses existing session
    - If not provided, creates new session with user's subject ID

    Returns:
        200: Agent response with session_id
        401: Authentication failed (invalid JWT)
        500: AgentCore not configured or invocation failed
    """
    import urllib.parse

    try:
        # Extract access token for AgentCore authentication
        auth_header = request.headers.get('Authorization', '')
        access_token = auth_header.replace('Bearer ', '') if auth_header.startswith('Bearer ') else ''

        if not access_token:
            logger.warning("Missing access token")
            return jsonify({'error': 'Missing access token'}), 401

        # Parse request body
        data = request.get_json()
        message = data.get('message') or data.get('inputText')

        # Session management
        # Sessions enable conversation continuity across multiple requests
        user_sub = request.user_claims.get('sub', 'unknown')
        provided_session = data.get('session_id', '')

        if provided_session and len(provided_session) >= 33:
            session_id = provided_session
        else:
            # Create new session ID: session-<user_sub>-<uuid>
            session_id = f"session-{user_sub}-{str(uuid.uuid4())}"

        # Get AgentCore configuration
        agent_arn = os.getenv('AGENTCORE_AGENT_ARN')
        region = os.getenv('AGENTCORE_REGION', 'us-east-1')

        if not agent_arn:
            logger.error("AgentCore agent ARN not configured")
            return jsonify({'error': 'AgentCore not configured'}), 500

        user_email = request.user_claims.get('email', 'unknown')
        agent_id = agent_arn.split('/')[-1] if '/' in agent_arn else agent_arn
        logger.info(f"Invoking agent {agent_id} in {region} for {user_email}, session {session_id[:20]}...")

        # Build AgentCore invocation URL
        # URL format: https://bedrock-agentcore.<region>.amazonaws.com/runtimes/<arn>/invocations
        escaped_agent_arn = urllib.parse.quote(agent_arn, safe='')
        url = f"https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{escaped_agent_arn}/invocations?qualifier=DEFAULT"

        # Prepare request headers
        # - Authorization: User's JWT for authentication
        # - X-Amzn-Trace-Id: For distributed tracing
        # - X-Amzn-Bedrock-AgentCore-Runtime-Session-Id: For conversation continuity
        headers = {
            "Authorization": f"Bearer {access_token}",
            "X-Amzn-Trace-Id": g.trace_id,
            "Content-Type": "application/json",
            "X-Amzn-Bedrock-AgentCore-Runtime-Session-Id": session_id
        }

        # Invoke agent
        payload = json.dumps({"prompt": message})
        response = requests.post(url, headers=headers, data=payload, timeout=60)

        logger.info(f"Agent {agent_id} responded with {response.status_code}, {len(response.text)} bytes")

        # Process response
        if response.status_code == 200:
            response_text = response.text.strip()

            # Handle SSE (Server-Sent Events) format if present
            # AgentCore may return: data: "actual response"
            if response_text.startswith('data: '):
                response_text = response_text[6:]
                if response_text.startswith('"') and response_text.endswith('"'):
                    try:
                        response_text = json.loads(response_text)
                    except json.JSONDecodeError:
                        pass

            return jsonify({
                'response': response_text,
                'session_id': session_id,
                'metadata': {
                    'user_email': request.user_claims.get('email')
                }
            })

        elif response.status_code == 401:
            logger.error("AgentCore authentication failed")
            return jsonify({
                'error': 'AgentCore authentication failed',
                'details': 'JWT token validation failed'
            }), 401

        else:
            logger.error(f"AgentCore error: {response.status_code}")
            return jsonify({
                'error': 'AgentCore invocation failed',
                'status_code': response.status_code
            }), response.status_code

    except Exception as e:
        logger.error(f"Agent invocation failed: {e}")
        return jsonify({'error': 'Failed to invoke agent'}), 500


# =============================================================================
# Local Development Server
# =============================================================================
# This block runs only when executing directly (python app.py),
# not when deployed to App Runner or Lambda.
if __name__ == '__main__':
    port = int(os.getenv('PORT', os.getenv('BACKEND_PORT', 5002)))
    debug = os.getenv('FLASK_ENV') != 'production'

    # Log configuration for debugging
    agent_arn = os.getenv('AGENTCORE_AGENT_ARN', 'not configured')
    agent_id = agent_arn.split('/')[-1] if '/' in agent_arn else agent_arn
    logger.info(f"Starting backend on port {port}")
    logger.info(f"Secured API: {SECURED_API_URL}")
    logger.info(f"AgentCore: {agent_id}")
    logger.info(f"Okta issuer: {OKTA_ISSUER}")

    # host='0.0.0.0' binds to all interfaces (required for containers)
    app.run(host='0.0.0.0', port=port, debug=debug)

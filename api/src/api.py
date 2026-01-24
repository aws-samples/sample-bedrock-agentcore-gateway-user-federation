"""
Secured API - Flask Application with JWT Authentication
========================================================

This module implements a REST API that provides user-specific data with JWT
(JSON Web Token) authentication. It demonstrates a common pattern in modern
web applications where authentication is split between layers:

Authentication Architecture:
---------------------------
1. API Gateway: Validates JWT signature using Okta's public keys (JWKS)
2. Lambda/Flask: Extracts user claims from the already-validated token

This separation of concerns provides:
- Security: Signature validation happens at the edge (API Gateway)
- Performance: Lambda doesn't need to fetch JWKS or validate cryptographic signatures
- Simplicity: Application code focuses on business logic, not auth infrastructure

JWT Structure:
-------------
A JWT has three parts separated by dots: header.payload.signature
- Header: Algorithm and token type (e.g., {"alg": "RS256", "typ": "JWT"})
- Payload: Claims about the user (e.g., email, sub, exp)
- Signature: Cryptographic signature to verify authenticity

Since API Gateway validates the signature, we only decode the payload to get claims.

Environment Variables:
---------------------
- LOG_LEVEL: Logging verbosity (DEBUG, INFO, WARNING, ERROR). Default: INFO
- ALLOWED_ORIGINS: Comma-separated list of allowed CORS origins
- SECURED_API_PORT: Port for local development. Default: 5001

Security Features:
-----------------
- JWT-based authentication (validated at API Gateway)
- CORS protection (configurable origins)
- Security headers (XSS, clickjacking, MIME sniffing protection)
- HTTPS enforcement via HSTS
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import logging
import json
import base64
from functools import wraps
from dotenv import load_dotenv
from user_database import (
    get_complete_user_profile,
    get_user_by_email,
    get_user_conversations,
    get_user_food_preferences,
    get_current_season
)

# Load environment variables from .env file (for local development)
load_dotenv()

# =============================================================================
# Logging Configuration
# =============================================================================
# LOG_LEVEL can be set via environment variable for different environments:
# - DEBUG: Detailed information for diagnosing problems
# - INFO: Confirmation that things are working as expected
# - WARNING: Something unexpected happened
# - ERROR: A serious problem occurred
log_level = os.getenv('LOG_LEVEL', 'INFO').upper()
logging.basicConfig(
    level=getattr(logging, log_level, logging.INFO),
    format='%(asctime)s %(levelname)s %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# =============================================================================
# Flask Application Setup
# =============================================================================
app = Flask(__name__)

# =============================================================================
# CORS (Cross-Origin Resource Sharing) Configuration
# =============================================================================
# CORS is a security feature that restricts which domains can call your API.
# Without CORS, browsers block requests from different origins (domain/port).
#
# Example: If your frontend is at https://myapp.com and API at https://api.myapp.com,
# the browser will block requests unless the API explicitly allows myapp.com.
#
# Configuration options:
# - origins: List of allowed domains (use specific domains in production, not '*')
# - methods: HTTP methods allowed for cross-origin requests
# - allow_headers: Headers the client can send
# - expose_headers: Headers the client can read from responses
# - supports_credentials: Allow cookies/auth headers in cross-origin requests
# - max_age: How long browsers can cache the CORS preflight response
ALLOWED_ORIGINS = os.getenv('ALLOWED_ORIGINS', 'http://localhost:3000').split(',')
CORS(app, resources={
    r"/api/*": {
        "origins": ALLOWED_ORIGINS,
        "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization"],
        "expose_headers": ["Content-Length"],
        "supports_credentials": True,
        "max_age": 3600  # Cache preflight for 1 hour
    }
})


# =============================================================================
# JWT Utilities
# =============================================================================
def decode_jwt_payload(token):
    """
    Decode JWT payload without signature verification.

    IMPORTANT: This function does NOT validate the JWT signature!
    Signature validation is performed by API Gateway before requests reach Lambda.
    We only extract the claims (user information) from the already-validated token.

    JWT Structure: header.payload.signature (base64url encoded, separated by dots)

    Args:
        token: The JWT string (without 'Bearer ' prefix)

    Returns:
        dict: Decoded payload containing claims (email, sub, exp, etc.)
        None: If token format is invalid

    Example payload:
        {
            "sub": "00u123abc",           # Subject (user ID in Okta)
            "email": "user@example.com",  # User's email
            "exp": 1234567890,            # Expiration timestamp
            "iss": "https://domain.okta.com/oauth2/default"  # Issuer
        }
    """
    try:
        parts = token.split('.')
        if len(parts) != 3:
            return None

        # The payload is the second part (index 1)
        payload = parts[1]

        # Base64url decoding requires padding to be a multiple of 4
        # Add padding characters if needed
        payload += '=' * (4 - len(payload) % 4)

        # Decode from base64url to bytes, then parse as JSON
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
    Decorator to require valid OAuth token on protected endpoints.

    This decorator:
    1. Checks for Authorization header with Bearer token
    2. Decodes the JWT payload to extract user claims
    3. Attaches claims to request.token_claims for use in route handlers

    Note: JWT signature is already validated by API Gateway. We only decode
    the payload here to get user information.

    Usage:
        @app.route('/api/protected')
        @require_auth
        def protected_route():
            email = request.token_claims.get('email')
            return jsonify({'user': email})

    Returns:
        - 401 if Authorization header is missing or invalid
        - Proceeds to wrapped function if token is valid
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization')

        # Check for Bearer token format: "Bearer <token>"
        if not auth_header or not auth_header.startswith('Bearer '):
            logger.error(f"Missing or invalid authorization header for {request.path}")
            return jsonify({'error': 'Missing or invalid authorization header'}), 401

        # Extract token (remove 'Bearer ' prefix)
        token = auth_header.split(' ')[1]
        claims = decode_jwt_payload(token)

        if not claims:
            logger.error(f"Invalid token format for {request.path}")
            return jsonify({'error': 'Invalid token format'}), 401

        # Attach claims to request for use in route handlers
        request.token_claims = claims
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

    - X-Content-Type-Options: nosniff
      Prevents browsers from MIME-sniffing (guessing content type).
      Mitigates attacks where malicious files are disguised as safe types.

    - X-Frame-Options: DENY
      Prevents the page from being embedded in iframes.
      Protects against clickjacking attacks.

    - X-XSS-Protection: 1; mode=block
      Enables browser's built-in XSS filter (legacy browsers).
      Modern browsers use Content-Security-Policy instead.

    - Referrer-Policy: strict-origin-when-cross-origin
      Controls how much referrer information is sent with requests.
      Balances functionality with privacy.

    - Strict-Transport-Security (HSTS)
      Forces browsers to use HTTPS for all future requests.
      max-age=31536000 = 1 year; includeSubDomains applies to all subdomains.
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
    - Load balancers to check if the service is healthy
    - Monitoring systems to track uptime
    - Kubernetes/ECS for container health probes

    Returns:
        200 OK with service status
    """
    return jsonify({
        'status': 'healthy',
        'service': 'secured-api'
    })


@app.route('/api/user/profile', methods=['GET'])
@require_auth
def get_user_profile():
    """
    Get basic user profile information.

    Requires: Valid JWT token in Authorization header

    The user is identified by the 'email' claim in the JWT.
    This demonstrates how USER_FEDERATION works - the API uses the
    authenticated user's identity, not a service account.

    Returns:
        200: User profile data
        404: User not found in database
        500: Server error
    """
    try:
        # Get user email from JWT claims (set by require_auth decorator)
        token_email = request.token_claims.get('email')
        user = get_user_by_email(token_email)

        if not user:
            logger.error(f"User not found: {token_email}")
            return jsonify({'error': 'User not found'}), 404

        return jsonify({
            'success': True,
            'data': user
        })

    except Exception as e:
        logger.error(f"Failed to fetch user profile: {e}")
        return jsonify({'error': 'Failed to fetch user profile'}), 500


@app.route('/api/user/conversations', methods=['GET'])
@require_auth
def get_conversations():
    """
    Get user's conversation history.

    Requires: Valid JWT token in Authorization header

    Returns conversation metadata (not full messages) for the authenticated user.

    Returns:
        200: List of conversations with count
        500: Server error
    """
    try:
        token_email = request.token_claims.get('email')
        conversations = get_user_conversations(token_email)

        return jsonify({
            'success': True,
            'data': {
                'conversations': conversations,
                'count': len(conversations)
            }
        })

    except Exception as e:
        logger.error(f"Failed to fetch conversations: {e}")
        return jsonify({'error': 'Failed to fetch conversations'}), 500


@app.route('/api/user/food-preferences', methods=['GET'])
@require_auth
def get_food_prefs():
    """
    Get user's food preferences.

    Requires: Valid JWT token in Authorization header

    Query Parameters:
        season (optional): Filter by season (spring, summer, fall, winter)

    Returns:
        200: Food preferences data with current season
        500: Server error
    """
    try:
        token_email = request.token_claims.get('email')
        season = request.args.get('season', None)  # Optional query parameter
        food_prefs = get_user_food_preferences(token_email, season)

        return jsonify({
            'success': True,
            'data': food_prefs,
            'current_season': get_current_season()
        })

    except Exception as e:
        logger.error(f"Failed to fetch food preferences: {e}")
        return jsonify({'error': 'Failed to fetch food preferences'}), 500


@app.route('/api/user/complete', methods=['GET'])
@require_auth
def get_complete_profile():
    """
    Get complete user profile including all related data.

    Requires: Valid JWT token in Authorization header

    This is the primary endpoint used by the AI agent to retrieve
    comprehensive user information in a single request.

    Returns:
        200: Complete profile (basic info, preferences, conversations)
        404: User not found
        500: Server error
    """
    try:
        token_email = request.token_claims.get('email')
        profile = get_complete_user_profile(token_email)

        if not profile:
            logger.error(f"Complete profile not found for user: {token_email}")
            return jsonify({'error': 'User not found'}), 404

        return jsonify({
            'success': True,
            'data': profile
        })

    except Exception as e:
        logger.error(f"Failed to fetch complete profile: {e}")
        return jsonify({'error': 'Failed to fetch complete profile'}), 500


@app.route('/api/process', methods=['POST'])
@require_auth
def process():
    """
    Process a user query with profile context.

    Requires: Valid JWT token in Authorization header

    Request Body:
        {
            "query": "User's question or request"
        }

    This endpoint demonstrates how user context can be included
    with query processing.

    Returns:
        200: Processed result with user profile
        500: Server error
    """
    try:
        data = request.json
        query = data.get('query', '')
        token_email = request.token_claims.get('email')
        profile = get_complete_user_profile(token_email)

        if not profile:
            return jsonify({
                'result': f"Processed query: '{query}'",
                'message': 'User profile not found'
            })

        return jsonify({
            'result': f"Processed query: '{query}'",
            'user_profile': profile
        })

    except Exception as e:
        logger.error(f"Failed to process query: {e}")
        return jsonify({'error': 'Processing failed'}), 500


@app.route('/api/docs', methods=['GET'])
def api_docs():
    """
    API documentation endpoint.

    Returns a list of available endpoints with their methods
    and authentication requirements.

    This is a simple self-documenting API pattern. For production,
    consider using OpenAPI/Swagger for comprehensive documentation.
    """
    return jsonify({
        'api_name': 'Secured User API',
        'version': '2.0',
        'endpoints': [
            {'path': '/api/health', 'method': 'GET', 'auth': False},
            {'path': '/api/user/profile', 'method': 'GET', 'auth': True},
            {'path': '/api/user/conversations', 'method': 'GET', 'auth': True},
            {'path': '/api/user/food-preferences', 'method': 'GET', 'auth': True},
            {'path': '/api/user/complete', 'method': 'GET', 'auth': True},
            {'path': '/api/process', 'method': 'POST', 'auth': True}
        ]
    })


# =============================================================================
# Local Development Server
# =============================================================================
# This block only runs when executing the file directly (python api.py),
# not when imported by Lambda handler or other modules.
if __name__ == '__main__':
    port = int(os.getenv('SECURED_API_PORT', 5001))
    debug = os.getenv('FLASK_ENV') != 'production'
    logger.info(f"Starting secured API on port {port}")

    # host='0.0.0.0' binds to all network interfaces, allowing access from
    # other machines (needed for Docker containers and remote development).
    # In production, this code path is not used (Lambda handler is used instead).
    app.run(host='0.0.0.0', port=port, debug=debug)

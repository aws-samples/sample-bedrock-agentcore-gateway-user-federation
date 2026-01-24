"""
AgentCore Gateway Interceptor Lambda
====================================

This Lambda function is critical for USER_FEDERATION. It intercepts requests
from the AgentCore Gateway and injects the user's JWT into outbound API calls.

Why is this needed?
------------------
The Gateway's CUSTOM_JWT authorizer validates the user's token but doesn't
automatically forward it to downstream targets. This interceptor bridges that gap:

1. Agent calls Gateway tool with JWT in Authorization header
2. Gateway validates JWT (CUSTOM_JWT authorizer)
3. Gateway invokes this interceptor BEFORE calling the target
4. Interceptor extracts JWT and adds it to outbound request headers
5. Target Lambda receives the original user's JWT

Request Flow:
------------
Agent → Gateway (validates JWT) → Interceptor (injects JWT) → Target Lambda

JWT Extraction Sources:
----------------------
The interceptor tries multiple locations to find the JWT:
1. requestContext.authorizer - Set by Gateway's JWT authorizer
2. requestContext.identity - Alternative auth context
3. mcp.gatewayRequest.headers - Original MCP request headers

Response Format:
---------------
The interceptor returns a transformed request with headers to inject:
{
    "interceptorOutputVersion": "1.0",
    "mcp": {
        "transformedGatewayRequest": {
            "headers": {"Authorization": "Bearer <JWT>"},
            "body": "<original body>"
        }
    }
}
"""
import json
import logging
import os
import base64


class TraceLoggerAdapter(logging.LoggerAdapter):
    """
    Logger adapter that adds X-Ray trace context to all log records.
    This enables correlation of logs with X-Ray traces for debugging.
    """

    def process(self, msg, kwargs):
        extra = kwargs.get('extra', {})
        extra['trace_id'] = self.extra.get('trace_id', '-')
        extra['span_id'] = self.extra.get('span_id', '-')
        kwargs['extra'] = extra
        return msg, kwargs


# =============================================================================
# Logging Configuration
# =============================================================================
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO').upper()
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format='%(asctime)s | %(levelname)-5s | trace_id=%(trace_id)s span_id=%(span_id)s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
base_logger = logging.getLogger()


def decode_jwt_payload(token):
    """
    Decode JWT payload without signature verification.

    We only decode to extract user identity for logging purposes.
    The Gateway has already validated the signature.

    Args:
        token: JWT string (without 'Bearer ' prefix)

    Returns:
        dict: Decoded payload or None if invalid
    """
    try:
        parts = token.split('.')
        if len(parts) != 3:
            return None
        payload = parts[1]
        # Add base64 padding if needed
        payload += '=' * (4 - len(payload) % 4)
        return json.loads(base64.urlsafe_b64decode(payload))
    except Exception:
        return None


def lambda_handler(event, context):
    """
    Gateway Interceptor that forwards user's JWT to downstream API.

    This is the core function that enables USER_FEDERATION by:
    1. Extracting the user's JWT from the request context
    2. Injecting it into the outbound request headers
    3. Returning the transformed request to the Gateway

    Args:
        event: Interceptor event containing:
            - requestContext: Auth context from Gateway
            - mcp.gatewayRequest: Original MCP request

        context: Lambda context (used for request ID)

    Returns:
        dict: Transformed request with JWT header injected
    """
    # =========================================================================
    # Extract X-Ray Trace Context
    # =========================================================================
    # Parse X-Ray trace ID for log correlation
    xray_trace = os.environ.get('_X_AMZN_TRACE_ID', '')
    trace_id = context.aws_request_id[:8] if context else '-'
    if xray_trace:
        for part in xray_trace.split(';'):
            if part.startswith('Root='):
                trace_id = part.split('=')[1].split('-')[-1][:8]
                break

    span_id = context.aws_request_id[:8] if context else '-'

    logger = TraceLoggerAdapter(base_logger, {'trace_id': trace_id, 'span_id': span_id})

    logger.info("Interceptor invoked")
    logger.debug(f"Event keys: {list(event.keys())}")

    # =========================================================================
    # Extract JWT from Request Context
    # =========================================================================
    # The JWT can be in various locations depending on how the Gateway
    # processed the request. We try multiple sources.
    user_jwt = None
    request_context = event.get('requestContext', {})

    # Source 1: Authorizer context (set by CUSTOM_JWT authorizer)
    if 'authorizer' in request_context:
        authorizer = request_context['authorizer']
        user_jwt = (
            authorizer.get('jwt', {}).get('token') or
            authorizer.get('token') or
            authorizer.get('principalId')
        )
        if user_jwt:
            logger.debug("JWT found in authorizer")

    # Source 2: Identity context (alternative auth location)
    if not user_jwt and 'identity' in request_context:
        identity = request_context['identity']
        user_jwt = identity.get('accessToken') or identity.get('cognitoAuthenticationProvider')
        if user_jwt:
            logger.debug("JWT found in identity")

    # Source 3: MCP Gateway request headers (original Authorization header)
    if not user_jwt:
        gateway_request = event.get('mcp', {}).get('gatewayRequest', {})
        headers = gateway_request.get('headers', {})
        for header_name, header_value in headers.items():
            if header_name.lower() == 'authorization' and header_value.startswith('Bearer '):
                user_jwt = header_value[7:]  # Remove 'Bearer ' prefix
                logger.debug("JWT extracted from Authorization header")
                break

    # =========================================================================
    # Log User Identity (for debugging/audit)
    # =========================================================================
    if user_jwt:
        jwt_payload = decode_jwt_payload(user_jwt)
        if jwt_payload:
            logger.info(f"User: {jwt_payload.get('sub', 'unknown')}")
        logger.debug(f"JWT length: {len(user_jwt)}")
    else:
        logger.warning("No JWT found - downstream auth will fail")

    # =========================================================================
    # Build Transformed Request with JWT Header
    # =========================================================================
    # Inject the JWT as Authorization header for the downstream API
    transformed_headers = {}
    if user_jwt:
        transformed_headers['Authorization'] = f'Bearer {user_jwt}'
        logger.info("JWT forwarded to downstream")

    # Return the transformed request
    # The Gateway will use these headers when calling the target
    response = {
        "interceptorOutputVersion": "1.0",
        "mcp": {
            "transformedGatewayRequest": {
                "headers": transformed_headers,
                "body": event.get('mcp', {}).get('gatewayRequest', {}).get('body', '')
            }
        }
    }

    logger.info("Interceptor complete")
    return response

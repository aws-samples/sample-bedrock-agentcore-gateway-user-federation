"""
Lambda Handler for Secured API
==============================

This module bridges AWS Lambda with Flask using the WSGI (Web Server Gateway Interface)
protocol. It allows a Flask application to run serverlessly on AWS Lambda while
maintaining compatibility with API Gateway HTTP API (v2) events.

Key Concepts:
-------------
1. WSGI: A standard interface between web servers and Python web applications.
   Flask is a WSGI application, meaning it expects requests in a specific format.

2. Lambda Event: AWS Lambda receives events from API Gateway in a JSON format
   that differs from WSGI. This handler converts between the two formats.

3. Request Flow:
   API Gateway -> Lambda Event -> WSGI Environment -> Flask App -> WSGI Response -> Lambda Response

Why not use a library like Mangum or AWS Lambda Powertools?
-----------------------------------------------------------
This implementation is educational, showing exactly how the conversion works.
In production, consider using established libraries for better error handling.

Environment Variables:
---------------------
- LOG_LEVEL: Controls logging verbosity (DEBUG, INFO, WARNING, ERROR). Default: INFO
"""

import json
import logging
import os
import base64
from io import BytesIO

# =============================================================================
# Logging Configuration
# =============================================================================
# Lambda pre-configures the root logger, so we get it directly instead of
# creating a new one. This ensures logs appear in CloudWatch.
log_level = os.getenv('LOG_LEVEL', 'INFO').upper()
logger = logging.getLogger()
logger.setLevel(getattr(logging, log_level, logging.INFO))

# Import Flask app after logging is configured
from api import app


def lambda_handler(event, context):
    """
    AWS Lambda handler function.

    Converts API Gateway HTTP API (v2) events to WSGI format, invokes the Flask
    application, and converts the response back to Lambda format.

    Args:
        event: API Gateway HTTP API event containing:
            - requestContext.http.method: HTTP method (GET, POST, etc.)
            - requestContext.http.path: Request path
            - headers: HTTP headers
            - queryStringParameters: URL query parameters
            - body: Request body (may be base64 encoded)
            - isBase64Encoded: Whether body is base64 encoded

        context: Lambda context object (contains runtime info, not used here)

    Returns:
        dict: Lambda response with statusCode, headers, and body
    """
    logger.debug(f"Event: {json.dumps(event)}")

    # =========================================================================
    # Step 1: Extract HTTP request information from API Gateway event
    # =========================================================================
    # API Gateway v2 (HTTP API) uses a different event structure than v1 (REST API)
    # We handle both formats for compatibility
    request_context = event.get('requestContext', {})
    http_info = request_context.get('http', {})

    # Try v2 format first, fall back to v1 format
    http_method = http_info.get('method', event.get('httpMethod', 'GET'))
    path = http_info.get('path', event.get('path', event.get('rawPath', '/')))

    # =========================================================================
    # Step 2: Clean up the path
    # =========================================================================
    # API Gateway may include the stage name (e.g., /prod, /dev) in the path.
    # We strip it so Flask routes match correctly.
    if path.startswith('/prod'):
        path = path[5:]  # Remove '/prod' prefix
    elif path.startswith('/dev'):
        path = path[4:]   # Remove '/dev' prefix

    # =========================================================================
    # Step 3: Extract other request components
    # =========================================================================
    headers = event.get('headers', {})
    query_params = event.get('queryStringParameters', {}) or {}
    body = event.get('body', '')
    is_base64_encoded = event.get('isBase64Encoded', False)

    # Decode base64 body if needed (binary data is base64 encoded by API Gateway)
    if is_base64_encoded and body:
        body = base64.b64decode(body).decode('utf-8')

    # Build query string in URL format: key1=value1&key2=value2
    query_string = '&'.join(f'{k}={v}' for k, v in query_params.items()) if query_params else ''

    logger.info(f"Request: {http_method} {path}")

    # =========================================================================
    # Step 4: Build WSGI environment
    # =========================================================================
    # WSGI requires a specific dictionary format (PEP 3333).
    # This environment tells Flask everything about the incoming request.
    environ = {
        # Request line components
        'REQUEST_METHOD': http_method,
        'SCRIPT_NAME': '',           # URL prefix handled by web server (none for Lambda)
        'PATH_INFO': path,           # The actual path being requested
        'QUERY_STRING': query_string,

        # Server information
        'SERVER_NAME': 'lambda',
        'SERVER_PORT': '443',
        'SERVER_PROTOCOL': 'HTTP/1.1',

        # WSGI-specific variables
        'wsgi.version': (1, 0),
        'wsgi.url_scheme': 'https',
        'wsgi.input': BytesIO(body.encode('utf-8') if body else b''),  # Request body as file-like object
        'wsgi.errors': BytesIO(),    # Error output stream
        'wsgi.multithread': False,   # Lambda is single-threaded per invocation
        'wsgi.multiprocess': False,  # Each Lambda instance is isolated
        'wsgi.run_once': True,       # Handler may only be called once (cold start)
    }

    # =========================================================================
    # Step 5: Add HTTP headers to environment
    # =========================================================================
    # WSGI requires headers in a specific format:
    # - Content-Type and Content-Length are special (no HTTP_ prefix)
    # - All other headers get HTTP_ prefix, uppercase, hyphens become underscores
    for key, value in headers.items():
        key = key.upper().replace('-', '_')
        if key == 'CONTENT_TYPE':
            environ['CONTENT_TYPE'] = value
        elif key == 'CONTENT_LENGTH':
            environ['CONTENT_LENGTH'] = value
        else:
            environ[f'HTTP_{key}'] = value

    # =========================================================================
    # Step 6: Prepare response capture
    # =========================================================================
    # WSGI uses a callback pattern. Flask calls start_response() with status
    # and headers, then returns the body as an iterable.
    response_body = []
    response_status = [200]      # Use list to allow modification in nested function
    response_headers = [{}]

    def start_response(status, headers, exc_info=None):
        """
        WSGI start_response callback.

        Called by Flask before returning the response body.

        Args:
            status: HTTP status string, e.g., "200 OK"
            headers: List of (name, value) tuples
            exc_info: Exception info for error handling (rarely used)

        Returns:
            A write() callable (deprecated, we use the iterable pattern instead)
        """
        response_status[0] = int(status.split(' ')[0])
        response_headers[0] = {h[0]: h[1] for h in headers}
        return response_body.append

    # =========================================================================
    # Step 7: Invoke Flask application
    # =========================================================================
    try:
        # app.wsgi_app is the actual WSGI callable
        result = app.wsgi_app(environ, start_response)

        # Collect response body from the iterable
        for data in result:
            response_body.append(data)

        # Clean up resources if the result has a close() method
        if hasattr(result, 'close'):
            result.close()

    except Exception as e:
        logger.error(f"Flask app error: {e}")
        return {
            'statusCode': 500,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({'error': 'Internal server error'})
        }

    # =========================================================================
    # Step 8: Build Lambda response
    # =========================================================================
    # Combine all body chunks into a single string
    body_content = b''.join(response_body).decode('utf-8')

    logger.info(f"Response: {response_status[0]}")
    if response_status[0] >= 400:
        logger.error(f"Error response {response_status[0]}: {body_content}")

    # Return in API Gateway response format
    return {
        'statusCode': response_status[0],
        'headers': {
            'Content-Type': response_headers[0].get('Content-Type', 'application/json'),
            # CORS headers for cross-origin requests
            'Access-Control-Allow-Origin': '*',
            'Access-Control-Allow-Headers': 'Content-Type,Authorization,X-Id-Token',
            'Access-Control-Allow-Methods': 'GET,POST,PUT,DELETE,OPTIONS',
        },
        'body': body_content
    }

"""
Lambda handler for Backend API.
Wraps Flask app for AWS Lambda execution.
"""

import json
import logging
import os
from urllib.parse import urlencode

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from app import app

def lambda_handler(event, context):
    """Handle API Gateway events and route to Flask app."""
    logger.info("Backend Lambda invoked")

    # Extract request details from API Gateway event
    http_method = event.get('httpMethod', event.get('requestContext', {}).get('http', {}).get('method', 'GET'))
    path = event.get('path', event.get('rawPath', '/'))
    headers = event.get('headers', {})
    body = event.get('body', '')
    query_params = event.get('queryStringParameters', {}) or {}
    is_base64 = event.get('isBase64Encoded', False)

    # Handle base64 encoded body
    if is_base64 and body:
        import base64
        body = base64.b64decode(body).decode('utf-8')

    # Build query string
    query_string = urlencode(query_params) if query_params else ''

    # Create WSGI environment
    environ = {
        'REQUEST_METHOD': http_method,
        'SCRIPT_NAME': '',
        'PATH_INFO': path,
        'QUERY_STRING': query_string,
        'SERVER_NAME': 'lambda',
        'SERVER_PORT': '443',
        'SERVER_PROTOCOL': 'HTTP/1.1',
        'wsgi.version': (1, 0),
        'wsgi.url_scheme': 'https',
        'wsgi.input': __import__('io').BytesIO(body.encode('utf-8') if body else b''),
        'wsgi.errors': __import__('sys').stderr,
        'wsgi.multithread': False,
        'wsgi.multiprocess': False,
        'wsgi.run_once': True,
    }

    # Add headers to environ
    for key, value in headers.items():
        key_upper = key.upper().replace('-', '_')
        if key_upper == 'CONTENT_TYPE':
            environ['CONTENT_TYPE'] = value
        elif key_upper == 'CONTENT_LENGTH':
            environ['CONTENT_LENGTH'] = value
        else:
            environ[f'HTTP_{key_upper}'] = value

    # Capture response
    response_body = []
    response_status = None
    response_headers = {}

    def start_response(status, headers, exc_info=None):
        nonlocal response_status, response_headers
        response_status = status
        response_headers = dict(headers)
        return response_body.append

    # Call Flask app
    try:
        result = app.wsgi_app(environ, start_response)
        for data in result:
            response_body.append(data)
        if hasattr(result, 'close'):
            result.close()
    except Exception as e:
        logger.error(f"Flask error: {e}")
        return {
            'statusCode': 500,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({'error': 'Internal server error'})
        }

    # Parse status code
    status_code = int(response_status.split(' ')[0]) if response_status else 500

    # Combine response body
    body_content = b''.join(response_body).decode('utf-8')

    logger.info(f"Response: {status_code}")

    return {
        'statusCode': status_code,
        'headers': response_headers,
        'body': body_content
    }

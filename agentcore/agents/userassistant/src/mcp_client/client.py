"""
MCP Client for AgentCore Gateway
================================

This module provides the MCP (Model Context Protocol) client that connects
the AI agent to the AgentCore Gateway. The Gateway exposes secured APIs
as tools that the agent can call.

MCP Overview:
------------
MCP is a standard protocol for connecting AI models to external tools and data.
It defines how agents discover, describe, and invoke tools in a consistent way.

Key components:
- MCP Server: Exposes tools (in our case, the AgentCore Gateway)
- MCP Client: Connects to the server and invokes tools (this module)
- Tools: Functions the agent can call (e.g., getUserProfile, getUserConversations)

The Gateway is configured with:
1. CUSTOM_JWT Authorizer: Validates user JWTs against Okta
2. Gateway Targets: Define which APIs/tools are available
3. USER_FEDERATION: Forwards the validated JWT to Lambda targets

This allows the agent to access user-specific data without needing
its own credentials - it uses the original user's authentication.

Environment Variables:
---------------------
- GATEWAY_URL: Full URL to the MCP Gateway endpoint (required)
  Example: https://xxx.gateway.bedrock-agentcore.us-east-1.amazonaws.com/mcp
"""

import os
from mcp.client.streamable_http import streamablehttp_client
from strands.tools.mcp.mcp_client import MCPClient

# =============================================================================
# Gateway Configuration
# =============================================================================
# The Gateway URL is set during deployment and provided via environment variable.
# It points to the AgentCore Gateway's MCP endpoint.
GATEWAY_URL = os.getenv("GATEWAY_URL")
if not GATEWAY_URL:
    raise ValueError("GATEWAY_URL environment variable is required")


def _create_streamable_http_transport(user_jwt=None):
    """
    Create HTTP transport with user JWT for Gateway authentication.

    The transport uses HTTP with Server-Sent Events (SSE) for streaming responses.
    This is the "streamable HTTP" variant of MCP transport.

    Authentication Flow:
    1. User JWT is added to Authorization header
    2. Gateway receives request and validates JWT (CUSTOM_JWT authorizer)
    3. If valid, Gateway forwards request to target with federated JWT
    4. Target (Lambda) receives the original user's JWT

    Args:
        user_jwt: The user's JWT token (without 'Bearer ' prefix).
                  If None, requests will fail authentication at the Gateway.

    Returns:
        A transport function that creates the HTTP connection to the Gateway.

    Note:
        The transport is a callable that returns a context manager.
        This allows lazy connection establishment.
    """
    headers = {}

    # Add user JWT for authentication
    # The Gateway expects: Authorization: Bearer <token>
    if user_jwt:
        headers["Authorization"] = f"Bearer {user_jwt}"

    # streamablehttp_client returns a transport factory
    # It will establish the connection when used in a context manager
    return streamablehttp_client(GATEWAY_URL, headers=headers)


def get_streamable_http_mcp_client(user_jwt=None) -> MCPClient:
    """
    Create an MCP Client connected to the AgentCore Gateway.

    This is the main entry point for connecting to the Gateway.
    The returned client can:
    - List available tools (list_tools_sync)
    - Call tools (call_tool_sync)
    - Be used as a context manager for connection lifecycle

    Usage:
        ```python
        client = get_streamable_http_mcp_client(user_jwt="eyJ...")

        with client as c:
            # Discover available tools
            tools = c.list_tools_sync()

            # Call a tool
            result = c.call_tool_sync("getUserProfile", {})
        ```

    Authentication Architecture:
    ---------------------------
    The MCP Client itself doesn't validate JWTs - it just passes them along.
    The validation and federation happens in layers:

    1. Agent → Gateway: JWT in Authorization header
    2. Gateway: Validates JWT using CUSTOM_JWT authorizer (checks Okta JWKS)
    3. Gateway → Target: Federates validated JWT (USER_FEDERATION)
    4. Target (Lambda): Receives and can use the JWT for user identification

    Args:
        user_jwt: The user's JWT token for authentication.
                  This token will be forwarded through the entire chain.

    Returns:
        MCPClient: Configured client ready to connect to the Gateway.

    Raises:
        ConnectionError: If Gateway is unreachable
        AuthenticationError: If JWT is invalid or expired
    """
    # MCPClient takes a transport factory (callable that returns transport)
    # This allows the client to manage connection lifecycle properly
    return MCPClient(lambda: _create_streamable_http_transport(user_jwt))

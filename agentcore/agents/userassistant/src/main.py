"""
AgentCore User Assistant Agent
==============================

This module implements an AI-powered user assistant using AWS Bedrock AgentCore.
It demonstrates how to build an agentic AI application with USER_FEDERATION,
allowing the agent to access user-specific data using the original user's
authentication context.

Key Concepts:
-------------
1. AgentCore Runtime: AWS-managed service that hosts and executes agents
2. Strands Framework: Python library for building AI agents with tool use
3. MCP (Model Context Protocol): Standard for connecting AI agents to tools/APIs
4. USER_FEDERATION: Pattern where the user's JWT flows through the entire chain

How USER_FEDERATION Works:
-------------------------
1. User logs in via Okta, gets JWT token
2. Frontend sends message + JWT to Backend
3. Backend forwards JWT to AgentCore Runtime
4. Runtime validates JWT and passes it to this agent via context.request_headers
5. Agent extracts JWT and passes it to MCP Gateway
6. Gateway validates JWT (CUSTOM_JWT authorizer) and federates it to Lambda
7. Lambda receives the original user's JWT and returns user-specific data

This ensures:
- Agent only accesses data the user is authorized to see
- All actions are audited under the user's identity
- No shared service accounts with broad permissions

Environment Variables:
---------------------
- GATEWAY_URL: MCP Gateway endpoint URL (required)
- LOG_LEVEL: Logging verbosity (DEBUG, INFO, WARNING, ERROR). Default: INFO
"""

from strands import Agent
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from mcp_client.client import get_streamable_http_mcp_client, GATEWAY_URL
from model.load import load_model
import logging
import uuid
import os

# =============================================================================
# Logging Configuration
# =============================================================================
logging.basicConfig(
    level=os.getenv('LOG_LEVEL', 'INFO').upper(),
    format='%(asctime)s %(levelname)s %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# =============================================================================
# AgentCore Application
# =============================================================================
# BedrockAgentCoreApp is the main application class that handles:
# - Agent lifecycle management
# - Request routing
# - Context injection (request headers, session info)
# - Response streaming
app = BedrockAgentCoreApp()


# =============================================================================
# Agent Entrypoint
# =============================================================================
@app.entrypoint
async def invoke(payload, context):
    """
    Main entrypoint for the AgentCore agent.

    This function is called by the AgentCore Runtime for each user request.
    It demonstrates the complete flow of:
    1. Extracting JWT from request context
    2. Connecting to MCP Gateway with user authentication
    3. Creating an AI agent with access to secured tools
    4. Processing user input and streaming response

    Args:
        payload: Request payload containing:
            - prompt: User's message/question
            - inputText: Alternative field for user input
            - input: Another alternative field

        context: AgentCore context containing:
            - request_id: Unique identifier for this request
            - request_headers: HTTP headers including Authorization
            - session_id: Conversation session identifier

    Yields:
        str: Agent response text (streamed)

    Raises:
        Exception: If agent processing fails
    """
    # =========================================================================
    # Step 1: Generate or extract request ID for tracing
    # =========================================================================
    request_id = getattr(context, 'request_id', None) or str(uuid.uuid4())

    # Debug logging to understand context structure (helpful during development)
    logger.info(f"Context attributes: {[attr for attr in dir(context) if not attr.startswith('_')]}")
    logger.info(f"Context type: {type(context)}")

    # =========================================================================
    # Step 2: Extract JWT token from request headers
    # =========================================================================
    # The JWT is passed by the Backend in the Authorization header.
    # AgentCore Runtime makes it available via context.request_headers.
    headers = {}
    if hasattr(context, 'request_headers') and context.request_headers:
        rh = context.request_headers
        logger.info(f"request_headers type: {type(rh)}, value: {rh}")
        # Handle both dict and Pydantic model formats
        headers = rh if isinstance(rh, dict) else (rh.model_dump() if hasattr(rh, 'model_dump') else {})
    else:
        logger.warning(f"No request_headers in context. Has attr: {hasattr(context, 'request_headers')}")

    # Extract Bearer token (handles both 'Authorization' and 'authorization')
    auth_header = headers.get('Authorization', '') or headers.get('authorization', '')
    user_jwt = auth_header[7:] if auth_header.startswith('Bearer ') else (auth_header or None)

    # =========================================================================
    # Step 3: Decode JWT to get user identity (for logging)
    # =========================================================================
    # We decode the JWT payload to get the user's subject ID for logging.
    # Note: We don't validate the signature here - that's done by API Gateway.
    user_id = 'unknown'
    if user_jwt:
        try:
            import base64
            import json
            # JWT structure: header.payload.signature (base64url encoded)
            payload_part = user_jwt.split('.')[1]
            # Add padding for base64 decoding
            payload_part += '=' * (4 - len(payload_part) % 4)
            jwt_payload = json.loads(base64.urlsafe_b64decode(payload_part))
            user_id = jwt_payload.get('sub', 'unknown')
        except Exception:
            pass
    else:
        logger.warning("No JWT token in request headers")

    # =========================================================================
    # Step 4: Extract user input from payload
    # =========================================================================
    # Support multiple field names for flexibility
    user_input = payload.get("prompt") or payload.get("inputText") or payload.get("input")
    if not user_input:
        logger.error(f"No input provided for request {request_id[:8]}")
        yield "Error: No input provided"
        return

    logger.info(f"Processing request {request_id[:8]} for user {user_id}")

    # =========================================================================
    # Step 5: Connect to MCP Gateway
    # =========================================================================
    # The MCP Gateway provides access to tools (APIs) that the agent can call.
    # We pass the user's JWT so the Gateway can authenticate and federate it.
    gateway_host = GATEWAY_URL.split('/')[2] if '/' in GATEWAY_URL else GATEWAY_URL
    logger.info(f"Connecting to gateway {gateway_host}")

    mcp_client = get_streamable_http_mcp_client(user_jwt=user_jwt)

    # =========================================================================
    # Step 6: Create and run the AI agent
    # =========================================================================
    try:
        # The MCP client is a context manager that handles connection lifecycle
        with mcp_client as client:
            # Discover available tools from the Gateway
            tools = client.list_tools_sync()
            tool_names = [getattr(t, 'name', getattr(t, 'tool_name', type(t).__name__)) for t in tools]
            logger.info(f"Loaded {len(tools)} tools: {', '.join(tool_names)}")

            # Create the AI agent with:
            # - model: The LLM to use (Claude via Bedrock)
            # - system_prompt: Instructions for the agent's behavior
            # - tools: Available tools the agent can call
            agent = Agent(
                model=load_model(),
                system_prompt="""You are a helpful user assistant with access to user profile data.

                                Available tools:
                                - getUserProfileComplete: Use for general questions or when multiple data types are needed
                                - getUserBasicInfo: Use for identity, account, or personal info questions
                                - getUserConversations: Use for questions about past interactions or history
                                - getUserFoodPreferences: Use for food or dining related questions (supports season filter)

                                Guidelines:
                                - For specific questions, prefer granular tools to reduce data fetched
                                - For broad questions like "tell me about myself", use getUserProfileComplete
                                - All tools use USER_FEDERATION for secure, user-specific data access
                                - Always personalize responses based on the retrieved profile data
                                """,
                tools=tools
            )

            # Stream the agent's response
            # The agent will:
            # 1. Analyze the user's input
            # 2. Decide which tool(s) to call (if any)
            # 3. Call tools via MCP Gateway (with JWT federation)
            # 4. Generate a response based on tool results
            stream = agent.stream_async(user_input)
            complete_response = ""

            async for event in stream:
                if "data" in event and isinstance(event["data"], str):
                    complete_response += event["data"]

            logger.info(f"Completed request {request_id[:8]}, response length {len(complete_response)}")
            yield complete_response

    except Exception as e:
        logger.error(f"Failed to process request {request_id[:8]}: {e}")
        raise


# =============================================================================
# Application Entry Point
# =============================================================================
# When deployed to AgentCore, the runtime calls app.run() to start the agent.
# This handles the HTTP server and request routing automatically.
if __name__ == "__main__":
    app.run()

"""
Bedrock Model Configuration
===========================

This module configures the AI model used by the agent. It uses Amazon Bedrock
to access Claude models without managing infrastructure.

Amazon Bedrock Overview:
-----------------------
Bedrock is a fully managed service that provides access to foundation models
(FMs) from leading AI companies. Key benefits:
- No infrastructure management
- Pay-per-use pricing
- Built-in security and compliance
- Integration with AWS services

Model Selection:
---------------
We use Claude Sonnet 4.5, a state-of-the-art model from Anthropic that excels at:
- Following complex instructions
- Tool/function calling
- Reasoning and analysis
- Natural conversation

Global Inference Profiles:
-------------------------
The "global." prefix enables cross-region inference, which:
- Automatically routes to the nearest available region
- Provides higher availability
- May offer better latency for global users

Without "global.", requests would only go to a single region.

Authentication:
--------------
Bedrock uses IAM authentication. When running in AgentCore:
1. The agent has an IAM execution role
2. The role has permissions to invoke Bedrock models
3. boto3 automatically uses the role's credentials

No API keys or explicit credentials are needed in the code.

Reference:
- Bedrock Model IDs: https://docs.aws.amazon.com/bedrock/latest/userguide/model-ids.html
- Inference Profiles: https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles-support.html
"""

from strands.models import BedrockModel

# =============================================================================
# Model Configuration
# =============================================================================
# Model ID format: [global.]<provider>.<model-name>-<version>
#
# - global.: Optional prefix for cross-region inference
# - anthropic: The model provider (Anthropic)
# - claude-sonnet-4-5: The model family and variant
# - 20250929: Version date
# - v1:0: Version number
MODEL_ID = "global.anthropic.claude-sonnet-4-5-20250929-v1:0"


def load_model() -> BedrockModel:
    """
    Create and return a Bedrock model client.

    The BedrockModel class from Strands handles:
    - AWS credential management (via IAM role)
    - Request formatting for the Bedrock API
    - Response parsing
    - Streaming support
    - Tool/function calling

    Returns:
        BedrockModel: Configured model client ready for inference.

    Example:
        ```python
        model = load_model()

        # Simple completion
        response = model.complete("Hello, world!")

        # With tools (function calling)
        response = model.complete(
            "What's the weather?",
            tools=[weather_tool]
        )
        ```

    Note:
        The model is stateless - each call is independent.
        Conversation history must be managed by the caller (the Agent class).
    """
    return BedrockModel(model_id=MODEL_ID)

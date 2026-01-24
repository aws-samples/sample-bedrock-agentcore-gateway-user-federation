#!/usr/bin/env python3
"""
Direct test of AgentCore agent with JWT token bypassing agentcore CLI

Usage:
    export AGENT_ARN=arn:aws:bedrock-agentcore:us-east-1:ACCOUNT_ID:runtime/AGENT_ID
    python test-agent.py <JWT_TOKEN>
"""
import boto3
import json
import os
import sys

# Your JWT token
TOKEN = sys.argv[1] if len(sys.argv) > 1 else None

if not TOKEN:
    print("Usage: python test-agent.py <JWT_TOKEN>")
    print("       Set AGENT_ARN environment variable first")
    sys.exit(1)

# Agent details from environment
AGENT_ARN = os.getenv("AGENT_ARN")
if not AGENT_ARN:
    print("Error: AGENT_ARN environment variable is required")
    print("Example: export AGENT_ARN=arn:aws:bedrock-agentcore:us-east-1:123456789012:runtime/my-agent")
    sys.exit(1)

REGION = os.getenv("AWS_REGION", "us-east-1")

# Create client
client = boto3.client('bedrock-agent-runtime', region_name=REGION)

# Prepare request
payload = {
    "prompt": "Tell me about my profile"
}

try:
    print("Invoking agent with JWT authentication...")
    print(f"Agent ARN: {AGENT_ARN}")
    print(f"Token length: {len(TOKEN)}")
    print(f"Token preview: {TOKEN[:50]}...")
    print()

    # Invoke agent with custom headers
    response = client.invoke_agent(
        agentId=AGENT_ARN.split('/')[-1],
        agentAliasId='DEFAULT',
        sessionId='test-session-' + str(hash(TOKEN))[:8],
        inputText=payload['prompt'],
        # Pass JWT token - try different header formats
        customHeaders={
            'Authorization': f'Bearer {TOKEN}',
        }
    )

    print("✅ Request sent successfully!")
    print("\nAgent response:")
    print("-" * 80)

    # Stream response
    event_stream = response['completion']
    for event in event_stream:
        if 'chunk' in event:
            chunk = event['chunk']
            if 'bytes' in chunk:
                text = chunk['bytes'].decode('utf-8')
                print(text, end='', flush=True)

    print()
    print("-" * 80)

except Exception as e:
    print(f"❌ Error: {e}")
    print(f"\nError type: {type(e).__name__}")
    if hasattr(e, 'response'):
        print(f"Response: {e.response}")
    sys.exit(1)

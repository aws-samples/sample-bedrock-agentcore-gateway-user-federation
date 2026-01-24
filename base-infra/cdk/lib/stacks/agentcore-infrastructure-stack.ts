/**
 * AgentCore Infrastructure Stack
 * ==============================
 *
 * This stack creates the AWS Bedrock AgentCore infrastructure that powers the AI agent.
 * It is the most critical stack for the USER_FEDERATION pattern, enabling the agent
 * to access user-specific data using the original user's authentication context.
 *
 * Key Components Created:
 * ----------------------
 * 1. AgentCore Gateway - MCP server that exposes APIs as tools for the agent
 * 2. AgentCore Runtime - Hosts and executes the AI agent
 * 3. Interceptor Lambda - Processes requests before they reach the Gateway
 * 4. IAM Roles - Permissions for Gateway, Runtime, and Lambda
 *
 * USER_FEDERATION Flow:
 * --------------------
 * 1. User authenticates with Okta, gets JWT token
 * 2. Backend forwards JWT to AgentCore Runtime
 * 3. Runtime validates JWT and passes it to the Agent
 * 4. Agent calls tools via MCP Gateway with the JWT
 * 5. Gateway validates JWT (CUSTOM_JWT authorizer) and federates it to targets
 * 6. Lambda target receives the original user's JWT
 *
 * This ensures the agent only accesses data the user is authorized to see.
 *
 * CDK Construct Levels:
 * --------------------
 * - L1 (CfnGateway): Low-level CloudFormation resource, used for Gateway
 *   because L2 construct doesn't support all features yet
 * - L2 (Runtime from alpha): Higher-level construct with sensible defaults
 *
 * Dependencies:
 * ------------
 * - Requires API stack to be deployed first (needs httpApiUrl)
 * - Gateway Target must be created separately via CLI (not supported in CFN)
 */

import * as cdk from 'aws-cdk-lib/core';
import { Construct } from 'constructs';
import * as bedrockagentcore from 'aws-cdk-lib/aws-bedrockagentcore';
import * as bedrockagentcoreAlpha from '@aws-cdk/aws-bedrock-agentcore-alpha';
import * as ecrAssets from 'aws-cdk-lib/aws-ecr-assets';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as path from 'path';
import { InterceptorLambda } from '../constructs/interceptor-lambda';
import { AppConfig } from '../config/app-config';

export interface AgentCoreInfrastructureStackProps extends cdk.StackProps {
  config: AppConfig;
  /** URL of the HTTP API Gateway (from API stack) - used for Gateway Target */
  httpApiUrl: string;
}

export class AgentCoreInfrastructureStack extends cdk.Stack {
  /** ARN of the Interceptor Lambda function */
  public readonly interceptorLambdaArn: string;
  /** ARN of the IAM role used by the Gateway */
  public readonly gatewayExecutionRoleArn: string;
  /** Unique identifier of the Gateway */
  public readonly gatewayId: string;
  /** MCP endpoint URL for the Gateway (used by agent to connect) */
  public readonly gatewayUrl: string;
  /** ARN of the AgentCore Runtime */
  public readonly runtimeArn: string;
  /** HTTP endpoint URL for invoking the Runtime */
  public readonly runtimeEndpointUrl: string;

  constructor(scope: Construct, id: string, props: AgentCoreInfrastructureStackProps) {
    super(scope, id, props);

    const { config, httpApiUrl } = props;
    const gatewayName = `${config.appName}-gateway`;

    // =========================================================================
    // Interceptor Lambda
    // =========================================================================
    // The Interceptor Lambda is invoked by the Gateway before processing requests.
    // It can modify requests, add headers, validate tokens, or implement custom logic.
    // In this project, it logs requests for debugging and passes them through.
    const interceptorLambda = new InterceptorLambda(this, 'InterceptorLambda', {
      appName: config.appName,
    });

    this.interceptorLambdaArn = interceptorLambda.function.functionArn;
    this.gatewayExecutionRoleArn = interceptorLambda.gatewayExecutionRole.roleArn;

    // =========================================================================
    // AgentCore Gateway (L1 Construct)
    // =========================================================================
    // The Gateway is the MCP (Model Context Protocol) server that:
    // - Exposes secured APIs as tools the agent can call
    // - Validates JWT tokens using CUSTOM_JWT authorizer
    // - Federates validated JWTs to Lambda targets (USER_FEDERATION)
    //
    // We use L1 (CfnGateway) because the L2 construct doesn't yet support
    // all configuration options like interceptors and protocol configuration.
    const gateway = new bedrockagentcore.CfnGateway(this, 'Gateway', {
      name: gatewayName,

      // IAM role the Gateway assumes to invoke Lambda targets and write logs
      roleArn: interceptorLambda.gatewayExecutionRole.roleArn,

      // -----------------------------------------------------------------------
      // CUSTOM_JWT Authorizer Configuration
      // -----------------------------------------------------------------------
      // This is the key to USER_FEDERATION. The Gateway validates incoming JWTs
      // against Okta's OIDC discovery endpoint before allowing tool calls.
      //
      // The discovery URL points to Okta's well-known configuration which contains:
      // - jwks_uri: URL to fetch public keys for signature verification
      // - issuer: Expected token issuer
      // - supported algorithms, claims, etc.
      authorizerType: 'CUSTOM_JWT',
      authorizerConfiguration: {
        customJwtAuthorizer: {
          // Okta OIDC discovery endpoint - Gateway fetches JWKS from here
          discoveryUrl: `${config.oktaIssuer}/.well-known/openid-configuration`,

          // Allowed audience claims - tokens must have one of these in 'aud' claim
          // 'api://default' is Okta's default API audience
          allowedAudience: [config.oktaClientId, 'api://default'],

          // Allowed client IDs - tokens must be issued to one of these clients
          allowedClients: [config.oktaClientId],
        },
      },

      // -----------------------------------------------------------------------
      // MCP Protocol Configuration
      // -----------------------------------------------------------------------
      // MCP (Model Context Protocol) is the standard for agent-tool communication.
      // The Gateway acts as an MCP server, exposing tools defined in Gateway Targets.
      protocolType: 'MCP',
      protocolConfiguration: {
        mcp: {
          // MCP protocol version - must match what the client (agent) supports
          supportedVersions: ['2025-03-26'],

          // Search type for tool discovery
          // SEMANTIC: Uses embeddings for fuzzy matching (better for natural language)
          // KEYWORD: Exact string matching
          searchType: 'SEMANTIC',
        },
      },

      // -----------------------------------------------------------------------
      // Interceptor Configuration
      // -----------------------------------------------------------------------
      // Interceptors allow custom request/response processing.
      // They're invoked at specific points in the request lifecycle.
      interceptorConfigurations: [
        {
          interceptor: {
            lambda: {
              arn: interceptorLambda.function.functionArn,
            },
          },
          // When to invoke the interceptor:
          // - REQUEST: Before processing the request
          // - RESPONSE: After getting response from target
          // - BOTH: At both points
          interceptionPoints: ['REQUEST'],

          // What to pass to the interceptor
          inputConfiguration: {
            // Pass original request headers (including Authorization with JWT)
            passRequestHeaders: true,
          },
        },
      ],

      // Exception detail level in logs (DEBUG for development, ERROR for production)
      exceptionLevel: 'DEBUG',
    });

    this.gatewayId = gateway.attrGatewayIdentifier;
    this.gatewayUrl = gateway.attrGatewayUrl;

    // =========================================================================
    // AgentCore Runtime (L2 Alpha Construct)
    // =========================================================================
    // The Runtime hosts and executes the AI agent. It:
    // - Builds and deploys the agent container from source
    // - Manages agent lifecycle and scaling
    // - Handles JWT validation for agent invocations
    // - Passes request context (headers, session) to the agent
    //
    // We use the alpha L2 construct which provides a higher-level API
    // with sensible defaults and type safety.
    const runtimeName = `${config.appName.replace(/-/g, '_')}_Agent`;

    const runtime = new bedrockagentcoreAlpha.Runtime(this, 'Runtime', {
      runtimeName,
      description: 'User Assistant Agent with MCP Gateway integration',

      // -----------------------------------------------------------------------
      // Agent Container Configuration
      // -----------------------------------------------------------------------
      // The agent code is built into a Docker container and pushed to ECR.
      // AgentCore pulls this container when scaling the agent.
      agentRuntimeArtifact: bedrockagentcoreAlpha.AgentRuntimeArtifact.fromAsset(
        // Path to agent source code (relative to this file)
        path.join(__dirname, '../../../../agentcore/agents/userassistant'),
        {
          // ARM64 for better price/performance on Graviton processors
          platform: ecrAssets.Platform.LINUX_ARM64,
        }
      ),

      // -----------------------------------------------------------------------
      // Runtime JWT Authorizer
      // -----------------------------------------------------------------------
      // The Runtime also validates JWTs before invoking the agent.
      // This is separate from Gateway auth - both validate independently.
      // This ensures only authenticated users can invoke the agent.
      authorizerConfiguration: bedrockagentcoreAlpha.RuntimeAuthorizerConfiguration.usingJWT(
        // OIDC discovery URL for JWT validation
        `${config.oktaIssuer}/.well-known/openid-configuration`,
        // Allowed clients (azp claim)
        [config.oktaClientId],
        // Allowed audiences (aud claim)
        [config.oktaClientId, 'api://default']
      ),

      // -----------------------------------------------------------------------
      // Request Header Passthrough
      // -----------------------------------------------------------------------
      // Headers to pass from the incoming request to the agent context.
      // This is how the agent receives the user's JWT for USER_FEDERATION.
      requestHeaderConfiguration: {
        // Authorization header contains: "Bearer <JWT>"
        // Agent extracts JWT and passes it to MCP Gateway
        allowlistedHeaders: ['Authorization'],
      },

      // -----------------------------------------------------------------------
      // Agent Environment Variables
      // -----------------------------------------------------------------------
      // These are available to the agent code at runtime.
      environmentVariables: {
        // Gateway URL for MCP tool calls (agent connects here)
        GATEWAY_URL: gateway.attrGatewayUrl,
        LOG_LEVEL: 'INFO',
      },

      // HTTP protocol for agent communication
      protocolConfiguration: bedrockagentcoreAlpha.ProtocolType.HTTP,
    });

    // Add an endpoint to expose the runtime for invocations
    const endpoint = runtime.addEndpoint(`${runtimeName}_Endpoint`);

    // =========================================================================
    // Bedrock Model Permissions
    // =========================================================================
    // The agent needs permission to invoke Bedrock models (Claude).
    // This policy is attached to the Runtime's execution role.
    const bedrockPolicy = new iam.ManagedPolicy(this, 'RuntimeBedrockManagedPolicy', {
      managedPolicyName: `${config.appName}-runtime-bedrock-access`,
      statements: [
        new iam.PolicyStatement({
          effect: iam.Effect.ALLOW,
          actions: [
            // Synchronous model invocation
            'bedrock:InvokeModel',
            // Streaming model invocation (for real-time responses)
            'bedrock:InvokeModelWithResponseStream',
          ],
          // '*' allows all models - can be restricted to specific model ARNs
          resources: ['*'],
        }),
      ],
    });

    // Output policy ARN for manual attachment if needed
    new cdk.CfnOutput(this, 'BedrockPolicyArn', {
      value: bedrockPolicy.managedPolicyArn,
      description: 'Bedrock access policy - will be auto-attached to runtime role',
    });

    this.runtimeArn = runtime.agentRuntimeArn;
    // Construct the invocation URL from the runtime ID
    this.runtimeEndpointUrl = `https://bedrock-agentcore.${this.region}.amazonaws.com/runtimes/${runtime.agentRuntimeId}/invocations`;

    // =========================================================================
    // Stack Outputs
    // =========================================================================
    // These outputs are used by other stacks and deployment scripts.

    new cdk.CfnOutput(this, 'InterceptorLambdaArn', {
      value: this.interceptorLambdaArn,
      description: 'Gateway Interceptor Lambda ARN',
      exportName: `${config.appName}-${config.environment}-InterceptorLambdaArn`,
    });

    new cdk.CfnOutput(this, 'GatewayExecutionRoleArn', {
      value: this.gatewayExecutionRoleArn,
      description: 'AgentCore Gateway Execution Role ARN',
      exportName: `${config.appName}-${config.environment}-GatewayExecutionRoleArn`,
    });

    new cdk.CfnOutput(this, 'GatewayId', {
      value: this.gatewayId,
      description: 'AgentCore Gateway ID',
      exportName: `${config.appName}-${config.environment}-GatewayId`,
    });

    new cdk.CfnOutput(this, 'GatewayUrl', {
      value: this.gatewayUrl,
      description: 'AgentCore Gateway URL',
      exportName: `${config.appName}-${config.environment}-GatewayUrl`,
    });

    new cdk.CfnOutput(this, 'GatewayLogGroup', {
      value: interceptorLambda.gatewayLogGroup.logGroupName,
      description: 'CloudWatch Log Group for Gateway logs',
    });

    new cdk.CfnOutput(this, 'RuntimeArn', {
      value: this.runtimeArn,
      description: 'AgentCore Runtime ARN',
      exportName: `${config.appName}-${config.environment}-RuntimeArn`,
    });

    new cdk.CfnOutput(this, 'RuntimeEndpointUrl', {
      value: this.runtimeEndpointUrl,
      description: 'AgentCore Runtime Endpoint URL',
      exportName: `${config.appName}-${config.environment}-RuntimeEndpointUrl`,
    });

    // =========================================================================
    // Gateway Target (Created via CLI)
    // =========================================================================
    // Gateway Targets define the APIs exposed as tools. They're created via CLI
    // because CloudFormation doesn't support all target features (like token-vault).
    //
    // The deploy.sh script creates the target using this command template.
    // It injects the OpenAPI schema which defines available endpoints/tools.
    const apiBaseUrl = httpApiUrl.endsWith('/') ? httpApiUrl.slice(0, -1) : httpApiUrl;

    new cdk.CfnOutput(this, 'CreateTargetCommand', {
      value: `agentcore gateway create-mcp-gateway-target --gateway-arn ${gateway.attrGatewayArn} --gateway-url ${gateway.attrGatewayUrl} --role-arn ${interceptorLambda.gatewayExecutionRole.roleArn} --name UserProfileAPI --target-type openApiSchema --target-payload '{"inlinePayload": "<SCHEMA_JSON>"}' --credentials '{"api_key": "dummy-value", "credential_location": "HEADER", "credential_parameter_name": "X-Dummy-Key"}' --region ${this.region}`,
      description: 'Run to create gateway target (see DEPLOYMENT.md for full command)',
    });
  }
}

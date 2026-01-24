/**
 * Interceptor Lambda Construct
 * ============================
 *
 * This construct creates the Lambda function that intercepts requests to the
 * AgentCore Gateway. Interceptors are a powerful pattern for adding custom
 * logic to the request/response flow.
 *
 * What is an Interceptor?
 * ----------------------
 * An interceptor is a Lambda function invoked by the Gateway at specific points:
 * - REQUEST: Before the Gateway processes the request (can modify/reject)
 * - RESPONSE: After getting a response from the target (can modify/log)
 *
 * Use Cases:
 * ---------
 * - Request logging and debugging
 * - Custom authentication/authorization
 * - Request transformation (add headers, modify body)
 * - Response filtering or enrichment
 * - Rate limiting or quota enforcement
 *
 * In This Project (Critical for USER_FEDERATION):
 * -----------------------------------------------
 * The interceptor performs JWT header injection for outbound API calls:
 * 1. Extracts the user's JWT from the incoming request context
 * 2. Injects it as 'Authorization: Bearer <token>' header
 * 3. Forwards to the downstream API (Lambda target)
 *
 * This is essential because the Gateway's CUSTOM_JWT authorizer validates
 * the token but doesn't automatically forward it to targets. The interceptor
 * bridges this gap, ensuring the user's JWT reaches the Secured API.
 *
 * IAM Roles Created:
 * -----------------
 * 1. Lambda Execution Role: Allows Lambda to write logs and traces
 * 2. Gateway Execution Role: Allows Gateway to invoke Lambda and write logs
 *
 * The Gateway Execution Role is especially important because it:
 * - Is assumed by the AgentCore Gateway service
 * - Grants permission to invoke this interceptor Lambda
 * - Grants permission to invoke Gateway Target Lambdas
 * - Grants permission to write CloudWatch logs
 */

import { Construct } from 'constructs';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as logs from 'aws-cdk-lib/aws-logs';
import { Duration, RemovalPolicy } from 'aws-cdk-lib/core';
import * as path from 'path';

export interface InterceptorLambdaProps {
  /** Application name used for naming resources */
  appName: string;
}

export class InterceptorLambda extends Construct {
  /** The Lambda function that intercepts Gateway requests */
  public readonly function: lambda.Function;
  /** CloudWatch log group for Lambda logs */
  public readonly logGroup: logs.LogGroup;
  /** CloudWatch log group for Gateway logs */
  public readonly gatewayLogGroup: logs.LogGroup;
  /** IAM role for Lambda execution */
  public readonly executionRole: iam.Role;
  /** IAM role for Gateway (assumed by bedrock-agentcore service) */
  public readonly gatewayExecutionRole: iam.Role;

  constructor(scope: Construct, id: string, props: InterceptorLambdaProps) {
    super(scope, id);

    const functionName = `${props.appName}-gateway-interceptor`;

    // =========================================================================
    // Lambda Execution Role
    // =========================================================================
    // This role is assumed by the Lambda function when it executes.
    // It needs permissions to write logs and X-Ray traces.
    this.executionRole = new iam.Role(this, 'ExecutionRole', {
      assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com'),
      description: 'Execution role for Gateway Interceptor Lambda',
      managedPolicies: [
        // Basic Lambda permissions (CloudWatch Logs)
        iam.ManagedPolicy.fromAwsManagedPolicyName('service-role/AWSLambdaBasicExecutionRole'),
        // X-Ray tracing permissions
        iam.ManagedPolicy.fromAwsManagedPolicyName('AWSXRayDaemonWriteAccess'),
      ],
    });

    // =========================================================================
    // Gateway Execution Role
    // =========================================================================
    // This role is assumed by the AgentCore Gateway service.
    // It's critical for the Gateway to function properly.
    //
    // Trust Policy: Only bedrock-agentcore.amazonaws.com can assume this role
    this.gatewayExecutionRole = new iam.Role(this, 'GatewayExecutionRole', {
      roleName: `${props.appName}-gateway-role`,
      assumedBy: new iam.ServicePrincipal('bedrock-agentcore.amazonaws.com'),
      description: 'Execution role for AgentCore Gateway',
    });

    // Permission to invoke Lambda functions (interceptors and targets)
    this.gatewayExecutionRole.addToPolicy(new iam.PolicyStatement({
      effect: iam.Effect.ALLOW,
      actions: ['lambda:InvokeFunction'],
      // '*' allows invoking any Lambda - can be restricted to specific ARNs
      resources: ['*'],
    }));

    // =========================================================================
    // Gateway CloudWatch Logs
    // =========================================================================
    // Dedicated log group for Gateway logs (separate from Lambda logs).
    // The Gateway logs request/response details, errors, and tool invocations.
    this.gatewayLogGroup = new logs.LogGroup(this, 'GatewayLogGroup', {
      logGroupName: `/aws/bedrock/agentcore/gateway/${props.appName}`,
      retention: logs.RetentionDays.TWO_WEEKS,
      removalPolicy: RemovalPolicy.DESTROY,
    });

    // Permission to write logs to CloudWatch
    this.gatewayExecutionRole.addToPolicy(new iam.PolicyStatement({
      effect: iam.Effect.ALLOW,
      actions: [
        'logs:CreateLogGroup',
        'logs:CreateLogStream',
        'logs:PutLogEvents',
        'logs:DescribeLogGroups',
        'logs:DescribeLogStreams',
      ],
      resources: [
        this.gatewayLogGroup.logGroupArn,
        `${this.gatewayLogGroup.logGroupArn}:*`,
        // Also allow logging to AgentCore's default log groups
        'arn:aws:logs:*:*:log-group:/aws/bedrock/agentcore/*',
      ],
    }));

    // =========================================================================
    // X-Ray Tracing for Gateway
    // =========================================================================
    // X-Ray provides distributed tracing across all services.
    // This helps debug request flow through Gateway → Target → Lambda.
    this.gatewayExecutionRole.addToPolicy(new iam.PolicyStatement({
      effect: iam.Effect.ALLOW,
      actions: [
        'xray:PutTraceSegments',
        'xray:PutTelemetryRecords',
        'xray:GetSamplingRules',
        'xray:GetSamplingTargets',
        'xray:GetSamplingStatisticSummaries',
      ],
      resources: ['*'],
    }));

    // =========================================================================
    // Gateway Credential Permissions
    // =========================================================================
    // The Gateway needs these permissions to handle credentials for targets.
    // Even though we use USER_FEDERATION (not API keys), these are required
    // for the credential provider to initialize properly.
    this.gatewayExecutionRole.addToPolicy(new iam.PolicyStatement({
      effect: iam.Effect.ALLOW,
      actions: [
        // Get access tokens for workload identity
        'bedrock-agentcore:GetWorkloadAccessToken',
        // Get credentials for agent invocations
        'bedrock-agentcore:GetAgentCredential',
        // Get API keys from token vault (required even if not used)
        'bedrock-agentcore:GetResourceApiKey',
        // Access secrets (if using Secrets Manager for credentials)
        'secretsmanager:GetSecretValue',
      ],
      resources: ['*'],
    }));

    // =========================================================================
    // Lambda Log Group
    // =========================================================================
    // Separate log group for the interceptor Lambda's own logs.
    this.logGroup = new logs.LogGroup(this, 'LogGroup', {
      logGroupName: `/aws/lambda/${functionName}`,
      retention: logs.RetentionDays.TWO_WEEKS,
      removalPolicy: RemovalPolicy.DESTROY,
    });

    // =========================================================================
    // Interceptor Lambda Function
    // =========================================================================
    // This Lambda is invoked by the Gateway for each request.
    // It receives the request context and can modify or reject requests.
    this.function = new lambda.Function(this, 'Function', {
      functionName,
      runtime: lambda.Runtime.PYTHON_3_11,
      handler: 'index.lambda_handler',
      // Source code is in base-infra/cdk/lambda/interceptor/
      code: lambda.Code.fromAsset(path.join(__dirname, '../../lambda/interceptor')),
      timeout: Duration.seconds(30),
      memorySize: 128,
      role: this.executionRole,
      // Enable X-Ray tracing for debugging
      tracing: lambda.Tracing.ACTIVE,
      logGroup: this.logGroup,
      environment: {
        LOG_LEVEL: 'INFO',
      },
    });

    // =========================================================================
    // Gateway Permission to Invoke Lambda
    // =========================================================================
    // Resource-based policy allowing the AgentCore service to invoke this Lambda.
    // This is in addition to the IAM role policy (belt and suspenders approach).
    this.function.addPermission('AllowGatewayInvoke', {
      principal: new iam.ServicePrincipal('bedrock-agentcore.amazonaws.com'),
      action: 'lambda:InvokeFunction',
    });
  }
}

/**
 * Secured API Lambda Construct
 * ============================
 *
 * This construct creates the Lambda function that serves the Secured API.
 * It provides user-specific data endpoints that are protected by JWT authentication.
 *
 * Role in USER_FEDERATION:
 * -----------------------
 * This Lambda is the final destination for federated requests:
 * 1. User authenticates with Okta
 * 2. Agent calls Gateway tool with user's JWT
 * 3. Gateway validates JWT and federates it to this Lambda
 * 4. Lambda receives the original user's JWT and returns their data
 *
 * The Lambda extracts user identity from the JWT claims (validated by API Gateway)
 * and returns only data belonging to that user.
 *
 * API Endpoints:
 * -------------
 * - GET /api/health - Health check (no auth)
 * - GET /api/user/profile - Basic user profile
 * - GET /api/user/conversations - User's conversation history
 * - GET /api/user/food-preferences - User's food preferences
 * - GET /api/user/complete - Complete user profile (all data)
 *
 * Lambda Configuration:
 * --------------------
 * - Runtime: Python 3.11 (for performance and modern features)
 * - Memory: 512MB (adequate for Flask + data processing)
 * - Timeout: 30 seconds (API calls should complete quickly)
 * - Tracing: X-Ray enabled for debugging
 *
 * Code Packaging:
 * --------------
 * The Lambda code is packaged from api/lambda-package/ which contains:
 * - Python dependencies (installed by deploy.sh)
 * - Flask application (api.py)
 * - Lambda handler (lambda_handler.py)
 * - User database (user_database.py)
 */

import { Construct } from 'constructs';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as logs from 'aws-cdk-lib/aws-logs';
import { Duration, RemovalPolicy } from 'aws-cdk-lib/core';
import * as path from 'path';

export interface SecuredApiLambdaProps {
  /** Application name for resource naming */
  appName: string;
  /** Okta domain (e.g., domain.okta.com) */
  oktaDomain: string;
  /** Okta client ID */
  oktaClientId: string;
  /** Okta issuer URL */
  oktaIssuer: string;
  /** Allowed CORS origins */
  allowedOrigins: string[];
  /** Log level (DEBUG, INFO, WARNING, ERROR) */
  logLevel: string;
}

export class SecuredApiLambda extends Construct {
  /** The Lambda function serving the API */
  public readonly function: lambda.Function;
  /** CloudWatch log group for Lambda logs */
  public readonly logGroup: logs.LogGroup;
  /** IAM execution role for the Lambda */
  public readonly executionRole: iam.Role;

  constructor(scope: Construct, id: string, props: SecuredApiLambdaProps) {
    super(scope, id);

    const functionName = `${props.appName}-secured-api`;

    // =========================================================================
    // Lambda Execution Role
    // =========================================================================
    // This role is assumed by the Lambda function when it executes.
    // It grants permissions for:
    // - CloudWatch Logs (write application logs)
    // - X-Ray (write trace data for debugging)
    this.executionRole = new iam.Role(this, 'ExecutionRole', {
      assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com'),
      description: 'Execution role for Secured API Lambda',
      managedPolicies: [
        // Basic Lambda permissions: create log streams, put log events
        iam.ManagedPolicy.fromAwsManagedPolicyName('service-role/AWSLambdaBasicExecutionRole'),
        // X-Ray tracing permissions for distributed tracing
        iam.ManagedPolicy.fromAwsManagedPolicyName('AWSXRayDaemonWriteAccess'),
      ],
    });

    // =========================================================================
    // Log Group
    // =========================================================================
    // Dedicated log group for Lambda application logs.
    // Using a custom log group allows:
    // - Custom retention period (vs default never-expire)
    // - Easier log management and cleanup
    // - Separate billing visibility
    this.logGroup = new logs.LogGroup(this, 'LogGroup', {
      logGroupName: `/aws/lambda/${functionName}`,
      retention: logs.RetentionDays.TWO_WEEKS,  // Adjust based on compliance needs
      removalPolicy: RemovalPolicy.DESTROY,     // Delete logs when stack is destroyed
    });

    // =========================================================================
    // Lambda Function
    // =========================================================================
    // The main Lambda function that handles API requests.
    this.function = new lambda.Function(this, 'Function', {
      functionName,

      // Python 3.11 runtime - latest Python with Lambda support
      runtime: lambda.Runtime.PYTHON_3_11,

      // Handler format: <file>.<function>
      // lambda_handler.py contains lambda_handler() function
      handler: 'lambda_handler.lambda_handler',

      // Code location: pre-packaged directory with dependencies
      // deploy.sh builds this package before CDK deployment
      code: lambda.Code.fromAsset(path.join(__dirname, '../../../../api/lambda-package')),

      // Timeout: Maximum execution time
      // 30 seconds is generous for API calls; most complete in <1 second
      timeout: Duration.seconds(30),

      // Memory: Also affects CPU allocation (more memory = more CPU)
      // 512MB is sufficient for Flask + JSON processing
      memorySize: 512,

      // IAM role for permissions
      role: this.executionRole,

      // X-Ray tracing for distributed debugging
      // Shows request flow through API Gateway → Lambda
      tracing: lambda.Tracing.ACTIVE,

      // Send logs to our custom log group
      logGroup: this.logGroup,

      // Environment variables available to the Lambda code
      // These are accessed via os.getenv() in Python
      environment: {
        // Logging verbosity (DEBUG shows detailed request info)
        LOG_LEVEL: props.logLevel,

        // Okta configuration for JWT validation context
        // Note: Actual JWT validation is done by API Gateway
        // These are used for logging and debugging
        OKTA_DOMAIN: props.oktaDomain,
        OKTA_CLIENT_ID: props.oktaClientId,
        OKTA_ISSUER: props.oktaIssuer,

        // CORS allowed origins (comma-separated)
        // Used by Flask-CORS for additional CORS handling
        ALLOWED_ORIGINS: props.allowedOrigins.join(','),
      },
    });
  }
}

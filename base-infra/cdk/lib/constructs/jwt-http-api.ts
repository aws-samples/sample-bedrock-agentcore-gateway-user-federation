/**
 * JWT HTTP API Construct
 * ======================
 *
 * This construct creates an AWS API Gateway HTTP API with JWT authorization.
 * It serves as the entry point for the Secured API, validating Okta tokens
 * before requests reach the Lambda function.
 *
 * Why HTTP API (v2) instead of REST API (v1)?
 * ------------------------------------------
 * - Lower latency (~10ms vs ~30ms)
 * - Lower cost (~70% cheaper)
 * - Native JWT authorizer (no Lambda authorizer needed)
 * - Simpler configuration
 * - Automatic CORS preflight handling
 *
 * JWT Authorization Flow:
 * ----------------------
 * 1. Client sends request with: Authorization: Bearer <JWT>
 * 2. API Gateway extracts JWT from Authorization header
 * 3. API Gateway validates JWT:
 *    - Fetches JWKS (public keys) from Okta
 *    - Verifies signature
 *    - Checks expiration (exp claim)
 *    - Validates issuer (iss claim)
 *    - Validates audience (aud claim)
 * 4. If valid, request proceeds to Lambda integration
 * 5. If invalid, returns 401 Unauthorized
 *
 * CORS (Cross-Origin Resource Sharing):
 * ------------------------------------
 * The API is called from a frontend on a different domain (CloudFront).
 * CORS headers must be configured to allow cross-origin requests.
 *
 * Access Logging:
 * --------------
 * All requests are logged to CloudWatch with detailed JSON format.
 * This is essential for debugging authentication issues.
 */

import { Construct } from 'constructs';
import * as apigatewayv2 from 'aws-cdk-lib/aws-apigatewayv2';
import * as apigatewayv2Integrations from 'aws-cdk-lib/aws-apigatewayv2-integrations';
import * as apigatewayv2Authorizers from 'aws-cdk-lib/aws-apigatewayv2-authorizers';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as logs from 'aws-cdk-lib/aws-logs';
import * as iam from 'aws-cdk-lib/aws-iam';
import { Duration, RemovalPolicy } from 'aws-cdk-lib/core';

export interface JwtHttpApiProps {
  /** Application name for resource naming */
  appName: string;
  /** Okta issuer URL (e.g., https://domain.okta.com/oauth2/default) */
  oktaIssuer: string;
  /** Okta client ID for audience validation */
  oktaClientId: string;
  /** Allowed CORS origins (e.g., ['https://example.com']) */
  allowedOrigins: string[];
  /** Lambda function to handle API requests */
  lambdaFunction: lambda.IFunction;
}

export class JwtHttpApi extends Construct {
  /** The HTTP API Gateway */
  public readonly httpApi: apigatewayv2.HttpApi;
  /** CloudWatch log group for access logs */
  public readonly logGroup: logs.LogGroup;

  constructor(scope: Construct, id: string, props: JwtHttpApiProps) {
    super(scope, id);

    const apiName = `${props.appName}-api`;

    // =========================================================================
    // Access Log Group
    // =========================================================================
    // All API requests are logged here in JSON format.
    // Useful for debugging, security auditing, and monitoring.
    this.logGroup = new logs.LogGroup(this, 'LogGroup', {
      logGroupName: `/aws/apigateway/${apiName}`,
      retention: logs.RetentionDays.TWO_WEEKS,
      removalPolicy: RemovalPolicy.DESTROY,
    });

    // Grant API Gateway permission to write to the log group
    this.logGroup.grantWrite(new iam.ServicePrincipal('apigateway.amazonaws.com'));

    // =========================================================================
    // JWT Authorizer
    // =========================================================================
    // The JWT authorizer validates tokens against Okta's OIDC configuration.
    // It automatically fetches and caches JWKS (JSON Web Key Set) for
    // signature verification.
    //
    // The issuer URL points to Okta's authorization server. API Gateway
    // appends '/.well-known/openid-configuration' to discover:
    // - jwks_uri: Where to fetch public keys
    // - issuer: Expected token issuer
    // - supported algorithms
    const jwtAuthorizer = new apigatewayv2Authorizers.HttpJwtAuthorizer(
      'OktaJwtAuthorizer',
      props.oktaIssuer,  // Issuer URL (Okta authorization server)
      {
        // Allowed audience values - token's 'aud' claim must match one of these
        // 'api://default' is Okta's default API audience
        jwtAudience: [props.oktaClientId, 'api://default'],

        // Where to find the JWT in the request
        // Standard location is Authorization header: "Bearer <token>"
        identitySource: ['$request.header.Authorization'],
      }
    );

    // =========================================================================
    // HTTP API
    // =========================================================================
    // Create the HTTP API with CORS configuration.
    // CORS is required because the frontend (CloudFront) and API (API Gateway)
    // are on different domains.
    this.httpApi = new apigatewayv2.HttpApi(this, 'HttpApi', {
      apiName,
      description: 'HTTP API Gateway with JWT authorization',

      // CORS preflight configuration
      // Browsers send OPTIONS requests before actual requests to check permissions
      corsPreflight: {
        // Headers the client is allowed to send
        allowHeaders: ['Authorization', 'Content-Type', 'X-Id-Token'],

        // HTTP methods allowed
        allowMethods: [
          apigatewayv2.CorsHttpMethod.GET,
          apigatewayv2.CorsHttpMethod.POST,
          apigatewayv2.CorsHttpMethod.OPTIONS,
        ],

        // Origins allowed to make requests (your frontend domains)
        allowOrigins: props.allowedOrigins,

        // How long browsers can cache the CORS preflight response
        maxAge: Duration.days(1),
      },
    });

    // =========================================================================
    // Access Logging Configuration
    // =========================================================================
    // Configure detailed access logging on the default stage.
    // This logs every request with timing, status, and error information.
    const defaultStage = this.httpApi.defaultStage?.node.defaultChild as apigatewayv2.CfnStage;
    if (defaultStage) {
      defaultStage.accessLogSettings = {
        destinationArn: this.logGroup.logGroupArn,
        // JSON format for easy parsing and querying in CloudWatch Insights
        format: JSON.stringify({
          requestId: '$context.requestId',           // Unique request ID
          ip: '$context.identity.sourceIp',          // Client IP address
          requestTime: '$context.requestTime',       // Request timestamp
          httpMethod: '$context.httpMethod',         // GET, POST, etc.
          routeKey: '$context.routeKey',             // Route that matched
          path: '$context.path',                     // Request path
          status: '$context.status',                 // HTTP status code
          protocol: '$context.protocol',             // HTTP/1.1, etc.
          responseLength: '$context.responseLength', // Response size
          integrationError: '$context.integrationErrorMessage',  // Lambda errors
          errorMessage: '$context.error.message',    // API Gateway errors
          authorizerError: '$context.authorizer.error',  // JWT validation errors
        }),
      };
    }

    // =========================================================================
    // Lambda Integration
    // =========================================================================
    // Connect the Lambda function to the API Gateway.
    // API Gateway forwards HTTP requests to Lambda and returns responses.
    const lambdaIntegration = new apigatewayv2Integrations.HttpLambdaIntegration(
      'LambdaIntegration',
      props.lambdaFunction
    );

    // =========================================================================
    // Protected Routes
    // =========================================================================
    // Routes under /api/* require JWT authentication.
    // The {proxy+} pattern matches any path after /api/
    this.httpApi.addRoutes({
      path: '/api/{proxy+}',
      methods: [apigatewayv2.HttpMethod.ANY],  // All HTTP methods
      integration: lambdaIntegration,
      authorizer: jwtAuthorizer,  // Require valid JWT
    });

    // =========================================================================
    // Public Routes
    // =========================================================================
    // Health check endpoint - no authentication required.
    // Used by load balancers and monitoring systems.
    this.httpApi.addRoutes({
      path: '/api/health',
      methods: [apigatewayv2.HttpMethod.GET],
      integration: lambdaIntegration,
      // No authorizer - public endpoint
    });
  }
}

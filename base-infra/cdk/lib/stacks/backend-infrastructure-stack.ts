import * as cdk from 'aws-cdk-lib/core';
import { Construct } from 'constructs';
import * as apprunner from '@aws-cdk/aws-apprunner-alpha';
import * as ecr from 'aws-cdk-lib/aws-ecr';
import * as ecrAssets from 'aws-cdk-lib/aws-ecr-assets';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as path from 'path';
import { AppConfig } from '../config/app-config';

export interface BackendInfrastructureStackProps extends cdk.StackProps {
  config: AppConfig;
  securedApiUrl: string;
  agentCoreRuntimeArn: string;
}

export class BackendInfrastructureStack extends cdk.Stack {
  public readonly serviceUrl: string;

  constructor(scope: Construct, id: string, props: BackendInfrastructureStackProps) {
    super(scope, id, props);

    const { config, securedApiUrl, agentCoreRuntimeArn } = props;

    // Build Docker image from backend directory
    const imageAsset = new ecrAssets.DockerImageAsset(this, 'BackendImage', {
      directory: path.join(__dirname, '../../../../backend'),
      platform: ecrAssets.Platform.LINUX_AMD64,
      file: 'Dockerfile',
    });

    // Create IAM role for App Runner instance
    const instanceRole = new iam.Role(this, 'AppRunnerInstanceRole', {
      roleName: `${config.appName}-backend-instance-role`,
      assumedBy: new iam.ServicePrincipal('tasks.apprunner.amazonaws.com'),
      description: 'IAM role for Backend App Runner instance',
    });

    // Grant permissions to invoke AgentCore Runtime
    instanceRole.addToPolicy(new iam.PolicyStatement({
      effect: iam.Effect.ALLOW,
      actions: [
        'bedrock-agentcore:InvokeRuntime',
        'bedrock-agentcore:InvokeAgent',
      ],
      resources: [agentCoreRuntimeArn],
    }));

    // Build allowed origins list including CloudFront wildcard
    const allowedOrigins = [
      ...config.allowedOrigins,
      'https://*.cloudfront.net',
    ].join(',');

    // Create App Runner service
    const service = new apprunner.Service(this, 'BackendService', {
      serviceName: `${config.appName}-backend`,
      source: apprunner.Source.fromAsset({
        imageConfiguration: {
          port: 8080,
          environmentVariables: {
            FLASK_ENV: 'production',
            OKTA_ISSUER: config.oktaIssuer,
            OKTA_CLIENT_ID: config.oktaClientId,
            SECURED_API_URL: securedApiUrl,
            AGENTCORE_AGENT_ARN: agentCoreRuntimeArn,
            AGENTCORE_REGION: config.region,
            ALLOWED_ORIGINS: allowedOrigins,
          },
        },
        asset: imageAsset,
      }),
      instanceRole,
      cpu: apprunner.Cpu.QUARTER_VCPU,
      memory: apprunner.Memory.HALF_GB,
      healthCheck: apprunner.HealthCheck.http({
        path: '/api/health',
        interval: cdk.Duration.seconds(10),
        timeout: cdk.Duration.seconds(5),
        healthyThreshold: 1,
        unhealthyThreshold: 5,
      }),
      autoDeploymentsEnabled: true,
    });

    this.serviceUrl = `https://${service.serviceUrl}`;

    // Outputs
    new cdk.CfnOutput(this, 'BackendServiceUrl', {
      value: this.serviceUrl,
      description: 'Backend App Runner Service URL',
      exportName: `${config.appName}-${config.environment}-BackendServiceUrl`,
    });

    new cdk.CfnOutput(this, 'BackendServiceArn', {
      value: service.serviceArn,
      description: 'Backend App Runner Service ARN',
    });
  }
}

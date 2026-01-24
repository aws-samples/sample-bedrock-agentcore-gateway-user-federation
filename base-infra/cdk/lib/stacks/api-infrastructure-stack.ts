import * as cdk from 'aws-cdk-lib/core';
import { Construct } from 'constructs';
import { SecuredApiLambda } from '../constructs/secured-api-lambda';
import { JwtHttpApi } from '../constructs/jwt-http-api';
import { AppConfig, getStackName, getResourceName } from '../config/app-config';

export interface ApiInfrastructureStackProps extends cdk.StackProps {
  config: AppConfig;
}

export class ApiInfrastructureStack extends cdk.Stack {
  public readonly httpApiUrl: string;
  public readonly securedApiLambdaArn: string;

  constructor(scope: Construct, id: string, props: ApiInfrastructureStackProps) {
    super(scope, id, props);

    const { config } = props;

    const securedApiLambda = new SecuredApiLambda(this, 'SecuredApiLambda', {
      appName: config.appName,
      oktaDomain: config.oktaDomain,
      oktaClientId: config.oktaClientId,
      oktaIssuer: config.oktaIssuer,
      allowedOrigins: config.allowedOrigins,
      logLevel: config.logLevel,
    });

    const jwtHttpApi = new JwtHttpApi(this, 'JwtHttpApi', {
      appName: config.appName,
      oktaIssuer: config.oktaIssuer,
      oktaClientId: config.oktaClientId,
      allowedOrigins: config.allowedOrigins,
      lambdaFunction: securedApiLambda.function,
    });

    this.httpApiUrl = jwtHttpApi.httpApi.url!;
    this.securedApiLambdaArn = securedApiLambda.function.functionArn;

    new cdk.CfnOutput(this, 'HttpApiUrl', {
      value: this.httpApiUrl,
      description: 'HTTP API URL',
      exportName: `${config.appName}-${config.environment}-HttpApiUrl`,
    });

    new cdk.CfnOutput(this, 'SecuredApiLambdaArn', {
      value: this.securedApiLambdaArn,
      description: 'Secured API Lambda ARN',
      exportName: `${config.appName}-${config.environment}-SecuredApiLambdaArn`,
    });
  }
}

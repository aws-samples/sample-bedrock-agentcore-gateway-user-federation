import * as cdk from 'aws-cdk-lib/core';
import { Construct } from 'constructs';
import { StaticWebsite } from '../constructs/static-website';
import { AppConfig } from '../config/app-config';

export interface ApplicationStackProps extends cdk.StackProps {
  config: AppConfig;
  httpApiUrl: string;
  backendUrl: string;
}

export class ApplicationStack extends cdk.Stack {
  public readonly cloudFrontUrl: string;
  public readonly bucketName: string;

  constructor(scope: Construct, id: string, props: ApplicationStackProps) {
    super(scope, id, props);

    const { config, backendUrl } = props;

    const staticWebsite = new StaticWebsite(this, 'StaticWebsite', {
      appName: config.appName,
      environment: config.environment,
      backendUrl,
      oktaDomain: config.oktaDomain,
      oktaClientId: config.oktaClientId,
    });

    this.cloudFrontUrl = `https://${staticWebsite.distribution.distributionDomainName}`;
    this.bucketName = staticWebsite.bucket.bucketName;

    new cdk.CfnOutput(this, 'CloudFrontUrl', {
      value: this.cloudFrontUrl,
      description: 'CloudFront Distribution URL',
      exportName: `${config.appName}-${config.environment}-CloudFrontUrl`,
    });

    new cdk.CfnOutput(this, 'FrontendBucketName', {
      value: this.bucketName,
      description: 'Frontend S3 Bucket Name',
      exportName: `${config.appName}-${config.environment}-FrontendBucketName`,
    });
  }
}

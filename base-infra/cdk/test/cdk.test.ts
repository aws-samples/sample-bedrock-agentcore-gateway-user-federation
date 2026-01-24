import * as cdk from 'aws-cdk-lib/core';
import { Template } from 'aws-cdk-lib/assertions';
import { ApiInfrastructureStack } from '../lib/stacks/api-infrastructure-stack';

test('API Infrastructure Stack creates Lambda', () => {
  const app = new cdk.App();
  const stack = new ApiInfrastructureStack(app, 'TestStack', {
    config: {
      appName: 'test-app',
      environment: 'test',
      oktaDomain: 'test.okta.com',
      oktaClientId: 'test-client-id',
      oktaIssuer: 'https://test.okta.com/oauth2/default',
      allowedOrigins: ['http://localhost:3000'],
      logLevel: 'INFO',
      account: '123456789012',
      region: 'us-east-1',
    },
  });
  const template = Template.fromStack(stack);
  template.hasResourceProperties('AWS::Lambda::Function', {
    Runtime: 'python3.11',
  });
});

import { App } from 'aws-cdk-lib/core';

export interface AppConfig {
  appName: string;
  environment: string;
  oktaDomain: string;
  oktaClientId: string;
  oktaIssuer: string;
  allowedOrigins: string[];
  logLevel: string;
  account: string;
  region: string;
}

export function loadConfig(app: App): AppConfig {
  const getRequired = (contextKey: string, envKey: string): string => {
    const value = app.node.tryGetContext(contextKey) || process.env[envKey];
    if (!value) {
      throw new Error(
        `Missing required configuration: ${contextKey}\n` +
        `Set via CDK context (-c ${contextKey}=value) or env variable (${envKey}=value)`
      );
    }
    return value;
  };

  const getOptional = (contextKey: string, envKey: string, defaultValue: string): string => {
    return app.node.tryGetContext(contextKey) || process.env[envKey] || defaultValue;
  };

  const oktaDomain = getRequired('oktaDomain', 'OKTA_DOMAIN');
  const oktaClientId = getRequired('oktaClientId', 'OKTA_CLIENT_ID');

  const appName = getOptional('appName', 'APP_NAME', 'three-tier-chat');
  const environment = getOptional('environment', 'ENVIRONMENT', 'dev');
  const oktaIssuer = getOptional('oktaIssuer', 'OKTA_ISSUER', `https://${oktaDomain}/oauth2/default`);
  const allowedOriginsStr = getOptional('allowedOrigins', 'ALLOWED_ORIGINS', 'http://localhost:3000');
  const logLevel = getOptional('logLevel', 'LOG_LEVEL', 'INFO');

  return {
    appName,
    environment,
    oktaDomain,
    oktaClientId,
    oktaIssuer,
    allowedOrigins: allowedOriginsStr.split(',').map(o => o.trim()),
    logLevel,
    account: process.env.CDK_DEFAULT_ACCOUNT || '',
    region: process.env.CDK_DEFAULT_REGION || 'us-east-1',
  };
}

export function getStackName(config: AppConfig, stackType: string): string {
  return `${config.appName}-${stackType}-${config.environment}`;
}

export function getResourceName(config: AppConfig, purpose: string): string {
  return `${config.appName}-${purpose}`;
}

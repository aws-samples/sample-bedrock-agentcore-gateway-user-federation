#!/usr/bin/env node
import * as cdk from 'aws-cdk-lib/core';
import { loadConfig, getStackName } from '../lib/config/app-config';
import { ApiInfrastructureStack } from '../lib/stacks/api-infrastructure-stack';
import { AgentCoreInfrastructureStack } from '../lib/stacks/agentcore-infrastructure-stack';
import { BackendInfrastructureStack } from '../lib/stacks/backend-infrastructure-stack';
import { ApplicationStack } from '../lib/stacks/application-stack';

const app = new cdk.App();
const config = loadConfig(app);

const env = {
  account: config.account,
  region: config.region,
};

const tags = {
  Project: config.appName,
  Environment: config.environment,
  ManagedBy: 'CDK',
};

// 1. Secured API (Lambda + HTTP API Gateway)
const apiStack = new ApiInfrastructureStack(
  app,
  getStackName(config, 'api'),
  {
    env,
    config,
    description: 'API Infrastructure - Secured API Lambda and HTTP API Gateway',
    tags,
  }
);

// 2. AgentCore (Gateway + Runtime)
const agentCoreStack = new AgentCoreInfrastructureStack(
  app,
  getStackName(config, 'agentcore'),
  {
    env,
    config,
    httpApiUrl: apiStack.httpApiUrl,
    description: 'AgentCore Infrastructure - Gateway Interceptor Lambda',
    tags,
  }
);
agentCoreStack.addDependency(apiStack);

// 3. Backend (App Runner - Flask API Proxy)
const backendStack = new BackendInfrastructureStack(
  app,
  getStackName(config, 'backend'),
  {
    env,
    config,
    securedApiUrl: apiStack.httpApiUrl,
    agentCoreRuntimeArn: agentCoreStack.runtimeArn,
    description: 'Backend Infrastructure - Flask API Proxy on App Runner',
    tags,
  }
);
backendStack.addDependency(apiStack);
backendStack.addDependency(agentCoreStack);

// 4. Frontend (S3 + CloudFront)
const applicationStack = new ApplicationStack(
  app,
  getStackName(config, 'app'),
  {
    env,
    config,
    httpApiUrl: apiStack.httpApiUrl,
    backendUrl: backendStack.serviceUrl,
    description: 'Application - S3 Frontend and CloudFront Distribution',
    tags,
  }
);
applicationStack.addDependency(backendStack);

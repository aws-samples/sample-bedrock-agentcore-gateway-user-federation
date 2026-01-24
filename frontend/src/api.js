import axios from 'axios';

/**
 * Generate a unique trace ID for request tracing.
 */
function generateTraceId() {
  return `${Date.now().toString(36)}-${Math.random().toString(36).substr(2, 9)}`;
}

// Runtime config cache
let runtimeConfig = null;

/**
 * Load runtime configuration from /config.json (deployed by CDK)
 * Falls back to environment variables for local development.
 */
async function loadRuntimeConfig() {
  if (runtimeConfig) return runtimeConfig;

  try {
    const response = await fetch('/config.json');
    if (response.ok) {
      runtimeConfig = await response.json();
      return runtimeConfig;
    }
  } catch (e) {
    // Ignore fetch errors - use env vars
  }

  // Fallback to build-time env vars (for local dev)
  runtimeConfig = {
    REACT_APP_BACKEND_URL: process.env.REACT_APP_BACKEND_URL,
    REACT_APP_OKTA_ISSUER: process.env.REACT_APP_OKTA_ISSUER,
    REACT_APP_OKTA_CLIENT_ID: process.env.REACT_APP_OKTA_CLIENT_ID,
  };
  return runtimeConfig;
}

/**
 * Get runtime config (sync getter after config is loaded)
 */
function getConfig() {
  return runtimeConfig || {
    REACT_APP_BACKEND_URL: process.env.REACT_APP_BACKEND_URL,
    REACT_APP_OKTA_ISSUER: process.env.REACT_APP_OKTA_ISSUER,
    REACT_APP_OKTA_CLIENT_ID: process.env.REACT_APP_OKTA_CLIENT_ID,
  };
}

/**
 * Axios instance with automatic trace ID injection.
 * Base URL is set dynamically from runtime config.
 */
const api = axios.create({
  timeout: 60000
});

// Set baseURL dynamically before each request
api.interceptors.request.use(async (config) => {
  const cfg = getConfig();
  config.baseURL = cfg.REACT_APP_BACKEND_URL;
  config.headers['X-Request-ID'] = generateTraceId();
  return config;
});

export default api;
export { generateTraceId, loadRuntimeConfig, getConfig };

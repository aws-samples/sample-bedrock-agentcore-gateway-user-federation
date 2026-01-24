# Frontend Application

**Layer**: Frontend / UI
**Technology**: React 18
**Port**: 3000 (development)
**Purpose**: User interface with Okta SSO authentication

---

## Overview

React single-page application providing:
- Okta SSO authentication
- Chat interface with AgentCore
- User profile display
- API flow comparison demo

---

## Directory Structure

```
frontend/
├── src/
│   ├── components/
│   │   ├── Chat.js          # Main chat interface
│   │   ├── Login.js         # Login page
│   │   └── UserProfile.js   # Profile modal
│   ├── App.js               # App shell with routing
│   ├── App.css              # Global styles
│   └── index.js             # Entry point
├── public/                  # Static assets
├── package.json             # Dependencies
├── .env                     # Environment variables ├── .env.example             # Environment template
└── README.md                # This file
```

---

## Setup

### 1. Install Dependencies

```bash
npm install
```

### 2. Configure Environment

```bash
# Copy environment template
cp .env.example .env

# Edit .env
vim .env
```

**Required Environment Variables**:
```bash
REACT_APP_BACKEND_URL=http://localhost:5002
REACT_APP_OKTA_DOMAIN=your-domain.okta.com
REACT_APP_OKTA_CLIENT_ID=your_okta_client_id
REACT_APP_OKTA_ISSUER=https://your-domain.okta.com/oauth2/default
```

### 3. Run Development Server

```bash
npm start
```

Application runs on http://localhost:3000

---

## Features

### 1. Okta SSO Authentication

Uses Authorization Code flow with PKCE:

```javascript
const oktaAuth = new OktaAuth({
  issuer: process.env.REACT_APP_OKTA_ISSUER,
  clientId: process.env.REACT_APP_OKTA_CLIENT_ID,
  redirectUri: window.location.origin + '/login/callback',
  scopes: ['openid', 'profile', 'email'],
  pkce: true,
  responseType: ['code']
});
```

### 2. Chat Interface

Conversational UI with AgentCore integration:

```javascript
const sendMessage = async () => {
  const accessToken = oktaAuth.getAccessToken();
  const idToken = oktaAuth.getIdToken();

  const response = await axios.post(
    `${process.env.REACT_APP_BACKEND_URL}/api/agent/invoke`,
    { message: userInput, session_id: agentSessionId },
    {
      headers: {
        'Authorization': `Bearer ${accessToken}`,
        'X-ID-Token': idToken
      }
    }
  );
};
```

### 3. User Profile Display

Shows user information from secured API:

```javascript
const loadUserInfo = async () => {
  const user = await oktaAuth.getUser();
  const accessToken = oktaAuth.getAccessToken();
  const idToken = oktaAuth.getIdToken();

  const response = await axios.get(
    `${process.env.REACT_APP_BACKEND_URL}/api/user/profile`,
    {
      headers: {
        'Authorization': `Bearer ${accessToken}`,
        'X-ID-Token': idToken
      }
    }
  );

  setUserProfile(response.data.data);
};
```

### 4. API Flow Comparison

Demo showing direct API vs AgentCore gateway:
- Direct REST API call to secured API
- AgentCore call with USER_FEDERATION
- Side-by-side comparison

---

## Components

### Chat.js

Main chat interface component:

**Features**:
- Message list with markdown rendering
- Input field with send button
- Sample question buttons
- User profile button
- API flow comparison demo

**State Management**:
```javascript
const [messages, setMessages] = useState([]);
const [input, setInput] = useState('');
const [loading, setLoading] = useState(false);
const [userProfile, setUserProfile] = useState(null);
```

### Login.js

Login page component:

**Features**:
- Okta SSO button
- Redirect to Okta login
- Handle authentication callback

### UserProfile.js

Profile modal component:

**Features**:
- Display personal info
- Show account details
- List recent conversations
- Display food preferences

---

## Development

### Available Scripts

```bash
# Start development server
npm start

# Build production bundle
npm build

# Run tests
npm test

# Eject configuration (one-way operation)
npm run eject
```

### Adding Dependencies

```bash
# Add package
npm install package-name

# Add dev dependency
npm install --save-dev package-name
```

### Environment-Specific Configuration

**Development** (`.env`):
```bash
REACT_APP_BACKEND_URL=http://localhost:5002
```

**Production** (`.env.production`):
```bash
REACT_APP_BACKEND_URL=https://your-backend-domain.com
```

---

## Deployment

### Build for Production

```bash
# Create production build
npm run build

# Output in build/ directory
```

### Deploy to S3 + CloudFront

```bash
# Upload to S3
aws s3 sync build/ s3://your-bucket-name/

# Invalidate CloudFront cache
aws cloudfront create-invalidation \
  --distribution-id YOUR_DISTRIBUTION_ID \
  --paths "/*"
```

### Environment Variables in Production

Set in CloudFront or build-time:

```bash
# Build with production env
REACT_APP_BACKEND_URL=https://api.your-domain.com npm run build
```

---

## Styling

Uses CSS with responsive design:

```css
/* App.css */
.chat-container {
  display: flex;
  flex-direction: column;
  height: 100vh;
}

.messages-container {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
}
```

---

## Security Features

### 1. No Sensitive Data Logging ✅

All console.error statements removed:

```javascript
// ❌ Before
console.error('Error:', error);
console.error('Token:', idToken);

// ✅ After
// Log to monitoring service in production
```

### 2. Secure Token Storage ✅

Tokens managed by Okta SDK:

```javascript
// Tokens stored securely by OktaAuth
const accessToken = oktaAuth.getAccessToken();
const idToken = oktaAuth.getIdToken();

// No localStorage or sessionStorage for tokens
```

### 3. HTTPS Only (Production) ✅

CloudFront enforces HTTPS:
- HTTP requests redirected to HTTPS
- Secure cookie flags enabled

---

## Troubleshooting

### Port 3000 Already in Use

```bash
# Find process
lsof -ti:3000

# Kill process
kill -9 <PID>
```

### Okta Redirect Loop

- Check redirect URIs in Okta match exactly
- Verify OKTA_ISSUER includes `/oauth2/default`
- Clear browser cookies and localStorage

### CORS Errors

- Verify backend ALLOWED_ORIGINS includes frontend URL
- Check browser network tab for actual error
- Ensure backend is running

### Build Errors

```bash
# Clear cache
rm -rf node_modules
rm package-lock.json

# Reinstall
npm install
```

---

## Dependencies

```json
{
  "@okta/okta-auth-js": "^7.5.0",
  "@okta/okta-react": "^6.8.0",
  "axios": "^1.6.0",
  "react": "^18.2.0",
  "react-dom": "^18.2.0",
  "react-markdown": "^10.1.0",
  "react-router-dom": "^6.20.0",
  "react-scripts": "5.0.1"
}
```

---

## Browser Support

```json
"browserslist": {
  "production": [
    ">0.2%",
    "not dead",
    "not op_mini all"
  ],
  "development": [
    "last 1 chrome version",
    "last 1 firefox version",
    "last 1 safari version"
  ]
}
```

---

## Related Documentation

- [Architecture Overview](../docs/ARCHITECTURE.md)
- [Setup Guide](../docs/SETUP.md)
- [Backend README](../backend/README.md)

---

*Part of the Three-Tier Chat Application monorepo*

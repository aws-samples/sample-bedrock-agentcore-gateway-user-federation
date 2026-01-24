import React from 'react';
import { BrowserRouter as Router, Route, Routes } from 'react-router-dom';
import { Security, LoginCallback } from '@okta/okta-react';
import { OktaAuth, toRelativeUrl } from '@okta/okta-auth-js';
import { useNavigate } from 'react-router-dom';
import Login from './components/Login';
import Chat from './components/Chat';
import { getConfig } from './api';
import './App.css';

// Get config (loaded by index.js before app renders)
const config = getConfig();

const oktaAuth = new OktaAuth({
  issuer: config.REACT_APP_OKTA_ISSUER,
  clientId: config.REACT_APP_OKTA_CLIENT_ID,
  redirectUri: window.location.origin + '/login/callback',
  scopes: ['openid', 'profile', 'email'],
  pkce: true,  // Use PKCE for Authorization Code flow
  responseType: ['code']  // Authorization Code flow
});

function App() {
  const navigate = useNavigate();

  const restoreOriginalUri = async (_oktaAuth, originalUri) => {
    navigate(toRelativeUrl(originalUri || '/', window.location.origin));
  };

  return (
    <Security oktaAuth={oktaAuth} restoreOriginalUri={restoreOriginalUri}>
      <Routes>
        <Route path="/" element={<Login />} />
        <Route path="/login/callback" element={<LoginCallback />} />
        <Route path="/chat" element={<Chat />} />
      </Routes>
    </Security>
  );
}

function AppWithRouter() {
  return (
    <Router>
      <App />
    </Router>
  );
}

export default AppWithRouter;

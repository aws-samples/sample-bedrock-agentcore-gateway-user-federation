import React from 'react';
import { useOktaAuth } from '@okta/okta-react';
import { useNavigate } from 'react-router-dom';

function Login() {
  const { oktaAuth, authState } = useOktaAuth();
  const navigate = useNavigate();

  React.useEffect(() => {
    if (authState?.isAuthenticated) {
      navigate('/chat');
    }
  }, [authState, navigate]);

  const handleLogin = async () => {
    await oktaAuth.signInWithRedirect();
  };

  return (
    <div className="login-container">
      <div className="login-box">
        <h1>Three-Tier Chat App</h1>
        <p>Secure chat powered by Okta + AgentCore</p>
        <button onClick={handleLogin} className="login-button">
          Sign In with Okta
        </button>
      </div>
    </div>
  );
}

export default Login;

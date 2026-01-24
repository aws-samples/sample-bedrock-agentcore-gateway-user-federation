import React, { useState, useEffect, useRef } from 'react';
import { useOktaAuth } from '@okta/okta-react';
import { useNavigate } from 'react-router-dom';
import api from '../api';
import ReactMarkdown from 'react-markdown';
import UserProfile from './UserProfile';

function Chat() {
  const { oktaAuth, authState } = useOktaAuth();
  const navigate = useNavigate();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [userInfo, setUserInfo] = useState(null);
  const [userProfile, setUserProfile] = useState(null);
  const [showUserProfile, setShowUserProfile] = useState(false);
  const [showApiComparison, setShowApiComparison] = useState(false);
  const [directApiResponse, setDirectApiResponse] = useState(null);
  const [agentSessionId] = useState(`session-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    if (!authState?.isAuthenticated) {
      navigate('/');
    } else {
      loadUserInfo();
    }
  }, [authState, navigate]);


  const loadUserInfo = async () => {
    const user = await oktaAuth.getUser();
    setUserInfo(user);

    // Load user profile data via backend proxy
    try {
      const accessToken = oktaAuth.getAccessToken();
      const idToken = oktaAuth.getIdToken();


      // Call backend, which proxies to Secured API
      const response = await api.get('/api/user/profile', {
        headers: {
          'Authorization': `Bearer ${accessToken}`,
          'X-ID-Token': idToken
        }
      });


      if (response.data && response.data.data) {
        // API returns {success: true, data: {...profile...}}
        // Extract the nested data field
        setUserProfile(response.data.data);
      } else if (response.data) {
        // Fallback if data is not nested
        setUserProfile(response.data);
      }
    } catch (error) {
      // Silent fail - profile will show as unavailable
      // Production: Log to monitoring service (e.g., CloudWatch, Sentry)
    }
  };

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(scrollToBottom, [messages]);

  const sendMessage = async () => {
    if (!input.trim()) return;

    const userMessage = { role: 'user', content: input };
    const userInput = input; // Save input before clearing
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setLoading(true);

    try {
      // Get tokens for authentication
      const accessToken = oktaAuth.getAccessToken();
      const idToken = oktaAuth.getIdToken();


      // Call backend proxy which handles AWS SigV4 and calls AgentCore
      const response = await api.post('/api/agent/invoke', {
        message: userInput,
        session_id: agentSessionId
      }, {
        headers: {
          'Authorization': `Bearer ${accessToken}`,
          'X-ID-Token': idToken
        }
      });


      const agentMessage = {
        role: 'agent',
        content: response.data.response,
        metadata: response.data.metadata
      };
      setMessages(prev => [...prev, agentMessage]);

    } catch (error) {
      // Log to monitoring service in production
      const errorMessage = {
        role: 'error',
        content: 'Unable to get response from assistant. Please try again.'
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = async () => {
    await oktaAuth.signOut();
  };

  const sampleQuestions = [
    "Tell me about my profile",
    "What are my food preferences?",
    "Show me my recent conversations",
    "What's my date of birth?",
    "What account type do I have?"
  ];

  const handleSampleQuestion = (question) => {
    setInput(question);
    // Auto-send the question
    const userMessage = { role: 'user', content: question };
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setLoading(true);

    (async () => {
      try {
        const accessToken = oktaAuth.getAccessToken();
        const idToken = oktaAuth.getIdToken();

        const response = await api.post('/api/agent/invoke', {
          message: question,
          session_id: agentSessionId
        }, {
          headers: {
            'Authorization': `Bearer ${accessToken}`,
            'X-ID-Token': idToken
          }
        });

        const agentMessage = {
          role: 'agent',
          content: response.data.response,
          metadata: response.data.metadata
        };
        setMessages(prev => [...prev, agentMessage]);

      } catch (error) {
        // Log to monitoring service in production
        const errorMessage = {
          role: 'error',
          content: 'Unable to get response from assistant. Please try again.'
        };
        setMessages(prev => [...prev, errorMessage]);
      } finally {
        setLoading(false);
      }
    })();
  };

  const handleDirectApiCall = async () => {
    try {
      const accessToken = oktaAuth.getAccessToken();
      const idToken = oktaAuth.getIdToken();


      const response = await api.get('/api/user/profile', {
        headers: {
          'Authorization': `Bearer ${accessToken}`,
          'X-ID-Token': idToken
        },
        timeout: 10000
      });

      // Store the complete response with metadata for display
      setDirectApiResponse(response.data);
      setShowApiComparison(true);

    } catch (error) {
      // Log to monitoring service in production
      let errorMessage = 'Unknown error occurred';
      if (error.response) {
        // Server responded with error
        errorMessage = `Server returned error ${error.response.status}. Please try again.`;
      } else if (error.request) {
        // Request made but no response
        errorMessage = 'Cannot connect to server. Please check your connection.';
      } else {
        // Something else happened
        errorMessage = 'Request failed. Please try again.';
      }

      alert(`Direct API call failed:\n${errorMessage}`);
    }
  };

  return (
    <div className="chat-container">
      <div className="chat-header">
        <h2>AI Chat Assistant</h2>
        <div className="user-info">
          <button
            onClick={handleDirectApiCall}
            className="api-demo-button"
            title="Compare Direct API vs AgentCore Gateway"
          >
            🔐 Test API Flows
          </button>
          <button
            onClick={() => setShowUserProfile(true)}
            className="user-profile-button"
            disabled={!userProfile}
          >
            👤 {userInfo?.name || userInfo?.email}
          </button>
          <button onClick={handleLogout} className="logout-button">Logout</button>
        </div>
      </div>

      {showUserProfile && userProfile && (
        <UserProfile
          profile={userProfile}
          onClose={() => setShowUserProfile(false)}
        />
      )}

      {showApiComparison && directApiResponse && (
        <div className="modal-overlay" onClick={() => setShowApiComparison(false)}>
          <div className="modal-content api-comparison-modal" onClick={(e) => e.stopPropagation()}>
            <button className="modal-close" onClick={() => setShowApiComparison(false)}>✕</button>

            <h2>🔐 Authentication Flow Comparison</h2>
            <p className="comparison-subtitle">Both flows use the same secured REST API with Okta JWT authentication</p>

            <div className="flow-comparison-container">
              <div className="flow-section">
                <h3>🔗 Flow 1: Direct REST API Call</h3>
                <div className="flow-diagram">
                  <div className="flow-step">Frontend (React)</div>
                  <div className="flow-arrow">↓ Okta JWT Token</div>
                  <div className="flow-step">Backend Proxy</div>
                  <div className="flow-arrow">↓ JWT Forwarded</div>
                  <div className="flow-step highlight">Secured API</div>
                  <div className="flow-arrow">↓ JWT Validated</div>
                  <div className="flow-step">Lambda Function</div>
                  <div className="flow-arrow">↓</div>
                  <div className="flow-step success">User Profile Data</div>
                </div>
                <div className="api-endpoint">
                  <strong>Endpoint:</strong> /api/user/profile
                </div>
                <div className="api-auth">
                  <strong>Auth:</strong> Okta JWT (ID Token)
                </div>
              </div>

              <div className="flow-section">
                <h3>🤖 Flow 2: AgentCore Gateway (MCP Tool)</h3>
                <div className="flow-diagram">
                  <div className="flow-step">Frontend (React)</div>
                  <div className="flow-arrow">↓ Okta JWT Token</div>
                  <div className="flow-step">Backend Proxy</div>
                  <div className="flow-arrow">↓ JWT Forwarded</div>
                  <div className="flow-step highlight">AgentCore Runtime</div>
                  <div className="flow-arrow">↓ JWT in Context</div>
                  <div className="flow-step">Agent (Strands)</div>
                  <div className="flow-arrow">↓ MCP Tool Call</div>
                  <div className="flow-step highlight">AgentCore Gateway (MCP)</div>
                  <div className="flow-arrow">↓ JWT Passed</div>
                  <div className="flow-step">API Gateway (AWS)</div>
                  <div className="flow-arrow">↓ HTTP Request</div>
                  <div className="flow-step">Lambda (Secured API)</div>
                  <div className="flow-arrow">↓</div>
                  <div className="flow-step success">User Profile Data</div>
                </div>
                <div className="api-endpoint">
                  <strong>Endpoint:</strong> Same /api/user/complete
                </div>
                <div className="api-auth">
                  <strong>Auth:</strong> Same Okta JWT (Federated via AgentCore)
                </div>
              </div>
            </div>

            <div className="response-data">
              <h3>📊 Direct API Response:</h3>
              <pre>{JSON.stringify(directApiResponse, null, 2)}</pre>
            </div>

            <div className="key-insight">
              <h4>🎯 Key Insight:</h4>
              <p>
                <strong>AgentCore USER_FEDERATION</strong> allows the agent to call secured APIs using the
                original user's authentication context. The JWT token flows through:
                <strong> AgentCore Gateway (MCP)</strong> → <strong>API Gateway (AWS)</strong> →
                <strong>Lambda (Secured API)</strong>. The JWT is validated at both AgentCore Runtime and
                Lambda, ensuring the same security model in both flows. The AgentCore Gateway (MCP) acts as
                a secure tool layer that federates the user's identity to enable AI agents to access
                user-specific data through proper gateway architecture.
              </p>
            </div>
          </div>
        </div>
      )}

      <div className="messages-container">
        {messages.length === 0 && !loading && (
          <div className="sample-questions-container">
            <h3 className="sample-questions-title">Try asking me:</h3>
            <div className="sample-questions-grid">
              {sampleQuestions.map((question, idx) => (
                <button
                  key={idx}
                  className="sample-question-button"
                  onClick={() => handleSampleQuestion(question)}
                >
                  {question}
                </button>
              ))}
            </div>
          </div>
        )}
        {messages.map((msg, idx) => (
          <div key={idx} className={`message ${msg.role}`}>
            <div className="message-content">
              {msg.role === 'agent' || msg.role === 'error' ? (
                <ReactMarkdown>{msg.content}</ReactMarkdown>
              ) : (
                msg.content
              )}
            </div>
            {msg.metadata && (
              <div className="message-metadata">
                <small>User: {msg.metadata.user_email}</small>
              </div>
            )}
          </div>
        ))}
        {loading && <div className="message agent loading">Thinking...</div>}
        <div ref={messagesEndRef} />
      </div>

      <div className="input-container">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyPress={(e) => e.key === 'Enter' && sendMessage()}
          placeholder="Type your message..."
          disabled={loading}
        />
        <button onClick={sendMessage} disabled={loading || !input.trim()}>
          Send
        </button>
      </div>
    </div>
  );
}

export default Chat;

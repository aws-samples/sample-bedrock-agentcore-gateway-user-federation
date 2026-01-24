import React from 'react';
import './UserProfile.css';

function UserProfile({ profile, onClose }) {
  if (!profile) {
    return null;
  }

  const { personal_info, account_info, recent_conversations, food_preferences } = profile;

  return (
    <div className="user-profile-modal">
      <div className="user-profile-content">
        <div className="profile-header">
          <div className="profile-avatar">
            {personal_info?.name?.charAt(0) || 'U'}
          </div>
          <div className="profile-title">
            <h2>{personal_info?.name || 'User'}</h2>
            <p className="profile-email">{personal_info?.email}</p>
          </div>
          <button className="close-button" onClick={onClose}>×</button>
        </div>

        <div className="profile-sections">
          {/* Personal Information */}
          <div className="profile-section">
            <h3>📋 Personal Information</h3>
            <div className="profile-grid">
              <div className="profile-item">
                <span className="item-label">Date of Birth</span>
                <span className="item-value">{personal_info?.date_of_birth || 'N/A'}</span>
              </div>
              <div className="profile-item">
                <span className="item-label">Timezone</span>
                <span className="item-value">{personal_info?.timezone || 'N/A'}</span>
              </div>
              <div className="profile-item">
                <span className="item-label">Locale</span>
                <span className="item-value">{personal_info?.locale || 'N/A'}</span>
              </div>
            </div>
          </div>

          {/* Account Information */}
          {account_info && (
            <div className="profile-section">
              <h3>👤 Account Details</h3>
              <div className="profile-grid">
                <div className="profile-item">
                  <span className="item-label">Account Type</span>
                  <span className="item-value badge badge-premium">
                    {account_info.account_type || 'Standard'}
                  </span>
                </div>
                <div className="profile-item">
                  <span className="item-label">Member Since</span>
                  <span className="item-value">{account_info.account_created || 'N/A'}</span>
                </div>
                <div className="profile-item">
                  <span className="item-label">User ID</span>
                  <span className="item-value item-id">{account_info.user_id?.substring(0, 20) || 'N/A'}...</span>
                </div>
              </div>
            </div>
          )}

          {/* Recent Conversations */}
          {recent_conversations && recent_conversations.length > 0 && (
            <div className="profile-section">
              <h3>💬 Recent Conversations</h3>
              <div className="conversations-list">
                {recent_conversations.map((conv, idx) => (
                  <div key={conv.id || idx} className="conversation-item">
                    <div className="conv-header">
                      <span className="conv-topic">{conv.topic}</span>
                      <span className="conv-count">{conv.message_count} messages</span>
                    </div>
                    <div className="conv-summary">{conv.summary}</div>
                    <div className="conv-timestamp">
                      {new Date(conv.timestamp).toLocaleDateString('en-US', {
                        month: 'short',
                        day: 'numeric',
                        year: 'numeric',
                        hour: '2-digit',
                        minute: '2-digit'
                      })}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Food Preferences */}
          {food_preferences && (
            <div className="profile-section">
              <h3>🍽️ Food Preferences</h3>
              <div className="season-badge">
                Current Season: <strong>{food_preferences.season}</strong>
              </div>
              <div className="food-preferences-list">
                {food_preferences.preferences?.map((food, idx) => (
                  <div key={idx} className="food-item">
                    <span className="food-icon">🍴</span>
                    <span>{food}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        <div className="profile-footer">
          <button className="btn-primary" onClick={onClose}>Close Profile</button>
        </div>
      </div>
    </div>
  );
}

export default UserProfile;

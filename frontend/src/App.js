import React, { useState, useEffect } from 'react';
import './App.css';
import VideoCall from './VideoCall';
import SignToText from './SignToText';
import Login from './Login';
import io from 'socket.io-client';
import { SOCKET_URL } from './config';

// Create socket connection with reconnection options
const socket = io(SOCKET_URL, {
  reconnection: true,
  reconnectionDelay: 1000,
  reconnectionAttempts: 5,
  transports: ['websocket', 'polling'],
});

function App() {
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [currentView, setCurrentView] = useState('login');
  const [userPreference, setUserPreference] = useState(null);

  const handleLogin = (username) => {
    setIsLoggedIn(true);
    setCurrentView('preference');
  };

  const handlePreferenceSelected = (preference) => {
    setUserPreference(preference);
    if (preference === 'sign_to_text') {
      setCurrentView('signToText');
    } else {
      setCurrentView('videoCall');
    }
  };

  const handleLogout = () => {
    setIsLoggedIn(false);
    setCurrentView('login');
    setUserPreference(null);
    socket.disconnect();
  };

  if (!isLoggedIn) {
    return <Login onLogin={handleLogin} />;
  }

  if (currentView === 'preference') {
    return (
      <div className="App">
        <header className="app-header">
          <h1>🤟 Sign Language Translator</h1>
          <button onClick={handleLogout} className="logout-btn">
            Logout
          </button>
        </header>
        <div className="preference-selector">
          <div className="preference-container">
            <h2>Choose Communication Mode</h2>
            <p>Select how you want to communicate:</p>
            <div className="preference-options">
              <button 
                className="preference-btn asl-btn"
                onClick={() => handlePreferenceSelected('asl')}
              >
                <div className="btn-icon">🤟</div>
                <div className="btn-text">
                  <h3>ASL</h3>
                  <p>American Sign Language</p>
                </div>
              </button>
              
              <button 
                className="preference-btn isl-btn"
                onClick={() => handlePreferenceSelected('isl')}
              >
                <div className="btn-icon">🙏</div>
                <div className="btn-text">
                  <h3>ISL</h3>
                  <p>Indian Sign Language</p>
                </div>
              </button>
              
              <button 
                className="preference-btn bsl-btn"
                onClick={() => handlePreferenceSelected('bsl')}
              >
                <div className="btn-icon">👋</div>
                <div className="btn-text">
                  <h3>BSL</h3>
                  <p>British Sign Language</p>
                </div>
              </button>
              
              <button 
                className="preference-btn text-btn"
                onClick={() => handlePreferenceSelected('text')}
              >
                <div className="btn-icon">💬</div>
                <div className="btn-text">
                  <h3>Text</h3>
                  <p>Text Communication</p>
                </div>
              </button>

              <button 
                className="preference-btn asl-btn"
                onClick={() => handlePreferenceSelected('sign_to_text')}
              >
                <div className="btn-icon">📝</div>
                <div className="btn-text">
                  <h3>Sign → Text</h3>
                  <p>Recognize signs to text</p>
                </div>
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="App">
      <header className="app-header">
        <h1>🤟 Sign Language Translator</h1>
        <div className="header-info">
          <span className="user-preference">
            {userPreference === 'text' && '💬 Text Mode'}
            {userPreference === 'asl' && '🤟 ASL Mode'}
            {userPreference === 'isl' && '🙏 ISL Mode'}
            {userPreference === 'bsl' && '👋 BSL Mode'}
            {userPreference === 'sign_to_text' && '📝 Sign → Text'}
          </span>
          <button onClick={handleLogout} className="logout-btn">
            Logout
          </button>
        </div>
      </header>
      {currentView === 'signToText' ? (
        <SignToText />
      ) : (
        <VideoCall socket={socket} userPreference={userPreference} />
      )}
    </div>
  );
}

export default App;
import React, { useState, useEffect } from 'react';
import './ModernISLAvatar.css';

const ModernISLAvatar = ({ signWords = [], onPlayComplete }) => {
  const [currentSign, setCurrentSign] = useState(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [signIndex, setSignIndex] = useState(0);

  useEffect(() => {
    if (signWords && signWords.length > 0 && !isPlaying) {
      playSignSequence();
    }
  }, [signWords]);

  const playSignSequence = () => {
    if (!signWords || signWords.length === 0) return;
    
    setIsPlaying(true);
    setSignIndex(0);
    playNextSign();
  };

  const playNextSign = () => {
    if (signIndex >= signWords.length) {
      // Sequence complete
      setIsPlaying(false);
      setCurrentSign(null);
      if (onPlayComplete) onPlayComplete();
      return;
    }

    const word = signWords[signIndex].toLowerCase();
    const signData = getSignAnimation(word);
    
    setCurrentSign(signData);
    
    // Move to next sign after animation duration
    setTimeout(() => {
      setSignIndex(prev => prev + 1);
    }, signData.duration);
  };

  useEffect(() => {
    if (isPlaying && currentSign) {
      const timer = setTimeout(() => {
        playNextSign();
      }, currentSign.duration);
      
      return () => clearTimeout(timer);
    }
  }, [signIndex, isPlaying, currentSign]);

  const getSignAnimation = (word) => {
    // Map common words to specific animations
    const signMap = {
      'hello': { 
        animation: 'wave', 
        text: '👋 HELLO', 
        description: 'Greeting gesture',
        duration: 2000
      },
      'hi': { 
        animation: 'wave', 
        text: '👋 HI', 
        description: 'Greeting gesture',
        duration: 2000
      },
      'eat': { 
        animation: 'eat', 
        text: '🍽️ EAT', 
        description: 'Hand to mouth gesture',
        duration: 2500
      },
      'food': { 
        animation: 'eat', 
        text: '🍎 FOOD', 
        description: 'Hand to mouth gesture',
        duration: 2500
      },
      'drink': { 
        animation: 'drink', 
        text: '🥤 DRINK', 
        description: 'Drinking gesture',
        duration: 2500
      },
      'water': { 
        animation: 'drink', 
        text: '💧 WATER', 
        description: 'Drinking gesture',
        duration: 2500
      },
      'yes': { 
        animation: 'nod', 
        text: '✅ YES', 
        description: 'Nodding gesture',
        duration: 1500
      },
      'no': { 
        animation: 'shake', 
        text: '❌ NO', 
        description: 'Head shake gesture',
        duration: 1500
      },
      'thank': { 
        animation: 'thank', 
        text: '🙏 THANK YOU', 
        description: 'Thank you gesture',
        duration: 2000
      },
      'you': { 
        animation: 'point', 
        text: '👉 YOU', 
        description: 'Pointing gesture',
        duration: 1500
      },
      'i': { 
        animation: 'point-self', 
        text: '👆 I/ME', 
        description: 'Pointing to self',
        duration: 1500
      },
      'me': { 
        animation: 'point-self', 
        text: '👆 I/ME', 
        description: 'Pointing to self',
        duration: 1500
      }
    };

    // Return specific sign or default
    return signMap[word] || { 
      animation: 'wave', 
      text: word.toUpperCase(), 
      description: 'General sign gesture',
      duration: 2000
    };
  };

  const handleStop = () => {
    setIsPlaying(false);
    setCurrentSign(null);
    setSignIndex(0);
  };

  const handleReplay = () => {
    if (signWords && signWords.length > 0) {
      playSignSequence();
    }
  };

  return (
    <div className="modern-avatar-container">
      <div className="avatar-header">
        <h3>🙏 ISL Avatar</h3>
        <div className="avatar-controls">
          <button onClick={handleReplay} disabled={!signWords || signWords.length === 0}>
            ▶️ Replay
          </button>
          <button onClick={handleStop} disabled={!isPlaying}>
            ⏹️ Stop
          </button>
        </div>
      </div>
      
      <div className="avatar-display">
        <div className={`avatar ${currentSign ? currentSign.animation : ''} ${isPlaying ? 'playing' : ''}`}>
          <div className="avatar-head">
            <div className="avatar-eyes">
              <div className="eye left"></div>
              <div className="eye right"></div>
            </div>
            <div className="avatar-mouth"></div>
          </div>
          <div className="avatar-body"></div>
          <div className="avatar-arms">
            <div className="arm left"></div>
            <div className="arm right"></div>
          </div>
          <div className="avatar-legs">
            <div className="leg left"></div>
            <div className="leg right"></div>
          </div>
        </div>
        
        <div className="sign-info">
          <div className="sign-text">
            {currentSign ? currentSign.text : 'Ready to sign'}
          </div>
          <div className="sign-description">
            {currentSign ? currentSign.description : 'Enter text to see ISL signs'}
          </div>
          {isPlaying && (
            <div className="progress-info">
              Sign {signIndex + 1} of {signWords.length}
            </div>
          )}
        </div>
      </div>
      
      {signWords && signWords.length > 0 && (
        <div className="sign-words-list">
          <h4>Sign Sequence:</h4>
          <div className="words-container">
            {signWords.map((word, index) => (
              <span 
                key={index} 
                className={`sign-word ${index === signIndex && isPlaying ? 'current' : ''} ${index < signIndex ? 'completed' : ''}`}
              >
                {word}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default ModernISLAvatar;









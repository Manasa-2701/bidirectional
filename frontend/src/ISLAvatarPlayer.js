import React, { useEffect, useRef, useState } from 'react';
import './ISLAvatarPlayer.css';

const ISLAvatarPlayer = ({ signWords = [], onPlayComplete, signFilesBase = '/SignFiles/', title = 'ISL Animated Avatar' }) => {
  const [currentSign, setCurrentSign] = useState('');
  const [isPlaying, setIsPlaying] = useState(false);
  const [isReady, setIsReady] = useState(false);

  useEffect(() => {
    // Wait for CWASA to be available, then (re)initialize after this React component mounts
    const checkCWASA = setInterval(() => {
      if (window.CWASA) {
        try {
          // Ensure CWASA is initialized after the avatar container exists in the DOM
          if (!window.__cwasa_inited) {
            const initCfg = {
              // Use paths relative to CRA public root without duplicated prefixes
              cwacfgURL: "/js/cwaclientcfg.json",
              cwaURL: "/jas/loc2021/",
              avsbsl: ["marc", "anna", "luna", "siggi", "francoise"],
              avSettings: { avList: "avsbsl", initAv: "marc" }
            };
            window.CWASA.init(initCfg);
            window.__cwasa_inited = true;
            console.log('✅ CWASA initialized (post-mount)');
          }
          console.log('✅ CWASA Avatar Player ready');
          setIsReady(true);
        } catch (e) {
          console.error('CWASA init error:', e);
        }
        clearInterval(checkCWASA);
      }
    }, 150);

    return () => clearInterval(checkCWASA);
  }, []);

  const playSigns = async () => {
    if (!window.CWASA || !signWords.length || !isReady) {
      console.log('⚠️ Cannot play: CWASA not ready or no signs');
      return;
    }
    
    setIsPlaying(true);
    console.log('🎬 Starting avatar animation for signs:', signWords);
    
    for (const word of signWords) {
      setCurrentSign(word);
      
      // Build SiGML file URL (clean the word for filename)
      const cleanWord = word.toLowerCase().replace(/\s+/g, '');
      const base = signFilesBase.endsWith('/') ? signFilesBase : signFilesBase + '/';
      const sigmlURL = `${base}${cleanWord}.sigml`;
      console.log(`🎬 Playing sign: ${word} (${sigmlURL})`);
      
      try {
        // Set the URL
        const urlInput = document.getElementById('URLText');
        if (urlInput) {
          urlInput.value = window.location.origin + sigmlURL;
        }
        
        // Play the sign animation
        window.CWASA.playSiGMLURL(sigmlURL);
        
        // Wait for animation to complete (approximate duration)
        await new Promise(resolve => setTimeout(resolve, 3000));
      } catch (error) {
        console.error(`❌ Error playing sign ${word}:`, error);
        // Fallback: fingerspell letters if whole-word SiGML fails to parse/play
        if (/^[a-z]+$/i.test(cleanWord) && cleanWord.length > 1) {
          console.log(`↩️ Fallback to letters for: ${word}`);
          for (const ch of cleanWord.split('')) {
            const letterURL = `${base}${ch}.sigml`;
            setCurrentSign(ch);
            try {
              const urlInput = document.getElementById('URLText');
              if (urlInput) {
                urlInput.value = window.location.origin + letterURL;
              }
              window.CWASA.playSiGMLURL(letterURL);
              await new Promise(resolve => setTimeout(resolve, 1500));
            } catch (letterErr) {
              console.warn(`Letter fallback failed for '${ch}':`, letterErr);
            }
          }
        }
      }
    }
    
    setIsPlaying(false);
    setCurrentSign('');
    console.log('✅ Avatar animation complete');
    
    if (onPlayComplete) {
      onPlayComplete();
    }
  };

  const stopSigns = () => {
    if (window.CWASA) {
      window.CWASA.stop();
      setIsPlaying(false);
      setCurrentSign('');
      console.log('⏹️ Avatar stopped');
    }
  };

  // Auto-play when signs change
  useEffect(() => {
    if (signWords.length > 0 && isReady && !isPlaying) {
      playSigns();
    }
  }, [signWords, isReady]);

  return (
    <div className="isl-avatar-player">
      <div className="avatar-container">
        <h3>🙏 {title}</h3>
        
        {!isReady && (
          <div className="avatar-loading">
            <p>Loading avatar player...</p>
          </div>
        )}
        
        {/* Avatar Display Area */}
        <div className="CWASAAvatar av0" style={{
          width: '100%',
          height: '400px',
          border: '2px solid #667eea',
          borderRadius: '10px',
          background: '#f8f9fa',
          display: isReady ? 'block' : 'none'
        }}></div>

        {/* Avatar Controls */}
        <div className="avatar-controls">
          <span className="CWASAAvMenu av0"></span>
          <button 
            className="avatar-btn avatar-btn-primary" 
            onClick={playSigns} 
            disabled={isPlaying || !signWords.length || !isReady}
          >
            {isPlaying ? '▶️ Playing...' : '▶️ Play Signs'}
          </button>
          <button 
            className="avatar-btn avatar-btn-secondary" 
            onClick={stopSigns}
            disabled={!isPlaying}
          >
            ⏹️ Stop
          </button>
          <span className="CWASASpeed av0"></span>
        </div>

        {/* Status Display */}
        <div className="avatar-status">
          {currentSign && (
            <div className="current-sign-display">
              <span className="sign-label">Currently signing:</span>
              <span className="sign-word">{currentSign}</span>
            </div>
          )}
          {signWords.length > 0 && (
            <div className="signs-queue">
              <span className="queue-label">Sign sequence:</span>
              <span className="queue-words">{signWords.join(' → ')}</span>
            </div>
          )}
          {signWords.length === 0 && !isPlaying && (
            <p className="no-signs-message">Type a message to see avatar animation</p>
          )}
        </div>

        {/* Hidden URL Input (required by CWASA) */}
        <input 
          type="text" 
          id="URLText" 
          className="txtSiGMLURL av0" 
          style={{display: 'none'}} 
          defaultValue="" 
        />
      </div>
    </div>
  );
};

export default ISLAvatarPlayer;



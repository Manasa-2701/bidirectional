import React, { useEffect, useRef, useState } from "react";
import { io } from "socket.io-client";
import Peer from "peerjs";
import "./VideoCall.css";
import ISLAvatarPlayer from "./ISLAvatarPlayer";

const socket = io("http://localhost:3001");  // Connect to Node.js server

const VideoCall = ({ userPreference = 'text' }) => {
  const myVideo = useRef();
  const remoteVideo = useRef();
  const canvasRef = useRef();
  const [peerId, setPeerId] = useState("");
  const [remotePeerId, setRemotePeerId] = useState("");
  const [peer, setPeer] = useState(null);
  const [translation, setTranslation] = useState("");
  const [confidence, setConfidence] = useState(0);
  const [isTranslating, setIsTranslating] = useState(false);
  const [translationHistory, setTranslationHistory] = useState([]);
  const [isConnected, setIsConnected] = useState(false);
  const [error, setError] = useState("");
  
  // Text-to-Sign features
  const [inputText, setInputText] = useState("");
  const [signGestures, setSignGestures] = useState([]);
  const [currentGestureIndex, setCurrentGestureIndex] = useState(0);
  const [isShowingGestures, setIsShowingGestures] = useState(false);
  const [gestureHistory, setGestureHistory] = useState([]);
  
  // ISL features
  const [islGestures, setIslGestures] = useState([]);
  const [currentIslIndex, setCurrentIslIndex] = useState(0);
  const [isShowingIsl, setIsShowingIsl] = useState(false);
  const [islHistory, setIslHistory] = useState([]);
  const [availableIslWords, setAvailableIslWords] = useState([]);
  
  // Video call GIF sharing features
  const [receivedGifs, setReceivedGifs] = useState([]);
  const [isReceivingGifs, setIsReceivingGifs] = useState(false);
  
  // Text message features
  const [receivedMessages, setReceivedMessages] = useState([]);
  // Language selection and received alphabet (ASL) features
  const [sendLanguage, setSendLanguage] = useState("isl"); // 'isl' | 'asl'
  const [receivedAlphabet, setReceivedAlphabet] = useState([]);
  const [isReceivingAlphabet, setIsReceivingAlphabet] = useState(false);
  const [currentAlphabetIndex, setCurrentAlphabetIndex] = useState(0);
  
  // ISL Avatar features
  const [avatarSignWords, setAvatarSignWords] = useState([]);

  // Fallback: expand unknown words to letter-by-letter sequence (e.g., "eat" -> ["e","a","t"]).
  // This mirrors the behavior shown in reference demos where missing words are fingerspelled.
  const expandToLetterSequence = (words) => {
    if (!Array.isArray(words)) return [];
    const hasSignFor = (rawWord) => {
      if (!rawWord) return false;
      const k = rawWord.toLowerCase().trim();
      if (!availableIslWords || availableIslWords.length === 0) return false;
      const variants = [
        k,
        k.replace(/\s+/g, ' '),
        k.replace(/\s+/g, ''),
        k.replace(/\s+/g, '_'),
        k.replace(/\s+/g, '-'),
      ];
      return variants.some(v => availableIslWords.some(w => (w || '').toLowerCase() === v));
    };
    const result = [];
    for (const w of words) {
      if (typeof w !== 'string') continue;
      const trimmed = w.trim();
      // If a whole-word sign exists, keep it as-is
      if (hasSignFor(trimmed)) {
        result.push(trimmed);
      }
      // Else, if it looks like a single word without spaces and longer than 1, fingerspell it.
      else if (/^[a-z]+$/i.test(trimmed) && trimmed.length > 1) {
        result.push(...trimmed.split(''));
      } else if (trimmed.length > 0) {
        // Keep tokens like multi-word phrases or single letters as-is
        result.push(trimmed);
      }
    }
    return result;
  };

  useEffect(() => {
    // Generate a simple peer ID without external servers
    const generatePeerId = () => {
      return 'peer_' + Math.random().toString(36).substr(2, 9);
    };

    const peerId = generatePeerId();
    console.log("Generated peer ID:", peerId);
    
    // Set the peer ID immediately
    setPeerId(peerId);
    setIsConnected(true);
    setError("");
    
    // Join room with the generated peer ID
    socket.emit("join_room", { username: `user_${peerId}` });
    
    // Create a mock peer object for compatibility
    const mockPeer = {
      id: peerId,
      destroyed: false,
      destroy: () => {
        console.log("Mock peer destroyed");
      },
      call: (peerId, stream) => {
        console.log("Mock call to:", peerId);
        // This would be handled by our custom signaling
        return {
          answer: (stream) => console.log("Mock answer"),
          on: (event, callback) => {
            if (event === "stream") {
              // Simulate receiving a stream
              setTimeout(() => {
                if (remoteVideo.current) {
                  remoteVideo.current.srcObject = stream;
                }
              }, 1000);
            }
          }
        };
      },
      on: (event, callback) => {
        console.log("Mock peer event:", event);
      }
    };
    
    setPeer(mockPeer);

    navigator.mediaDevices.getUserMedia({ video: true, audio: true })
      .then((stream) => {
        myVideo.current.srcObject = stream;

        // Mock call handling for demo mode
        console.log("Camera stream ready for demo mode");

        socket.on("user-connected", (userId) => {
          console.log("User connected:", userId);
        });
        
        // Listen for received GIFs from other user
        socket.on("receive-gifs", (data) => {
          console.log("Received GIFs from:", data.senderId);
          console.log("Received GIFs data:", data);
          setReceivedGifs(data.gifs);
          setIsReceivingGifs(true);
        });

        // Listen for text messages and convert to sign language based on user preference
        socket.on("text_message", async (data) => {
          console.log("=== TEXT MESSAGE RECEIVED ===");
          console.log("Received text message:", data.message);
          console.log("From sender:", data.sender);
          console.log("User preference:", userPreference);
          console.log("=============================");
          
          // Store the text message for text mode users (hearing people)
          if (userPreference === 'text') {
            console.log("User is in text mode, storing message");
            setReceivedMessages(prev => [...prev, {
              message: data.message,
              sender: data.sender || data.senderId,
              timestamp: data.timestamp || new Date()
            }]);
          }
          // For ISL users: play animated avatar with SiGML sign words
          else if (userPreference.toUpperCase() === 'ISL') {
            try {
              console.log('Converting received text to ISL avatar signs...');
              const response = await fetch('http://localhost:5000/convert_text_to_avatar', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text: data.message })
              });
              if (!response.ok) {
                console.error('Avatar conversion failed with status', response.status);
                return;
              }
              const json = await response.json();
              if (json.success && json.result && Array.isArray(json.result.sign_words)) {
                console.log('Received ISL sign words:', json.result.sign_words);
                // Apply client-side fallback to fingerspell unknown words
                setAvatarSignWords(expandToLetterSequence(json.result.sign_words));
              } else {
                console.warn('No ISL sign words returned for text:', data.message);
              }
            } catch (e) {
              console.error('Error converting text to ISL avatar:', e);
            }
          }
          // For ASL/BSL users: convert to GIFs
          else {
            console.log(`User is in ${userPreference} mode, converting to GIFs`);
            try {
              const datasetType = userPreference.toUpperCase();
              console.log(`Switching to ${datasetType} dataset`);
              const switchResponse = await fetch('http://localhost:5000/switch_dataset', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ dataset_type: datasetType })
              });
              if (!switchResponse.ok) {
                console.error('Failed to switch dataset:', switchResponse.status);
                return;
              }
              await switchResponse.json();
              console.log(`Converting text "${data.message}" to GIFs using ${datasetType}`);
              const response = await fetch('http://localhost:5000/convert_text_to_gifs', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text: data.message, dataset_type: datasetType })
              });
              if (response.ok) {
                const gifData = await response.json();
                if (gifData.success && gifData.sentences && gifData.sentences.length > 0) {
                  const allGifPaths = [];
                  gifData.sentences.forEach(sentence => { allGifPaths.push(...sentence.gif_paths); });
                  if (allGifPaths.length > 0) {
                    setReceivedGifs(allGifPaths);
                    setIsReceivingGifs(true);
                  }
                }
              } else {
                console.error('Failed to convert text to GIFs:', response.status);
              }
            } catch (error) {
              console.error('Error converting text to GIFs:', error);
            }
          }
        });
        // Listen for received ASL alphabet sequences
        socket.on("receive-alphabet", (data) => {
          console.log("Received ASL alphabet from:", data.senderId);
          setReceivedAlphabet(data.alphabet);
          setCurrentAlphabetIndex(0);
          setIsReceivingAlphabet(true);
        });
        
        // Listen for GIF navigation commands
      })
      .catch((err) => {
        setError("Could not access camera: " + err.message);
      });

    // Load available ISL words
    loadAvailableIslWords();

    return () => {
      if (mockPeer && !mockPeer.destroyed) {
        mockPeer.destroy();
      }
    };
  }, []);

  const loadAvailableIslWords = async () => {
    try {
      const response = await fetch("http://localhost:5000/get_isl_words");
      const data = await response.json();
      setAvailableIslWords(data.isl_words);
    } catch (error) {
      console.error("Error loading ISL words:", error);
    }
  };

  const callUser = () => {
    if (peer && remotePeerId) {
      navigator.mediaDevices.getUserMedia({ video: true, audio: true })
        .then((stream) => {
          console.log("Initiating call to:", remotePeerId);
          // For now, just show a message that the call feature is in demo mode
          setError("Call feature is in demo mode. Peer ID is displayed for testing purposes.");
          
          // In a real implementation, this would use WebRTC signaling
          const call = peer.call(remotePeerId, stream);
          call.on("stream", (userStream) => {
            remoteVideo.current.srcObject = userStream;
            console.log("Call connected successfully");
          });
          call.on("error", (err) => {
            console.error("Call error:", err);
            setError("Call failed: " + err.message);
          });
        })
        .catch((err) => {
          console.error("Media access error:", err);
          setError("Could not access camera/microphone: " + err.message);
        });
    } else {
      setError("Enter a valid Peer ID to call.");
    }
  };

  const startRealTimeTranslation = () => {
    setIsTranslating(true);
    setError("");
    
    const translateInterval = setInterval(async () => {
      if (!isTranslating) {
        clearInterval(translateInterval);
        return;
      }

      try {
        const response = await fetch("http://localhost:5000/translate_realtime", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
        });
        
        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.error) {
          setError(data.error);
          return;
        }

        setTranslation(data.translation);
        setConfidence(data.confidence);

        // Add to history if it's a meaningful translation
        if (data.translation && data.translation !== "NO_HANDS_DETECTED" && data.translation !== "UNCERTAIN") {
          setTranslationHistory(prev => [...prev, {
            text: data.translation,
            confidence: data.confidence,
            timestamp: new Date().toLocaleTimeString()
          }]);
        }
      } catch (error) {
        setError("Translation error: " + error.message);
      }
    }, 1000); // Translate every second

    // Cleanup function
    return () => clearInterval(translateInterval);
  };

  const stopRealTimeTranslation = () => {
    setIsTranslating(false);
  };

  const clearHistory = () => {
    setTranslationHistory([]);
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
  };

  // Text-to-Sign functions
  const convertTextToSign = async () => {
    if (!inputText.trim()) {
      setError("Please enter some text to convert");
      return;
    }

    try {
      const response = await fetch("http://localhost:5000/text_to_sign", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: inputText }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      
      if (data.error) {
        setError(data.error);
        return;
      }

      setSignGestures(data.gestures);
      setCurrentGestureIndex(0);
      setIsShowingGestures(true);
      setError("");

      // Add to gesture history
      setGestureHistory(prev => [...prev, {
        text: inputText,
        gestures: data.gestures,
        timestamp: new Date().toLocaleTimeString()
      }]);

    } catch (error) {
      setError("Text-to-sign error: " + error.message);
    }
  };

  // ISL functions
  const convertTextToIsl = async () => {
    if (!inputText.trim()) {
      setError("Please enter some text to convert");
      return;
    }

    try {
      const response = await fetch("http://localhost:5000/text_to_isl", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: inputText }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      
      if (data.error) {
        setError(data.error);
        return;
      }

      setIslGestures(data.gestures);
      setCurrentIslIndex(0);
      setIsShowingIsl(true);
      setError("");

      // Add to ISL history
      setIslHistory(prev => [...prev, {
        text: inputText,
        gestures: data.gestures,
        timestamp: new Date().toLocaleTimeString()
      }]);

    } catch (error) {
      setError("Text-to-ISL error: " + error.message);
    }
  };

  // Unified function to send messages based on user preference
  const sendTextToCall = async () => {
    if (!inputText.trim()) {
      setError("Please enter some text to convert");
      return;
    }

    // Note: ISL avatar playback can work locally without a call connection.
    // We only require a connection for sending to the remote peer.

    try {
      // CORRECT LOGIC:
      // - Text users (hearing people) send plain text messages
      // - Sign language users (deaf people) send avatar animations for ISL or GIFs for ASL/BSL
      
      if (userPreference === "text") {
        // Text user (hearing person): Send as plain text message via Socket.IO (connection not required)
        socket.emit("text_message", {
          message: inputText,
          senderId: peerId,
          senderType: "text"
        });
      } else if (userPreference.toUpperCase() === "ISL" || userPreference.toUpperCase() === "ASL") {
        // ISL user: Use animated avatar
        const response = await fetch("http://localhost:5000/convert_text_to_avatar", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text: inputText }),
        });

        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        if (!data.success || !data.result) {
          setError(data.error || "Failed to convert text to avatar");
          return;
        }

        // Update local avatar with sign words (fingerspell fallback applied)
        console.log('🎬 Avatar sign words:', data.result.sign_words);
        setAvatarSignWords(expandToLetterSequence(data.result.sign_words));

        // Send sign words to the other person via Socket.IO (only if connected)
        if (isConnected) {
          socket.emit("send-avatar-signs", {
            signWords: data.result.sign_words,
            originalText: inputText,
            senderId: peerId,
            senderType: userPreference
          });
        }
      } else {
        // ASL/BSL user: Use GIF system
        const datasetType = userPreference.toUpperCase();
        
        // First switch to the correct dataset
        await fetch("http://localhost:5000/switch_dataset", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ dataset_type: datasetType }),
        });
        
        const response = await fetch("http://localhost:5000/convert_text_to_gifs", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ 
            text: inputText,
            dataset_type: datasetType
          }),
        });

        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        if (data.error) {
          setError(data.error);
          return;
        }

        // Extract all GIF paths from the response
        const allGifPaths = [];
        data.sentences.forEach(sentence => {
          allGifPaths.push(...sentence.gif_paths);
        });

        if (allGifPaths.length === 0) {
          setError(`No ${datasetType} GIFs found for the entered text`);
          return;
        }

        // Send GIFs to the other person via Socket.IO (only if connected)
        console.log(`Sending ${datasetType} GIFs:`, allGifPaths);
        if (isConnected) {
          socket.emit("send-gifs", {
            gifs: allGifPaths,
            originalText: inputText,
            senderId: peerId,
            senderType: userPreference
          });
        }
      }

      setError("");
      setInputText(""); // Clear input after sending

    } catch (error) {
      setError("Error sending message: " + error.message);
    }
  };


  const nextGesture = () => {
    if (currentGestureIndex < signGestures.length - 1) {
      setCurrentGestureIndex(currentGestureIndex + 1);
    }
  };

  const previousGesture = () => {
    if (currentGestureIndex > 0) {
      setCurrentGestureIndex(currentGestureIndex - 1);
    }
  };

  const stopShowingGestures = () => {
    setIsShowingGestures(false);
    setSignGestures([]);
    setCurrentGestureIndex(0);
  };

  const clearGestureHistory = () => {
    setGestureHistory([]);
  };

  // ISL navigation
  const nextIslGesture = () => {
    if (currentIslIndex < islGestures.length - 1) {
      setCurrentIslIndex(currentIslIndex + 1);
    }
  };

  const previousIslGesture = () => {
    if (currentIslIndex > 0) {
      setCurrentIslIndex(currentIslIndex - 1);
    }
  };

  const stopShowingIsl = () => {
    setIsShowingIsl(false);
    setIslGestures([]);
    setCurrentIslIndex(0);
  };

  const clearIslHistory = () => {
    setIslHistory([]);
  };

  const getCurrentIslGesture = () => {
    if (islGestures.length === 0 || currentIslIndex >= islGestures.length) {
      return null;
    }
    return islGestures[currentIslIndex];
  };

  return (
    <div className="video-call-container">
      <div className="header">
        <h1>🤟 Sign Language Translator</h1>
        <div className="status">
          <span className={`status-indicator ${isConnected ? 'connected' : 'disconnected'}`}>
            {isConnected ? '🟢 Connected' : '🔴 Disconnected'}
          </span>
          {!isConnected && (
            <button 
              onClick={() => window.location.reload()} 
              className="retry-btn"
            >
              🔄 Retry
            </button>
          )}
          {isConnected && (
            <span className="connection-info">
              📡 Demo Mode - Peer ID: {peerId}
            </span>
          )}
        </div>
      </div>

      {error && (
        <div className="error-message">
          ⚠️ {error}
          <button onClick={() => setError("")}>✕</button>
        </div>
      )}

      <div className="main-content">
        <div className="video-section">
          <div className="video-container">
            <h3>📹 Your Video</h3>
            <video 
              ref={myVideo} 
              autoPlay 
              muted 
              className="video-stream"
            />
          </div>
          
          <div className="video-container">
            <h3>👥 Remote Video</h3>
            <video 
              ref={remoteVideo} 
              autoPlay 
              className="video-stream"
            />
          </div>
        </div>

        <div className="controls-section">
          <div className="peer-controls">
            <h3>📞 Video Call Setup</h3>
            <div className="input-group">
              <label>Your ID:</label>
              <input
                type="text"
                value={peerId}
                readOnly
                className="peer-id-input"
              />
            </div>
            <div className="input-group">
              <label>Remote Peer ID:</label>
              <input
                type="text"
                placeholder="Enter Peer ID to call"
                value={remotePeerId}
                onChange={(e) => setRemotePeerId(e.target.value)}
                className="peer-input"
              />
            </div>
            <button onClick={callUser} className="call-button">
              📞 Start Call
            </button>
          </div>

          <div className="gif-sharing-controls">
            <h3>
              {userPreference === 'text' && '💬 Send Text Message (Hearing Person)'}
              {userPreference.toUpperCase() === 'ISL' && '🙏 Send Text as ISL Avatar (Deaf Person)'}
              {userPreference === 'asl' && '🤟 Send Text as ASL GIFs (Deaf Person)'}
              {userPreference === 'bsl' && '👋 Send Text as BSL GIFs (Deaf Person)'}
            </h3>
            <div className="input-group">
              <label>Type your message:</label>
              <textarea
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                placeholder={
                  userPreference === 'text' 
                    ? "Type your message to send as text..."
                    : userPreference.toUpperCase() === 'ISL'
                      ? "Type text to convert to ISL Avatar animations..."
                      : `Type text to convert to ${userPreference.toUpperCase()} GIFs...`
                }
                className="text-input"
                rows="3"
              />
            </div>
            {userPreference !== 'text' && (
              <div className="input-group">
                <label>Current Mode:</label>
                <div className="current-mode">
                  {userPreference.toUpperCase() === 'ISL' && '🙏 Indian Sign Language (Avatar)'}
                  {userPreference === 'asl' && '🤟 American Sign Language (GIFs)'}
                  {userPreference === 'bsl' && '👋 British Sign Language (GIFs)'}
                </div>
              </div>
            )}
            <button onClick={sendTextToCall} className="send-gif-button">
              {userPreference === 'text' && '📤 Send Text'}
              {userPreference.toUpperCase() === 'ISL' && '🙏 Send ISL Avatar'}
              {userPreference === 'asl' && '🤟 Send ASL GIFs'}
              {userPreference === 'bsl' && '👋 Send BSL GIFs'}
            </button>
            <div className="gif-info">
              <p>💡 <strong>How it works:</strong></p>
              <ul>
                {userPreference === 'text' && (
                  <>
                    <li>You are a hearing person</li>
                    <li>Type your message and click Send</li>
                    <li>Message will be sent as text</li>
                    <li>Deaf person will see your text converted to their sign language</li>
                  </>
                )}
                {(userPreference === 'isl' || userPreference === 'asl' || userPreference === 'bsl') && (
                  <>
                    <li>You are a deaf person using {userPreference.toUpperCase()}</li>
                    <li>Type text and click Send</li>
                    <li>Text will be converted to {userPreference.toUpperCase()} GIFs</li>
                    <li>Hearing person will see your GIFs to understand your signs</li>
                  </>
                )}
              </ul>
            </div>
          </div>
        </div>

        {/* Animated Avatar Player Section (for ISL/ASL users) */}
        {(userPreference.toUpperCase() === 'ISL' || userPreference.toUpperCase() === 'ASL') && (
          <div className="isl-avatar-section">
            <ISLAvatarPlayer 
              signWords={avatarSignWords} 
              onPlayComplete={() => setAvatarSignWords([])}
              signFilesBase={userPreference.toUpperCase() === 'ASL' ? '/ASLSignFiles/' : '/SignFiles/'}
              title={userPreference.toUpperCase() === 'ASL' ? 'ASL Animated Avatar' : 'ISL Animated Avatar'}
            />
          </div>
        )}

        {/* Received Text Messages Section (for text users) */}
        {userPreference === 'text' && receivedMessages.length > 0 && (
          <div className="received-messages-section">
            <h3>💬 Received Text Messages (You are in TEXT mode)</h3>
            <div className="messages-list">
              {receivedMessages.map((msg, index) => (
                <div key={index} className="message-item">
                  <div className="message-content">
                    <strong>{msg.sender}:</strong> {msg.message}
                  </div>
                  <div className="message-time">
                    {new Date(msg.timestamp).toLocaleTimeString()}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Received GIFs Section */}
        {isReceivingGifs && receivedGifs.length > 0 && (
          <div className="received-gifs-section">
            <h3>
              📥 Received GIFs from Call (You are in {userPreference.toUpperCase()} mode)
              {userPreference !== 'text' && (
                <span className="conversion-info">
                  (Text converted to {userPreference.toUpperCase()})
                </span>
              )}
            </h3>
            <div className="received-gifs-display">
              <h4>Showing all {receivedGifs.length} GIFs</h4>
              <div className="gifs-grid">
                {receivedGifs.map((gifPath, index) => (
                  <div key={index} className="gif-item">
                    <img 
                      src={`http://localhost:5000/serve_gif?path=${encodeURIComponent(gifPath)}`}
                      alt={`Sign language GIF ${index + 1}`}
                      className="received-gif"
                    />
                    <div className="gif-label">GIF {index + 1}</div>
                  </div>
                ))}
              </div>
              <button 
                onClick={() => setIsReceivingGifs(false)}
                className="close-gifs-button"
              >
                Close GIFs
              </button>
            </div>
          </div>
        )}


      </div>
    </div>
  );
};

export default VideoCall;

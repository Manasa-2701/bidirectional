import React, { useEffect, useRef, useState } from "react";
import { io } from "socket.io-client";
// WebRTC - we'll use native RTCPeerConnection with Socket.IO signaling
import "./VideoCall.css";
import ISLAvatarPlayer from "./ISLAvatarPlayer";
import { SOCKET_URL, FLASK_URL } from "./config";

const socket = io(SOCKET_URL, {
  reconnection: true,
  reconnectionDelay: 1000,
  reconnectionAttempts: 10,
  transports: ["websocket", "polling"],
  autoConnect: true,
});

const VideoCall = ({ userPreference = 'text' }) => {
  const myVideo = useRef();
  const remoteVideo = useRef();
  const canvasRef = useRef();
  const overlayRef = useRef();
  const isTranslatingRef = useRef(false);
  const [peerId, setPeerId] = useState("");
  const [remotePeerId, setRemotePeerId] = useState("");
  const [remoteSocketId, setRemoteSocketId] = useState(null);
  const pcRef = useRef(null);
  const localStreamRef = useRef(null);
  const [translation, setTranslation] = useState("");
  const [confidence, setConfidence] = useState(0);
  const [isTranslating, setIsTranslating] = useState(false);
  const [numHands, setNumHands] = useState(0);
  const [framesBuffered, setFramesBuffered] = useState(0);
  const [framesNeeded, setFramesNeeded] = useState(30);
  const [sttLoaded, setSttLoaded] = useState(null);
  const [sttModelPath, setSttModelPath] = useState('');
  const [alphabetModelStatus, setAlphabetModelStatus] = useState(null);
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

  // Prefer real ISL words from the dataset; fallback to letters per missing word
  const buildPreferredSignWords = (text) => {
    if (!text || typeof text !== 'string') return [];
    const tokens = text.split(/\s+/).filter(Boolean);
    const hasWord = (w) => Array.isArray(availableIslWords) && availableIslWords.includes(w.toLowerCase());
    const result = [];
    tokens.forEach((tok) => {
      const key = tok.toLowerCase();
      if (hasWord(key)) {
        result.push(tok);
      } else {
        // fallback to per-letter fingerspelling for this token
        tok.split('').forEach((ch) => result.push(ch));
      }
    });
    return result;
  };

  // Normalize provided sign words by replacing unknown words with letters
  const normalizeSignWords = (arr) => {
    const words = Array.isArray(arr) ? arr : [];
    if (!Array.isArray(availableIslWords) || availableIslWords.length === 0) return words;
    const hasWord = (w) => availableIslWords.includes(String(w).toLowerCase());
    const out = [];
    words.forEach((tok) => {
      const s = String(tok || '').trim();
      if (!s) return;
      if (s.length > 1 && !hasWord(s.toLowerCase())) {
        // replace missing word with its letters
        s.split('').forEach((ch) => out.push(ch));
      } else {
        out.push(s);
      }
    });
    return out;
  };

  // Helper: apply avatar words; if only letters, also trigger alphabet viewer
  const applyAvatarWordsWithAlphabetFallback = (arr) => {
    const words = Array.isArray(arr) ? arr : [];
    setAvatarSignWords(words);
    // If we only have single-letter tokens, also show alphabet sequence
    if (words.length > 0 && words.every(w => typeof w === 'string' && w.length === 1)) {
      setReceivedAlphabet(words);
      setCurrentAlphabetIndex(0);
      setIsReceivingAlphabet(true);
    }
  };

  useEffect(() => {
    const generatePeerId = () => 'peer_' + Math.random().toString(36).substr(2, 9);
    const myId = generatePeerId();
    setPeerId(myId);
    setIsConnected(true);
    setError("");

    // Join signaling rooms
    socket.emit("join_room", { username: `user_${myId}` });
    socket.emit("webrtc_join", { username: `user_${myId}` });

    // Create RTCPeerConnection
    const pc = new RTCPeerConnection({
      iceServers: [
        { urls: 'stun:stun.l.google.com:19302' },
      ]
    });
    pcRef.current = pc;

    pc.onicecandidate = (e) => {
      if (e.candidate) {
        socket.emit('webrtc_ice_candidate', { candidate: e.candidate });
      }
    };
    pc.ontrack = (e) => {
      if (remoteVideo.current) {
        remoteVideo.current.srcObject = e.streams[0];
      }
    };

    navigator.mediaDevices.getUserMedia({ video: true, audio: true })
      .then((stream) => {
        localStreamRef.current = stream;
        if (myVideo.current) myVideo.current.srcObject = stream;
        stream.getTracks().forEach(track => pc.addTrack(track, stream));

        socket.on("user-connected", (userId) => {
          console.log("User connected:", userId);
        });
        // WebRTC signaling
        socket.on('webrtc_peer_joined', async ({ socketId }) => {
          try {
            setRemoteSocketId(socketId);
            const offer = await pc.createOffer();
            await pc.setLocalDescription(offer);
            socket.emit('webrtc_offer', { to: socketId, sdp: offer });
          } catch (err) {
            console.error('Offer error', err);
          }
        });

        socket.on('webrtc_offer', async ({ from, sdp }) => {
          try {
            setRemoteSocketId(from);
            await pc.setRemoteDescription(new RTCSessionDescription(sdp));
            const answer = await pc.createAnswer();
            await pc.setLocalDescription(answer);
            socket.emit('webrtc_answer', { to: from, sdp: answer });
          } catch (err) {
            console.error('Answer error', err);
          }
        });

        socket.on('webrtc_answer', async ({ from, sdp }) => {
          try {
            setRemoteSocketId(from);
            await pc.setRemoteDescription(new RTCSessionDescription(sdp));
          } catch (err) {
            console.error('Set remote answer error', err);
          }
        });

        socket.on('webrtc_ice_candidate', async ({ from, candidate }) => {
          try {
            setRemoteSocketId(prev => prev || from);
            if (candidate) {
              await pc.addIceCandidate(new RTCIceCandidate(candidate));
            }
          } catch (err) {
            console.error('Add ICE error', err);
          }
        });
        
        // Listen for received GIFs from other user
        socket.on("receive-gifs", (data) => {
          console.log("Received GIFs from:", data.senderId);
          console.log("Received GIFs data:", data);
          setReceivedGifs(data.gifs);
          setIsReceivingGifs(true);
        });

        // Listen for real-time sign-to-text; TEXT users see text, ISL users auto-play avatar
        socket.on('realtime_translation_received', async (data) => {
          console.log('Received realtime translation:', data);
          if (!data || !data.translation) return;
          const detectedWord = String(data.translation).trim();
          if (!detectedWord || detectedWord === 'UNCERTAIN' || detectedWord === 'NO_HANDS_DETECTED') return;

          if (userPreference === 'text') {
            setReceivedMessages(prev => [...prev, {
              message: detectedWord,
              sender: data.sender || data.senderId || 'Sign Language User',
              timestamp: new Date(),
              confidence: data.confidence || 0,
              type: 'sign_detection'
            }]);
            return;
          }

          if (userPreference && userPreference.toLowerCase() === 'isl') {
            // Minimal change: prefer local SiGML if available (lowercased)
            const lower = detectedWord.toLowerCase();
            if (Array.isArray(availableIslWords) && availableIslWords.includes(lower)) {
              applyAvatarWordsWithAlphabetFallback([lower]);
              return;
            }
            try {
              const resp = await fetch(`${FLASK_URL}/convert_text_to_avatar`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text: detectedWord })
              });
              if (resp.ok) {
                const json = await resp.json();
                const words = (json && json.result && Array.isArray(json.result.sign_words)) ? json.result.sign_words : [];
                if (words.length > 0) {
                  const normalized = normalizeSignWords(words);
                  applyAvatarWordsWithAlphabetFallback(normalized);
                } else {
                  const preferred = buildPreferredSignWords(detectedWord);
                  applyAvatarWordsWithAlphabetFallback(preferred.length > 0 ? preferred : expandToLetterSequence([detectedWord]));
                }
              } else {
                const preferred = buildPreferredSignWords(detectedWord);
                applyAvatarWordsWithAlphabetFallback(preferred.length > 0 ? preferred : expandToLetterSequence([detectedWord]));
              }
            } catch (e) {
              console.error('ISL auto-play failed:', e);
              const preferred = buildPreferredSignWords(detectedWord);
              applyAvatarWordsWithAlphabetFallback(preferred.length > 0 ? preferred : expandToLetterSequence([detectedWord]));
            }
            return;
          }

          // ASL users: auto-convert detected word to GIFs
          if (userPreference && userPreference.toLowerCase() === 'asl') {
            try {
              await fetch(`${FLASK_URL}/switch_dataset`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ dataset_type: 'ASL' })
              });
              const resp = await fetch(`${FLASK_URL}/convert_text_to_gifs`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text: detectedWord, dataset_type: 'ASL' })
              });
              if (resp.ok) {
                const gifData = await resp.json();
                if (gifData.success && Array.isArray(gifData.sentences) && gifData.sentences.length > 0) {
                  const allGifPaths = [];
                  gifData.sentences.forEach(s => Array.isArray(s.gif_paths) && allGifPaths.push(...s.gif_paths));
                  if (allGifPaths.length > 0) {
                    setReceivedGifs(allGifPaths);
                    setIsReceivingGifs(true);
                  }
                }
              }
            } catch (e) {
              console.error('ASL GIF playback failed:', e);
            }
          }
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
              const response = await fetch(`${FLASK_URL}/convert_text_to_avatar`, {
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
                const words = json.result.sign_words;
                if (words.length > 0) {
                  const normalized = normalizeSignWords(words);
                  applyAvatarWordsWithAlphabetFallback(normalized);
                } else {
                  const preferred = buildPreferredSignWords(data.message);
                  applyAvatarWordsWithAlphabetFallback(preferred.length > 0 ? preferred : expandToLetterSequence([data.message]));
                }
              } else {
                console.warn('No ISL sign words returned for text:', data.message);
                const preferred = buildPreferredSignWords(data.message);
                applyAvatarWordsWithAlphabetFallback(preferred.length > 0 ? preferred : expandToLetterSequence([data.message]));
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
              const switchResponse = await fetch(`${FLASK_URL}/switch_dataset`, {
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
              const response = await fetch(`${FLASK_URL}/convert_text_to_gifs`, {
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

    // Do not auto-start; user will control with Start Translation button

    // Check STT backend status once at startup
    checkSttStatus();

    return () => {
      try {
        socket.off('webrtc_peer_joined');
        socket.off('webrtc_offer');
        socket.off('webrtc_answer');
        socket.off('webrtc_ice_candidate');
        if (pcRef.current) {
          pcRef.current.getSenders().forEach(s => pcRef.current.removeTrack(s));
          pcRef.current.close();
          pcRef.current = null;
        }
        if (localStreamRef.current) {
          localStreamRef.current.getTracks().forEach(t => t.stop());
          localStreamRef.current = null;
        }
      } catch {}
    };
  }, []);

  // Keep overlay canvas size in sync with video element size
  useEffect(() => {
    const syncOverlaySize = () => {
      const video = myVideo.current;
      const overlay = overlayRef.current;
      if (!video || !overlay) return;
      const w = video.videoWidth || video.clientWidth || 640;
      const h = video.videoHeight || video.clientHeight || 480;
      if (w && h && (overlay.width !== w || overlay.height !== h)) {
        overlay.width = w;
        overlay.height = h;
      }
    };
    const interval = setInterval(syncOverlaySize, 500);
    return () => clearInterval(interval);
  }, []);

  const checkSttStatus = async () => {
    try {
      const res = await fetch(`${FLASK_URL}/stt_debug_status`);
      if (!res.ok) return;
      const j = await res.json();
      setSttLoaded(Boolean(j.loaded));
      setSttModelPath(j.model_path || '');
    } catch (e) {
      // ignore
    }
  };

  const loadAvailableIslWords = async () => {
    try {
      const response = await fetch(`${FLASK_URL}/get_isl_words`);
      const data = await response.json();
      const words = Array.isArray(data.isl_words) ? data.isl_words : [];
      setAvailableIslWords(words.map(w => (w || '').toLowerCase()));
    } catch (error) {
      console.error("Error loading ISL words:", error);
    }
  };

  const callUser = async () => {
    try {
      if (!pcRef.current || !remoteSocketId) {
        setError("Connection not ready yet. Please wait.");
        return;
      }
      const offer = await pcRef.current.createOffer();
      await pcRef.current.setLocalDescription(offer);
      socket.emit('webrtc_offer', { to: remoteSocketId, sdp: offer });
      console.log('Manual call initiated (offer sent).');
    } catch (err) {
      console.error('Manual call error:', err);
      setError('Call failed: ' + err.message);
    }
  };

  const startRealTimeTranslation = () => {
    setIsTranslating(true);
    isTranslatingRef.current = true;
    setError("");
    
    const loop = async () => {
      // Check the ref instead of the state variable to avoid closure issues
      if (!isTranslatingRef.current) {
        console.log('Translation stopped, exiting loop');
        return;
      }
      
      try {
        const video = myVideo.current;
        const canvas = canvasRef.current;
        
        // Check if video is ready and has valid dimensions
        if (!video || !canvas) {
          console.warn('Video or canvas not available');
          if (isTranslatingRef.current) setTimeout(loop, 800);
          return;
        }
        
        const videoWidth = video.videoWidth || video.clientWidth || 640;
        const videoHeight = video.videoHeight || video.clientHeight || 480;
        
        // Ensure video is actually playing and has valid dimensions
        if (videoWidth === 0 || videoHeight === 0) {
          console.warn('Video not ready, dimensions:', videoWidth, videoHeight);
          if (isTranslatingRef.current) setTimeout(loop, 800);
          return;
        }
        
        const ctx = canvas.getContext('2d');
        canvas.width = videoWidth;
        canvas.height = videoHeight;
        
        // Draw the current video frame to canvas
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        
        // Extract frame as blob
        await new Promise((resolve) => {
          canvas.toBlob(async (blob) => {
            if (!blob) {
              console.error('Failed to create blob from canvas');
              resolve();
              return;
            }
            
            try {
              const formData = new FormData();
              formData.append('image', blob, 'frame.jpg');
              formData.append('session_id', peerId || 'default');
              
              console.log('Sending frame to backend...');
              const response = await fetch(`${FLASK_URL}/stt_predict_image`, { 
                method: 'POST', 
                body: formData 
              });
              
              if (response.ok) {
                const data = await response.json();
                if (!data.error) {
                  const detectedText = data.text || data.translation || '';
                  const conf = typeof data.confidence === 'number' ? data.confidence : 0;
                  setTranslation(detectedText);
                  setConfidence(conf);
                  setNumHands(typeof data.num_hands === 'number' ? data.num_hands : (detectedText && detectedText !== 'NO_HANDS_DETECTED' ? 1 : 0));
                  if (typeof data.frames_buffered === 'number') setFramesBuffered(data.frames_buffered);
                  if (typeof data.frames_needed === 'number') setFramesNeeded(data.frames_needed);
                  
                  console.log(`Frame processed: ${data.frames_buffered || 0}/${data.frames_needed || 0} frames, detected: ${detectedText}, model: ${data.model_type || 'unknown'}, confidence: ${conf}`);
                  
                  // Show detection even if uncertain, but with lower confidence
                  if (detectedText && detectedText !== 'NO_HANDS_DETECTED') {
                    // For word model, show results with moderate confidence (0.3)
                    // For sequence model, require higher confidence
                    const shouldShow = data.model_type === 'word' 
                      ? (detectedText !== 'UNCERTAIN' && conf > 0.3)
                      : data.model_type === 'alphabet'
                      ? (detectedText !== 'UNCERTAIN' && conf > 0.05)
                      : (detectedText !== 'UNCERTAIN' && conf > 0.5);
                    
                    if (shouldShow) {
                      setTranslationHistory(prev => [...prev, { text: detectedText, confidence: conf, timestamp: new Date().toLocaleTimeString() }]);
                      // Send detected word to connected users (especially text users)
                      console.log(`[SIGN USER] Sending detected word "${detectedText}" to connected users (confidence: ${conf.toFixed(3)})`);
                      socket.emit('share_realtime_translation', { 
                        translation: detectedText, 
                        confidence: conf, 
                        senderId: peerId,
                        model_type: data.model_type || 'unknown'
                      });
                    } else if ((data.model_type === 'word' || data.model_type === 'alphabet') && conf > 0.01) {
                      // Even if confidence is very low, show it for debugging (but don't add to history)
                      console.log(`[DEBUG] Low confidence detection: ${detectedText} (${conf})`);
                    }
                  }
                  
                  // Draw hand landmarks overlay if present
                  try {
                    const overlay = overlayRef.current;
                    if (overlay && data.hand_landmarks) {
                      const ctx2 = overlay.getContext('2d');
                      const w = overlay.width;
                      const h = overlay.height;
                      ctx2.clearRect(0, 0, w, h);
                      const drawPoints = (pts, color) => {
                        ctx2.fillStyle = color;
                        ctx2.strokeStyle = color;
                        for (const p of pts) {
                          const x = Math.max(0, Math.min(w, p.x * w));
                          const y = Math.max(0, Math.min(h, p.y * h));
                          ctx2.beginPath();
                          ctx2.arc(x, y, 3, 0, Math.PI * 2);
                          ctx2.fill();
                        }
                      };
                      drawPoints(data.hand_landmarks.left || [], '#00ff88');
                      drawPoints(data.hand_landmarks.right || [], '#ffcc00');
                    }
                  } catch (e) {
                    console.warn('Error drawing landmarks:', e);
                  }
                } else {
                  console.error('Backend error:', data.error);
                }
              } else {
                console.error('Backend request failed:', response.status, response.statusText);
              }
            } catch (e) {
              console.error('Error processing frame:', e);
            } finally {
              resolve();
            }
          }, 'image/jpeg', 0.95);
        });
      } catch (e) {
        console.error('Error in translation loop:', e);
      } finally {
        // Continue loop if still translating
        // Use a shorter interval (500ms) to capture frames faster for better detection
        if (isTranslatingRef.current) {
          setTimeout(loop, 500);
        }
      }
    };
    
    // Start the loop
    loop();
  };

  const stopRealTimeTranslation = () => {
    setIsTranslating(false);
    isTranslatingRef.current = false;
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
      const response = await fetch(`${FLASK_URL}/text_to_sign`, {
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
      const response = await fetch(`${FLASK_URL}/text_to_isl`, {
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
        const response = await fetch(`${FLASK_URL}/convert_text_to_avatar`, {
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

        // Update local avatar with sign words (prefer provided words; else dataset words; else letters)
        console.log('🎬 Avatar sign words:', data.result.sign_words);
        const signWords = data.result.sign_words || [];
        if (signWords.length > 0) {
          const normalized = normalizeSignWords(signWords);
          applyAvatarWordsWithAlphabetFallback(normalized);
        } else {
          const preferred = buildPreferredSignWords(inputText);
          applyAvatarWordsWithAlphabetFallback(preferred.length > 0 ? preferred : expandToLetterSequence([inputText]));
        }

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
        await fetch(`${FLASK_URL}/switch_dataset`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ dataset_type: datasetType }),
        });
        
        const response = await fetch(`${FLASK_URL}/convert_text_to_gifs`, {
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
            <div style={{ position: 'relative', display: 'inline-block' }}>
              <video 
                ref={myVideo} 
                autoPlay 
                muted 
                className="video-stream"
                style={{ display: 'block' }}
              />
              <canvas 
                ref={overlayRef}
                style={{ position: 'absolute', left: 0, top: 0, pointerEvents: 'none' }}
                width={640}
                height={480}
              />
            </div>
            <canvas ref={canvasRef} style={{ display: 'none' }} />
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
            {sttLoaded !== null && (
              <div className="input-group">
                <label>STT Model:</label>
                <div className="current-mode">
                  {sttLoaded ? `Loaded ✓ (${sttModelPath || 'model found'})` : 'Not loaded ✗'}
                </div>
              </div>
            )}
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

          {(userPreference === 'isl' || userPreference === 'asl' || userPreference === 'bsl') && (
            <div className="realtime-stt-controls">
              <h3>🕒 Real-time Sign → Text</h3>
              <div className="detection-buttons">
                {!isTranslating ? (
                  <button onClick={startRealTimeTranslation} className="start-detection-button">
                    ▶️ Start Translation
                  </button>
                ) : (
                  <button onClick={stopRealTimeTranslation} className="stop-detection-button">
                    ⏹️ Stop Translation
                  </button>
                )}
              </div>
              <div className="detection-status">
                <span className={`status-indicator ${numHands > 0 ? 'connected' : 'disconnected'}`}>
                  {numHands > 0 ? `🖐️ Hands detected: ${numHands}` : '🙌 No hands detected'}
                </span>
                <span style={{ marginLeft: 12 }}>
                  📷 Frames: {framesBuffered}/{framesNeeded}
                </span>
              </div>
              <div className="current-detection">
                <h4>Current Detection:</h4>
                <div className="detection-display">
                  <span className="detection-text">{translation || 'No sign detected yet'}</span>
                  {confidence > 0 && (
                    <span className="confidence">Confidence: {(confidence * 100).toFixed(1)}%</span>
                  )}
                </div>
              </div>
            </div>
          )}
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
            <h3>💬 Received Messages (You are in TEXT mode)</h3>
            <div className="messages-list">
              {receivedMessages.map((msg, index) => (
                <div key={index} className={`message-item ${msg.type === 'sign_detection' ? 'sign-detection' : ''}`}>
                  <div className="message-content">
                    <strong>{msg.sender}:</strong> {msg.message}
                    {msg.type === 'sign_detection' && (
                      <span className="sign-detection-badge"> 🤟 Detected Sign</span>
                    )}
                    {msg.confidence && msg.type === 'sign_detection' && (
                      <span className="confidence-badge"> ({(msg.confidence * 100).toFixed(1)}% confidence)</span>
                    )}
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
                      src={`${FLASK_URL}/serve_gif?path=${encodeURIComponent(gifPath)}`}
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

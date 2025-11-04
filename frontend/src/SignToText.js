import React, { useEffect, useRef, useState } from "react";
import "./SignToText.css";
import { FLASK_URL } from "./config";

const SignToText = () => {
  const videoRef = useRef();
  const canvasRef = useRef();
  const [isDetecting, setIsDetecting] = useState(false);
  const [currentText, setCurrentText] = useState("");
  const [confidence, setConfidence] = useState(0);
  const [detectionHistory, setDetectionHistory] = useState([]);
  const [error, setError] = useState("");
  const [isConnected, setIsConnected] = useState(false);

  useEffect(() => {
    startCamera();
  }, []);

  const startCamera = async () => {
    try {
      // Check if getUserMedia is available
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        throw new Error("Camera access requires HTTPS or localhost. Please use HTTPS or access from the same computer.");
      }
      
      const stream = await navigator.mediaDevices.getUserMedia({ 
        video: { 
          width: 640, 
          height: 480,
          facingMode: "user"
        } 
      });
      videoRef.current.srcObject = stream;
      setIsConnected(true);
    } catch (err) {
      setError("Could not access camera: " + err.message);
    }
  };

  const startSignDetection = () => {
    console.log('Start Sign Detection button clicked');
    setIsDetecting(true);
    setError("");
    detectSigns();
  };

  const stopSignDetection = () => {
    setIsDetecting(false);
  };

  const detectSigns = async () => {
    if (!isDetecting) return;

    try {
      // Capture frame from video
      const canvas = canvasRef.current;
      const ctx = canvas.getContext('2d');
      canvas.width = 640;
      canvas.height = 480;
      ctx.drawImage(videoRef.current, 0, 0, 640, 480);

      // Convert canvas to blob
      canvas.toBlob(async (blob) => {
        const formData = new FormData();
        formData.append('image', blob, 'sign.jpg');

        console.log('Sending request to /detect_sign');
        const response = await fetch(`${FLASK_URL}/detect_sign`, {
          method: 'POST',
          body: formData
        });

        if (!response.ok) {
          console.error('HTTP error! status:', response.status);
          throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        console.log('Response from /detect_sign:', data);
        
        if (data.error) {
          setError(data.error);
          return;
        }

        if (data.text && data.text !== "NO_HANDS_DETECTED" && data.text !== "UNCERTAIN") {
          setCurrentText(data.text);
          setConfidence(data.confidence);

          // Add to history if it's a meaningful detection
          setDetectionHistory(prev => [...prev, {
            text: data.text,
            confidence: data.confidence,
            timestamp: new Date().toLocaleTimeString()
          }]);
        }
      }, 'image/jpeg');

    } catch (error) {
      console.error('Detection error:', error);
      setError("Detection error: " + error.message);
    }

    // Continue detection if still active
    if (isDetecting) {
      setTimeout(detectSigns, 1000); // Detect every second
    }
  };

  const clearHistory = () => {
    setDetectionHistory([]);
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
  };

  return (
    <div className="sign-to-text-container">
      <div className="header">
        <h1>🤟 Sign to Text Recognition</h1>
        <div className="status">
          <span className={`status-indicator ${isConnected ? 'connected' : 'disconnected'}`}>
            {isConnected ? '🟢 Camera Connected' : '🔴 Camera Disconnected'}
          </span>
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
            <h3>📹 Camera Feed</h3>
            <video 
              ref={videoRef} 
              autoPlay 
              muted 
              className="video-stream"
            />
            <canvas 
              ref={canvasRef} 
              style={{ display: 'none' }}
            />
          </div>
        </div>

        <div className="controls-section">
          <div className="detection-controls">
            <h3>🎯 Sign Detection</h3>
            <div className="detection-buttons">
              {!isDetecting ? (
                <button 
                  onClick={startSignDetection} 
                  className="start-detection-button"
                >
                  ▶️ Start Sign Detection
                </button>
              ) : (
                <button 
                  onClick={stopSignDetection} 
                  className="stop-detection-button"
                >
                  ⏹️ Stop Detection
                </button>
              )}
            </div>
            
            <div className="current-detection">
              <h4>Current Detection:</h4>
              <div className="detection-display">
                <span className="detection-text">
                  {currentText || "No sign detected yet"}
                </span>
                {confidence > 0 && (
                  <span className="confidence">
                    Confidence: {(confidence * 100).toFixed(1)}%
                  </span>
                )}
              </div>
            </div>

            <div className="detection-info">
              <p>💡 <strong>How to use:</strong></p>
              <ul>
                <li>Position your hands clearly in front of the camera</li>
                <li>Perform ISL (Indian Sign Language) gestures</li>
                <li>Click "Start Sign Detection" to begin</li>
                <li>The system will convert your signs to text</li>
                <li>Perfect for sign language communication!</li>
              </ul>
            </div>
          </div>
        </div>

        <div className="history-section">
          <div className="history-header">
            <h3>📝 Detection History</h3>
            <button onClick={clearHistory} className="clear-button">
              🗑️ Clear
            </button>
          </div>
          <div className="detection-history">
            {detectionHistory.length === 0 ? (
              <p className="no-history">No detections yet. Start sign detection to see results.</p>
            ) : (
              detectionHistory.map((item, index) => (
                <div key={index} className="history-item">
                  <span className="history-text">{item.text}</span>
                  <span className="history-time">{item.timestamp}</span>
                  <span className="history-confidence">
                    {(item.confidence * 100).toFixed(1)}%
                  </span>
                  <button 
                    onClick={() => copyToClipboard(item.text)}
                    className="copy-button"
                    title="Copy to clipboard"
                  >
                    📋
                  </button>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default SignToText; 
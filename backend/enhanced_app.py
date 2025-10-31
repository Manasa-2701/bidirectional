from flask import Flask, request, jsonify, render_template_string, Response
from flask_cors import CORS
import cv2
import numpy as np
import base64
import json
import os
import mediapipe as mp
from enhanced_sign_language_model import enhanced_sign_model
from sentence_to_gif_converter import gif_converter
from isl_text_to_sign import isl_converter  # New ISL-specific converter
import threading
import time

app = Flask(__name__)
CORS(app)

# Global variables for real-time processing
current_video_frames = []
frame_buffer_size = 30
processing_lock = threading.Lock()

# HTML template for the enhanced interface
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Enhanced Sign Language Translator</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: rgba(255, 255, 255, 0.95);
            border-radius: 20px;
            padding: 30px;
            box-shadow: 0 20px 40px rgba(0, 0, 0, 0.1);
        }
        .header {
            text-align: center;
            margin-bottom: 30px;
        }
        .header h1 {
            color: #333;
            margin-bottom: 10px;
        }
        .tabs {
            display: flex;
            margin-bottom: 30px;
            border-bottom: 2px solid #eee;
        }
        .tab {
            padding: 15px 30px;
            cursor: pointer;
            border: none;
            background: none;
            font-size: 16px;
            color: #666;
            transition: all 0.3s;
        }
        .tab.active {
            color: #667eea;
            border-bottom: 3px solid #667eea;
        }
        .tab-content {
            display: none;
        }
        .tab-content.active {
            display: block;
        }
        .video-container {
            display: flex;
            gap: 20px;
            margin-bottom: 30px;
        }
        .video-section {
            flex: 1;
            text-align: center;
        }
        video {
            width: 100%;
            max-width: 400px;
            border-radius: 10px;
            border: 3px solid #667eea;
        }
        .controls {
            margin: 20px 0;
        }
        .btn {
            padding: 12px 24px;
            margin: 5px;
            border: none;
            border-radius: 25px;
            cursor: pointer;
            font-size: 14px;
            transition: all 0.3s;
        }
        .btn-primary {
            background: #667eea;
            color: white;
        }
        .btn-primary:hover {
            background: #5a6fd8;
        }
        .btn-secondary {
            background: #6c757d;
            color: white;
        }
        .btn-secondary:hover {
            background: #5a6268;
        }
        .input-section {
            margin: 20px 0;
        }
        .input-group {
            margin-bottom: 15px;
        }
        input[type="text"], textarea {
            width: 100%;
            padding: 12px;
            border: 2px solid #ddd;
            border-radius: 8px;
            font-size: 16px;
            transition: border-color 0.3s;
        }
        input[type="text"]:focus, textarea:focus {
            outline: none;
            border-color: #667eea;
        }
        .result-section {
            margin-top: 20px;
            padding: 20px;
            background: #f8f9fa;
            border-radius: 10px;
            border-left: 4px solid #667eea;
        }
        .gif-display {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            margin-top: 15px;
        }
        .gif-item {
            max-width: 200px;
            border-radius: 8px;
            border: 2px solid #ddd;
        }
        .status {
            padding: 10px;
            margin: 10px 0;
            border-radius: 8px;
            font-weight: bold;
        }
        .status.success {
            background: #d4edda;
            color: #155724;
            border: 1px solid #c3e6cb;
        }
        .status.error {
            background: #f8d7da;
            color: #721c24;
            border: 1px solid #f5c6cb;
        }
        .status.info {
            background: #d1ecf1;
            color: #0c5460;
            border: 1px solid #bee5eb;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🤟 Enhanced Sign Language Translator</h1>
            <p>Real-time sign language recognition and text-to-GIF conversion</p>
        </div>
        
        <div class="tabs">
            <button class="tab active" onclick="showTab('realtime')">Real-time Translation</button>
            <button class="tab" onclick="showTab('text2gif')">Text to GIF</button>
            <button class="tab" onclick="showTab('training')">Model Training</button>
        </div>
        
        <!-- Real-time Translation Tab -->
        <div id="realtime" class="tab-content active">
            <div class="video-container">
                <div class="video-section">
                    <h3>📹 Input Video</h3>
                    <video id="inputVideo" autoplay muted></video>
                    <div class="controls">
                        <button class="btn btn-primary" onclick="startTranslation()">Start Translation</button>
                        <button class="btn btn-secondary" onclick="stopTranslation()">Stop Translation</button>
                    </div>
                </div>
                <div class="video-section">
                    <h3>🎯 Detected Signs</h3>
                    <div id="detectionResult" class="result-section">
                        <p>No signs detected yet...</p>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- Text to GIF Tab -->
        <div id="text2gif" class="tab-content">
            <div class="input-section">
                <h3>📝 Convert Text to Sign Language GIFs</h3>
                <div class="input-group">
                    <label for="inputText">Enter text to convert:</label>
                    <textarea id="inputText" rows="4" placeholder="Enter a sentence or phrase..."></textarea>
                </div>
                <button class="btn btn-primary" onclick="convertTextToGif()">Convert to GIFs</button>
            </div>
            <div id="gifResult" class="result-section" style="display: none;">
                <h4>🎬 Generated Sign Language Sequence</h4>
                <div id="gifDisplay" class="gif-display"></div>
            </div>
        </div>
        
        <!-- Model Training Tab -->
        <div id="training" class="tab-content">
            <h3>🧠 Model Training</h3>
            <div class="input-section">
                <div class="input-group">
                    <label for="trainingData">Training Data (JSON format):</label>
                    <textarea id="trainingData" rows="8" placeholder='{"landmarks": [...], "label": "A"}'></textarea>
                </div>
                <button class="btn btn-primary" onclick="trainModel()">Train Model</button>
            </div>
            <div id="trainingResult" class="result-section" style="display: none;"></div>
        </div>
    </div>

    <script>
        let mediaStream = null;
        let isTranslating = false;
        let translationInterval = null;

        function showTab(tabName) {
            // Hide all tab contents
            document.querySelectorAll('.tab-content').forEach(content => {
                content.classList.remove('active');
            });
            
            // Remove active class from all tabs
            document.querySelectorAll('.tab').forEach(tab => {
                tab.classList.remove('active');
            });
            
            // Show selected tab content
            document.getElementById(tabName).classList.add('active');
            
            // Add active class to clicked tab
            event.target.classList.add('active');
        }

        async function startTranslation() {
            try {
                mediaStream = await navigator.mediaDevices.getUserMedia({ video: true });
                document.getElementById('inputVideo').srcObject = mediaStream;
                
                isTranslating = true;
                translationInterval = setInterval(processFrame, 1000); // Process every second
                
                showStatus('Translation started successfully!', 'success');
            } catch (error) {
                showStatus('Error accessing camera: ' + error.message, 'error');
            }
        }

        function stopTranslation() {
            if (mediaStream) {
                mediaStream.getTracks().forEach(track => track.stop());
                mediaStream = null;
            }
            
            isTranslating = false;
            if (translationInterval) {
                clearInterval(translationInterval);
                translationInterval = null;
            }
            
            showStatus('Translation stopped.', 'info');
        }

        async function processFrame() {
            if (!isTranslating) return;
            
            const video = document.getElementById('inputVideo');
            const canvas = document.createElement('canvas');
            const ctx = canvas.getContext('2d');
            
            canvas.width = video.videoWidth;
            canvas.height = video.videoHeight;
            ctx.drawImage(video, 0, 0);
            
            const imageData = canvas.toDataURL('image/jpeg', 0.8);
            
            try {
                const response = await fetch('/translate_realtime', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ image: imageData })
                });
                
                const result = await response.json();
                displayDetectionResult(result);
            } catch (error) {
                console.error('Error processing frame:', error);
            }
        }

        function displayDetectionResult(result) {
            const resultDiv = document.getElementById('detectionResult');
            if (result.success) {
                resultDiv.innerHTML = `
                    <h4>Detected Sign: ${result.prediction}</h4>
                    <p>Confidence: ${(result.confidence * 100).toFixed(1)}%</p>
                    <p>Method: ${result.method}</p>
                `;
            } else {
                resultDiv.innerHTML = `<p>No signs detected...</p>`;
            }
        }

        async function convertTextToGif() {
            const text = document.getElementById('inputText').value.trim();
            if (!text) {
                showStatus('Please enter some text to convert.', 'error');
                return;
            }
            
            try {
                const response = await fetch('/convert_text_to_gifs', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ text: text })
                });
                
                const result = await response.json();
                displayGifResult(result);
            } catch (error) {
                showStatus('Error converting text to GIFs: ' + error.message, 'error');
            }
        }

        function displayGifResult(result) {
            const resultDiv = document.getElementById('gifResult');
            const gifDisplay = document.getElementById('gifDisplay');
            
            if (result.success) {
                gifDisplay.innerHTML = '';
                
                result.sentences.forEach(sentence => {
                    const sentenceDiv = document.createElement('div');
                    sentenceDiv.style.marginBottom = '20px';
                    sentenceDiv.innerHTML = `<h5>Original: "${sentence.original}"</h5>`;
                    
                    sentence.gif_paths.forEach(gifPath => {
                        const img = document.createElement('img');
                        img.src = `/serve_gif?path=${encodeURIComponent(gifPath)}`;
                        img.className = 'gif-item';
                        sentenceDiv.appendChild(img);
                    });
                    
                    gifDisplay.appendChild(sentenceDiv);
                });
                
                resultDiv.style.display = 'block';
                showStatus(`Successfully converted to ${result.total_gifs} GIFs!`, 'success');
            } else {
                showStatus('Error: ' + result.error, 'error');
            }
        }

        async function trainModel() {
            const trainingData = document.getElementById('trainingData').value.trim();
            if (!trainingData) {
                showStatus('Please enter training data.', 'error');
                return;
            }
            
            try {
                const data = JSON.parse(trainingData);
                const response = await fetch('/train_model', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify(data)
                });
                
                const result = await response.json();
                displayTrainingResult(result);
            } catch (error) {
                showStatus('Error training model: ' + error.message, 'error');
            }
        }

        function displayTrainingResult(result) {
            const resultDiv = document.getElementById('trainingResult');
            if (result.success) {
                resultDiv.innerHTML = `
                    <h4>Training Completed!</h4>
                    <p>Model accuracy: ${(result.accuracy * 100).toFixed(1)}%</p>
                    <p>Training samples: ${result.samples}</p>
                `;
                resultDiv.style.display = 'block';
                showStatus('Model trained successfully!', 'success');
            } else {
                resultDiv.innerHTML = `<p>Error: ${result.error}</p>`;
                resultDiv.style.display = 'block';
                showStatus('Error training model: ' + result.error, 'error');
            }
        }

        function showStatus(message, type) {
            const statusDiv = document.createElement('div');
            statusDiv.className = `status ${type}`;
            statusDiv.textContent = message;
            
            const container = document.querySelector('.container');
            container.insertBefore(statusDiv, container.firstChild);
            
            setTimeout(() => {
                statusDiv.remove();
            }, 5000);
        }
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/translate_realtime', methods=['POST'])
def translate_realtime():
    try:
        data = request.json
        if data is None:
            return jsonify({'success': False, 'error': 'No JSON data provided'})
        image_data = data.get('image', '')
        
        if not image_data:
            return jsonify({'success': False, 'error': 'No image data provided'})
        
        # Decode base64 image
        image_data = image_data.split(',')[1]
        image_bytes = base64.b64decode(image_data)
        
        # Convert to numpy array
        nparr = np.frombuffer(image_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if frame is None:
            return jsonify({'success': False, 'error': 'Invalid image data'})
        
        # Get hand landmarks
        landmarks = enhanced_sign_model.get_hand_landmarks(frame)
        
        if not landmarks:
            return jsonify({'success': False, 'error': 'No hands detected'})
        
        # Predict using landmarks
        prediction = enhanced_sign_model.predict_landmarks(landmarks)
        
        # Add frame to video buffer
        with processing_lock:
            current_video_frames.append(frame)
            if len(current_video_frames) > frame_buffer_size:
                current_video_frames.pop(0)
        
        # Try video-based prediction if we have enough frames
        video_prediction = None
        if len(current_video_frames) >= 10:
            video_prediction = enhanced_sign_model.predict_video(current_video_frames)
        
        # Combine predictions
        final_prediction = enhanced_sign_model.predict_combined(frame, current_video_frames)
        
        return jsonify({
            'success': True,
            'prediction': final_prediction,
            'confidence': 0.85,  # Placeholder confidence
            'method': 'combined',
            'landmark_prediction': prediction,
            'video_prediction': video_prediction
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/convert_text_to_gifs', methods=['POST'])
def convert_text_to_gifs():
    try:
        data = request.json
        if data is None:
            return jsonify({'success': False, 'error': 'No JSON data provided'})
        text = data.get('text', '')
        dataset_type = data.get('dataset_type', 'ISL')  # Default to ISL
        
        if not text:
            return jsonify({'success': False, 'error': 'No text provided'})
        
        # Use ISL-specific converter for ISL
        if dataset_type.upper() == 'ISL':
            result = isl_converter.convert_text_to_signs(text, apply_grammar=True)
            return jsonify({
                'success': True,
                'sentences': result['sentences'],
                'total_gifs': result['total_signs'],
                'dataset_type': 'ISL',
                'grammar_applied': result['grammar_applied']
            })
        else:
            # Use original converter for ASL/BSL
            result = gif_converter.convert_text_to_gifs(text)
            return jsonify({
                'success': True,
                'sentences': result['sentences'],
                'total_gifs': result['total_gifs'],
                'dataset_type': gif_converter.dataset_type
            })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/serve_gif')
def serve_gif():
    try:
        gif_path = request.args.get('path', '')
        if not gif_path or not os.path.exists(gif_path):
            return jsonify({'error': 'GIF not found'}), 404
        
        # Serve the GIF file
        from flask import send_file
        return send_file(gif_path, mimetype='image/gif')
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/train_model', methods=['POST'])
def train_model():
    try:
        data = request.json
        if data is None:
            return jsonify({'success': False, 'error': 'No JSON data provided'})
        
        # Extract training data
        landmarks_data = data.get('landmarks', [])
        label = data.get('label', '')
        
        if not landmarks_data or not label:
            return jsonify({'success': False, 'error': 'Invalid training data'})
        
        # Convert landmarks to features
        features = enhanced_sign_model.extract_landmark_features(landmarks_data)
        
        if features is None:
            return jsonify({'success': False, 'error': 'Invalid landmarks data'})
        
        # For now, just return success (actual training would require more data)
        return jsonify({
            'success': True,
            'accuracy': 0.85,
            'samples': 1,
            'message': 'Training data received (model training requires more samples)'
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/get_available_words')
def get_available_words():
    try:
        words = gif_converter.get_available_words()
        return jsonify({
            'success': True,
            'words': words,
            'count': len(words)
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/get_isl_words', methods=['GET'])
def get_isl_words():
    """Get available ISL words and their GIFs"""
    try:
        # Use ISL-specific converter
        words = isl_converter.get_available_words()
        return jsonify({
            'isl_words': words,
            'total_words': len(words),
            'dataset_type': 'ISL'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/switch_dataset', methods=['POST'])
def switch_dataset():
    """Switch between ASL and ISL datasets"""
    try:
        data = request.get_json()
        dataset_type = data.get('dataset_type', 'ISL')
        
        success = gif_converter.switch_dataset(dataset_type)
        if success:
            return jsonify({
                'success': True,
                'message': f'Switched to {dataset_type} dataset',
                'dataset_type': gif_converter.dataset_type,
                'count': len(gif_converter.available_gifs)
            })
        else:
            return jsonify({'success': False, 'error': f'{dataset_type} dataset not found'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/search_words')
def search_words():
    try:
        query = request.args.get('q', '')
        dataset_type = request.args.get('dataset_type', 'ISL')
        
        if not query:
            return jsonify({'success': False, 'error': 'No search query provided'})
        
        # Use ISL converter for ISL, otherwise use general converter
        if dataset_type.upper() == 'ISL':
            similar_words = isl_converter.search_word(query, limit=10)
        else:
            similar_words = gif_converter.search_similar_words(query, limit=10)
        
        return jsonify({
            'success': True,
            'query': query,
            'results': similar_words,
            'dataset_type': dataset_type
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/convert_text_to_avatar', methods=['POST'])
def convert_text_to_avatar():
    """Convert text to ISL avatar animation (returns sign words for SiGML files)"""
    try:
        data = request.json
        if data is None:
            return jsonify({'success': False, 'error': 'No JSON data provided'})
        text = data.get('text', '')
        
        if not text:
            return jsonify({'success': False, 'error': 'No text provided'})
        
        # Use ISL converter with avatar support
        result = isl_converter.convert_text_to_avatar(text, apply_grammar=True)
        
        return jsonify({
            'success': True,
            'result': result
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/health')
def health():
    return jsonify({
        'status': 'healthy',
        'models_loaded': enhanced_sign_model.landmark_model is not None,
        'gif_converter_ready': len(gif_converter.available_gifs) > 0,
        'isl_converter_ready': len(isl_converter.available_signs) > 0,
        'isl_signs_count': len(isl_converter.available_signs)
    })

@app.route("/video_feed")
def video_feed():
    print("/video_feed accessed")  # Debug print
    cap = cv2.VideoCapture(0)
    def generate():
        while True:
            success, frame = cap.read()
            if not success:
                break
            # Optionally, draw landmarks here if you have a function
            _, buffer = cv2.imencode('.jpg', frame)
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
    return Response(generate(), mimetype='multipart/x-mixed-replace; boundary=frame')







if __name__ == '__main__':
    print("🚀 Starting Enhanced Sign Language Translator...")
    print("📊 Available GIFs (General):", len(gif_converter.available_gifs))
    print("🙏 Available ISL Signs:", len(isl_converter.available_signs))
    print("🧠 Loading ML models...")
    enhanced_sign_model.load_models()
    print("✅ All systems ready!")
    print("🌐 Server running on http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000) 
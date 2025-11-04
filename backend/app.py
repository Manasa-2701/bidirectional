from flask import Flask, Response, request, jsonify, send_from_directory, send_file
from flask_cors import CORS
import cv2
import mediapipe as mp
import numpy as np
import json
import os
from sign_language_model import sign_model
from werkzeug.utils import secure_filename
from isl_text_to_sign import ISLTextToSign
from tensorflow.keras.models import load_model

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Load MediaPipe Hand Detection
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=2,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.5
)
mp_drawing = mp.solutions.drawing_utils
mp_holistic = mp.solutions.holistic

# ===== Sign-to-Text (sequence model) support =====
stt_model = None
stt_labels = None
stt_scaler = None
stt_seq_len = 30
stt_session_buffers = {}
stt_loaded_info = { 'loaded': False, 'model_path': None, 'labels_count': 0, 'scaler': False }

# ===== GIF dataset configuration =====
# Default to ISL-like built-in map; allow switching to external ASL GIF folder
GIF_DATASET_BASES = {
    'ASL': r'C:\Users\LENOVO\Desktop\Dataset\gifs asl'
}
CURRENT_GIF_BASE = GIF_DATASET_BASES.get('ASL', None)

def _try_load_stt_model():
    global stt_model, stt_labels, stt_scaler
    if stt_model is not None and stt_labels is not None:
        return True
    # Search common locations for trained artifacts
    candidate_dirs = []
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    
    # Check tcn_models directory first (where we'll save the new TCN model)
    tcn_models_dir = os.path.join(os.path.dirname(__file__), 'tcn_models')
    if os.path.exists(tcn_models_dir):
        candidate_dirs.insert(0, tcn_models_dir)  # Check this first
    
    for root, dirs, files in os.walk(base_dir):
        if any(f.endswith('.h5') for f in files) and ('labels.npy' in files or any(f == 'labels.npy' for f in files)):
            if root not in candidate_dirs:
                candidate_dirs.append(root)
    
    # Prefer best TCN (especially from tcn_models directory)
    model_path = None
    labels_path = None
    scaler_path = None
    
    for d in candidate_dirs:
        tcn_best = os.path.join(d, 'best_tcn_model.h5')
        tcn_default = os.path.join(d, 'tcn_sign_model.h5')
        lstm_best = os.path.join(d, 'best_sign_to_text_model.h5')
        default_lstm = os.path.join(d, 'sign_to_text_model.h5')
        
        if os.path.exists(tcn_best):
            model_path = tcn_best
        elif os.path.exists(tcn_default):
            model_path = tcn_default
        elif os.path.exists(lstm_best):
            model_path = lstm_best
        elif os.path.exists(default_lstm):
            model_path = default_lstm
        
        if model_path:
            labels_path = os.path.join(d, 'labels.npy') if os.path.exists(os.path.join(d, 'labels.npy')) else None
            scaler_path = os.path.join(d, 'scaler.npz') if os.path.exists(os.path.join(d, 'scaler.npz')) else None
            break
    if not model_path or not labels_path:
        return False
    try:
        stt_model = load_model(model_path)
        stt_labels = list(np.load(labels_path))
        if scaler_path and os.path.exists(scaler_path):
            z = np.load(scaler_path)
            stt_scaler = {'mean': z['mean'], 'std': z['std'], 'T': int(z['T']), 'D': int(z['D'])}
        else:
            stt_scaler = None
        stt_loaded_info['loaded'] = True
        stt_loaded_info['model_path'] = model_path
        stt_loaded_info['labels_count'] = len(stt_labels) if stt_labels is not None else 0
        stt_loaded_info['scaler'] = bool(stt_scaler)
        print('[STT] Loaded model:', model_path, 'labels:', stt_loaded_info['labels_count'], 'scaler:', stt_loaded_info['scaler'])
        return True
    except Exception as e:
        print('Failed to load STT model:', e)
        stt_model = None
        stt_labels = None
        stt_scaler = None
        stt_loaded_info['loaded'] = False
        stt_loaded_info['model_path'] = None
        stt_loaded_info['labels_count'] = 0
        stt_loaded_info['scaler'] = False
        return False

def _extract_holistic_keypoints(results, hands_only=True):
    lh = np.zeros(21 * 3, dtype=np.float32)
    rh = np.zeros(21 * 3, dtype=np.float32)
    if results.left_hand_landmarks:
        lh = np.array([[l.x, l.y, l.z] for l in results.left_hand_landmarks.landmark], dtype=np.float32).flatten()
    if results.right_hand_landmarks:
        rh = np.array([[l.x, l.y, l.z] for l in results.right_hand_landmarks.landmark], dtype=np.float32).flatten()
    if hands_only:
        return np.concatenate([lh, rh], axis=0)
    pose = np.zeros(33 * 3, dtype=np.float32)
    if results.pose_landmarks:
        pose = np.array([[l.x, l.y, l.z] for l in results.pose_landmarks.landmark], dtype=np.float32).flatten()
    return np.concatenate([pose, lh, rh], axis=0)

# Initialize ISL Text to Sign converter
isl_converter = ISLTextToSign()

# ISL GIF mapping - map words to GIF files (ALL AVAILABLE GIFS)
ISL_GIF_MAP = {
    # Animals
    'ANIMAL': 'animal.gif',
    'DOG': 'dog.gif',
    'CAT': 'cat.gif',
    'HORSE': 'horse.gif',
    'MOUSE': 'mouse.gif',
    'BIRD': 'bird.gif',
    'COW': 'cow.gif',
    'FISH': 'fish.gif',
    
    # Professions
    'SOLDIER': 'soldier.gif',
    'POLICE': 'police.gif',
    'ARTIST': 'artist.gif',
    'MANAGER': 'manager.gif',
    'AUTHOR': 'author.gif',
    'ACTOR': 'actor.gif',
    'REPORTER': 'reporter.gif',
    'JOB': 'job.gif',
    'STUDENT': 'student.gif',
    'PRIEST': 'priest.gif',
    'SECRETARY': 'secretary.gif',
    'WAITER': 'waiter.gif',
    'TEACHER': 'teacher.gif',
    'LAWYER': 'lawyer.gif',
    'DOCTOR': 'doctor.gif',
    'PATIENT': 'patient.gif',
    
    # Family
    'FATHER': 'father.gif',
    'MOTHER': 'mother.gif',
    'SON': 'son.gif',
    'DAUGHTER': 'daughter.gif',
    'BROTHER': 'brother.gif',
    'BABY': 'baby.gif',
    'PARENT': 'parent.gif',
    
    # Transportation
    'TRAIN': 'train.gif',
    'PLANE': 'plane.gif',
    'BOAT': 'boat.gif',
    'CAR': 'car.gif',
    'TRUCK': 'truck.gif',
    'BUS': 'bus.gif',
    'BICYCLE': 'bicycle.gif',
    'TRANSPORTATION': 'transportation.gif',
    'TRAIN_TICKET': 'train ticket.gif',
    
    # Seasons
    'SPRING': 'spring.gif',
    'SUMMER': 'summer.gif',
    'FALL': 'fall.gif',
    'WINTER': 'winter.gif',
    'MONSOON': 'monsoon.gif',
    'SEASON': 'season.gif',
    
    # Pronouns
    'I': 'I.gif',
    'YOU': 'you.gif',
    'HE': 'he.gif',
    'SHE': 'she.gif',
    'IT': 'it.gif',
    'WE': 'we.gif',
    'THEY': 'they.gif',
    'YOU_PLURAL': 'you (plural).gif',
    
    # Places
    'HOUSE': 'house.gif',
    'SCHOOL': 'school.gif',
    'OFFICE': 'office.gif',
    'CITY': 'city.gif',
    'RESTAURANT': 'restaurant.gif',
    'LOCATION': 'location.gif',
    'STREET': 'street.gif',
    'TRAIN_STATION': 'train station.gif',
    'COURT': 'court.gif',
    
    # Objects
    'BALL': 'ball.gif',
    'SIGN': 'sign.gif',
    'KEY': 'key.gif',
    'LETTER': 'letter.gif',
    'BOX': 'box.gif',
    'BAG': 'bag.gif',
    'TOOL': 'tool.gif',
    'RING': 'ring.gif',
    'CARD': 'card.gif',
    'GIFT': 'gift.gif',
    'PAPER': 'paper.gif',
    'LOCK': 'lock.gif',
    'TELEPHONE': 'telephone.gif',
    'NEWSPAPER': 'newspaper.gif',
    'GUN': 'gun.gif',
    
    # Actions
    'PAINT': 'paint.gif',
    'EXERCISE': 'exercise.gif',
    'SPORT': 'sport.gif',
    'ATTACK': 'attack.gif',
    
    # Concepts
    'GOD': 'god.gif',
    'RELIGION': 'religion.gif',
    'MARRIAGE': 'marriage.gif',
    'DEATH': 'death.gif',
    'PEACE': 'peace.gif',
    'WAR': 'war.gif',
    'MONEY': 'money.gif',
    'BILL': 'bill.gif',
    'PRICE': 'price.gif',
    'ENERGY': 'energy.gif',
    'TECHNOLOGY': 'technology.gif',
    'MEDICINE': 'medicine.gif',
    'SCIENCE': 'science.gif',
    'TEAM': 'team.gif',
    'ELECTION': 'election.gif',
    'RACE': 'race.gif',
    
    # People
    'MAN': 'man.gif',
    'WOMAN': 'woman.gif',
    
    # Default for unknown words
    'UNKNOWN': 'sign.gif'
}

# Sign language alphabet mapping
SIGN_LANGUAGE_MAP = {
    'A': 'thumb up, other fingers closed',
    'B': 'all fingers extended, thumb tucked',
    'C': 'curved hand, like holding a cup',
    'D': 'index finger pointing up, other fingers closed',
    'E': 'all fingers closed, thumb across palm',
    'F': 'index and middle finger extended, others closed',
    'G': 'index finger pointing, thumb extended',
    'H': 'index and middle finger extended, others closed, thumb tucked',
    'I': 'pinky finger extended, others closed',
    'J': 'index finger pointing down, others closed',
    'K': 'index and middle finger extended, thumb between them',
    'L': 'thumb and index finger extended, others closed',
    'M': 'three fingers extended, thumb and pinky closed',
    'N': 'index and middle finger extended, others closed',
    'O': 'all fingers curved, touching thumb',
    'P': 'index finger pointing down, others closed',
    'Q': 'index finger pointing down, thumb extended',
    'R': 'index and middle finger crossed, others closed',
    'S': 'fist with thumb over fingers',
    'T': 'index finger pointing up, thumb extended',
    'U': 'index and middle finger extended, others closed',
    'V': 'index and middle finger extended, others closed',
    'W': 'three fingers extended, thumb and pinky closed',
    'X': 'index finger bent, others closed',
    'Y': 'thumb and pinky extended, others closed',
    'Z': 'index finger drawing Z shape',
    ' ': 'pause or space gesture',
    'SPACE': 'open palm, moving side to side',
    'DELETE': 'waving hand back and forth',
    'NOTHING': 'hands at sides, palms up'
}

def extract_landmarks(hand_landmarks):
    """Extract landmark coordinates from MediaPipe results"""
    landmarks = []
    if hand_landmarks:
        for landmark in hand_landmarks.landmark:
            landmarks.append({
                'x': landmark.x,
                'y': landmark.y,
                'z': landmark.z
            })
    return landmarks

def process_frame(frame):
    """Process frame and extract hand landmarks"""
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(frame_rgb)
    
    landmarks_data = []
    
    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            # Draw landmarks on frame
            mp_drawing.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            
            # Extract landmarks
            landmarks = extract_landmarks(hand_landmarks)
            landmarks_data.append(landmarks)
    
    return frame, landmarks_data

def text_to_sign_gestures(text):
    """Convert text to sign language gestures"""
    gestures = []
    text = text.upper()
    
    for char in text:
        if char in SIGN_LANGUAGE_MAP:
            gestures.append({
                'letter': char,
                'gesture': SIGN_LANGUAGE_MAP[char],
                'description': f"Show the sign for letter '{char}': {SIGN_LANGUAGE_MAP[char]}"
            })
        else:
            gestures.append({
                'letter': char,
                'gesture': 'unknown',
                'description': f"Character '{char}' not supported in sign language"
            })
    
    return gestures

def text_to_isl_gestures(text):
    """Convert text to ISL gestures using GIFs"""
    words = text.upper().split()
    gestures = []
    
    for word in words:
        # Clean the word (remove punctuation)
        clean_word = ''.join(c for c in word if c.isalnum())
        
        # Handle special cases
        if clean_word == 'UGLY':
            # Since we don't have UGLY, we'll spell it out
            for char in clean_word:
                if char in SIGN_LANGUAGE_MAP:
                    gestures.append({
                        'letter': char,
                        'gesture': SIGN_LANGUAGE_MAP[char],
                        'description': f"Spell letter '{char}': {SIGN_LANGUAGE_MAP[char]}",
                        'type': 'alphabet'
                    })
        elif clean_word in ISL_GIF_MAP:
            gestures.append({
                'word': clean_word,
                'gif': ISL_GIF_MAP[clean_word],
                'description': f"ISL sign for '{clean_word}'",
                'type': 'isl_gif'
            })
        else:
            # If word not found, spell it out letter by letter
            for char in clean_word:
                if char in SIGN_LANGUAGE_MAP:
                    gestures.append({
                        'letter': char,
                        'gesture': SIGN_LANGUAGE_MAP[char],
                        'description': f"Spell letter '{char}': {SIGN_LANGUAGE_MAP[char]}",
                        'type': 'alphabet'
                    })
                else:
                    gestures.append({
                        'letter': char,
                        'gesture': 'unknown',
                        'description': f"Character '{char}' not supported",
                        'type': 'unknown'
                    })
    
    return gestures

@app.route("/")
def home():
    return "Sign Language Translator Server is running!"

@app.route('/serve_gif')
def serve_gif():
    """Serve a GIF by absolute path, restricted to known base directories."""
    path_param = request.args.get('path', '')
    if not path_param:
        return jsonify({'error': 'path required'}), 400
    # Normalize paths for Windows/Unix consistency
    abs_path = os.path.normcase(os.path.normpath(os.path.abspath(path_param)))
    allowed_bases = [p for p in GIF_DATASET_BASES.values() if p]
    allowed_bases.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'gifs')))
    allowed_bases = [os.path.normcase(os.path.normpath(os.path.abspath(b))) for b in allowed_bases]
    if not any(abs_path == base or abs_path.startswith(base + os.sep) for base in allowed_bases):
        print(f"[serve_gif] Forbidden path: {abs_path}")
        return jsonify({'error': 'forbidden path'}), 403
    if not os.path.exists(abs_path):
        print(f"[serve_gif] File not found: {abs_path}")
        return jsonify({'error': 'file not found'}), 404
    if not abs_path.lower().endswith('.gif'):
        return jsonify({'error': 'only .gif allowed'}), 400
    print(f"[serve_gif] Serving: {abs_path}")
    return send_file(abs_path, mimetype='image/gif')

@app.route("/video_feed")
def video_feed():
    print("/video_feed accessed")  # Debug print
    cap = cv2.VideoCapture(0)

    def generate():
        while True:
            success, frame = cap.read()
            if not success:
                break
            frame, landmarks = process_frame(frame)
            _, buffer = cv2.imencode('.jpg', frame)
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')

    return Response(generate(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route("/get_landmarks", methods=["GET"])
def get_landmarks():
    """Get current hand landmarks from webcam"""
    cap = cv2.VideoCapture(0)
    success, frame = cap.read()
    cap.release()
    
    if not success:
        return jsonify({"error": "Could not capture frame"})
    
    frame, landmarks = process_frame(frame)
    
    return jsonify({
        "landmarks": landmarks,
        "num_hands": len(landmarks)
    })

@app.route("/translate", methods=["POST"])
def translate():
    """Translate hand landmarks to sign language"""
    try:
        data = request.get_json()
        landmarks = data.get("hand_landmarks", [])
        
        if not landmarks:
            return jsonify({"translation": "NO_HANDS_DETECTED", "confidence": 0.0})
        
        # Use the first hand's landmarks for prediction
        hand_landmarks = landmarks[0] if landmarks else []
        
        # Convert to MediaPipe landmark format for model
        mp_landmarks = []
        for landmark in hand_landmarks:
            # Create a simple landmark object
            class Landmark:
                def __init__(self, x, y, z):
                    self.x = x
                    self.y = y
                    self.z = z
            
            mp_landmarks.append(Landmark(landmark['x'], landmark['y'], landmark['z']))
        
        # Predict sign language
        prediction = sign_model.predict(mp_landmarks)
        
        return jsonify({
            "translation": prediction,
            "confidence": 0.8 if prediction != "UNCERTAIN" else 0.3,
            "num_hands": len(landmarks)
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/translate_realtime", methods=["POST"])
def translate_realtime():
    """Real-time translation from webcam"""
    try:
        cap = cv2.VideoCapture(0)
        success, frame = cap.read()
        cap.release()
        
        if not success:
            return jsonify({"error": "Could not capture frame"})
        
        frame, landmarks_data = process_frame(frame)
        print("Landmarks detected:", len(landmarks_data))  # Debug print
        
        if not landmarks_data:
            return jsonify({
                "translation": "NO_HANDS_DETECTED",
                "confidence": 0.0,
                "num_hands": 0
            })
        
        # Use the first hand's landmarks
        hand_landmarks = landmarks_data[0]
        
        # Convert to MediaPipe landmark format
        mp_landmarks = []
        for landmark in hand_landmarks:
            class Landmark:
                def __init__(self, x, y, z):
                    self.x = x
                    self.y = y
                    self.z = z
            
            mp_landmarks.append(Landmark(landmark['x'], landmark['y'], landmark['z']))
        
        # Predict sign language
        prediction = sign_model.predict(mp_landmarks)
        
        return jsonify({
            "translation": prediction,
            "confidence": 0.8 if prediction != "UNCERTAIN" else 0.3,
            "num_hands": len(landmarks_data)
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/text_to_sign", methods=["POST"])
def text_to_sign():
    """Convert text to sign language gestures"""
    try:
        data = request.get_json()
        text = data.get("text", "")
        
        if not text:
            return jsonify({"error": "No text provided"})
        
        gestures = text_to_sign_gestures(text)
        
        return jsonify({
            "text": text,
            "gestures": gestures,
            "total_gestures": len(gestures)
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/text_to_isl", methods=["POST"])
def text_to_isl():
    """Convert text to ISL gestures using GIFs"""
    try:
        data = request.get_json()
        text = data.get("text", "")
        
        if not text:
            return jsonify({"error": "No text provided"})
        
        gestures = text_to_isl_gestures(text)
        
        return jsonify({
            "text": text,
            "gestures": gestures,
            "total_gestures": len(gestures)
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/switch_dataset', methods=['POST'])
def switch_dataset():
    """Switch the active GIF dataset (e.g., ASL)."""
    global CURRENT_GIF_BASE
    try:
        data = request.get_json() or {}
        dataset_type = str(data.get('dataset_type', '')).upper()
        if dataset_type in GIF_DATASET_BASES and os.path.isdir(GIF_DATASET_BASES[dataset_type]):
            CURRENT_GIF_BASE = GIF_DATASET_BASES[dataset_type]
            return jsonify({ 'success': True, 'dataset_type': dataset_type, 'base': CURRENT_GIF_BASE })
        return jsonify({ 'success': False, 'error': 'Unknown or unavailable dataset', 'dataset_type': dataset_type }), 400
    except Exception as e:
        return jsonify({ 'success': False, 'error': str(e) }), 500

@app.route('/convert_text_to_gifs', methods=['POST'])
def convert_text_to_gifs():
    """Convert a text string into a list of GIF paths from CURRENT_GIF_BASE."""
    try:
        if not CURRENT_GIF_BASE or not os.path.isdir(CURRENT_GIF_BASE):
            return jsonify({ 'success': False, 'error': 'GIF dataset not configured' }), 400
        data = request.get_json() or {}
        text = str(data.get('text', '')).strip()
        if not text:
            return jsonify({ 'success': False, 'error': 'No text provided' }), 400
        tokens = [t.lower() for t in text.split() if t]
        gif_paths = []
        for tok in tokens:
            candidate = os.path.join(CURRENT_GIF_BASE, f'{tok}.gif')
            if os.path.exists(candidate):
                gif_paths.append(os.path.abspath(candidate))
        return jsonify({ 'success': True, 'sentences': [{ 'text': text, 'gif_paths': gif_paths }] })
    except Exception as e:
        return jsonify({ 'success': False, 'error': str(e) }), 500

@app.route("/get_sign_alphabet", methods=["GET"])
def get_sign_alphabet():
    """Get the complete sign language alphabet"""
    return jsonify({
        "alphabet": SIGN_LANGUAGE_MAP,
        "total_signs": len(SIGN_LANGUAGE_MAP)
    })

@app.route("/get_isl_words", methods=["GET"])
def get_isl_words():
    """Get available ISL/ASL words detected from the current GIF dataset."""
    # Prefer listing files from CURRENT_GIF_BASE if present
    if CURRENT_GIF_BASE and os.path.isdir(CURRENT_GIF_BASE):
        try:
            names = []
            for fn in os.listdir(CURRENT_GIF_BASE):
                if fn.lower().endswith('.gif'):
                    names.append(os.path.splitext(fn)[0].lower())
            names = sorted(list(set(names)))
            return jsonify({ 'isl_words': names, 'total_words': len(names) })
        except Exception as e:
            return jsonify({ 'isl_words': list(ISL_GIF_MAP.keys()), 'total_words': len(ISL_GIF_MAP), 'warning': str(e) })
    return jsonify({ 'isl_words': list(ISL_GIF_MAP.keys()), 'total_words': len(ISL_GIF_MAP) })

@app.route("/train", methods=["POST"])
def train_model():
    """Train the model with new data"""
    try:
        data = request.get_json()
        X = data.get("features", [])
        y = data.get("labels", [])
        
        if not X or not y:
            return jsonify({"error": "No training data provided"})
        
        # Train the model
        sign_model.train_model(np.array(X), np.array(y))
        
        return jsonify({"message": "Model trained successfully"})
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/detect_sign", methods=["POST"])
def detect_sign():
    """Detect sign from uploaded image"""
    try:
        print("/detect_sign endpoint called")
        if 'image' not in request.files:
            print("No image uploaded in request.files")
            return jsonify({"error": "No image uploaded"}), 400
        file = request.files['image']
        filename = secure_filename(file.filename)
        print(f"Received file: {filename}")
        # Read image as numpy array
        file_bytes = file.read()
        npimg = np.frombuffer(file_bytes, np.uint8)
        img = cv2.imdecode(npimg, cv2.IMREAD_COLOR)
        if img is None:
            print("Invalid image received (cv2.imdecode returned None)")
            return jsonify({"error": "Invalid image"}), 400
        # Run MediaPipe hand detection
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        results = hands.process(img_rgb)
        if not results.multi_hand_landmarks:
            print("No hands detected in image")
            return jsonify({"text": "NO_HANDS_DETECTED", "confidence": 0.0})
        # Use the first detected hand
        hand_landmarks = results.multi_hand_landmarks[0]
        landmarks = []
        for landmark in hand_landmarks.landmark:
            landmarks.append({
                'x': landmark.x,
                'y': landmark.y,
                'z': landmark.z
            })
        # Convert to model input format
        class Landmark:
            def __init__(self, x, y, z):
                self.x = x
                self.y = y
                self.z = z
        mp_landmarks = [Landmark(lm['x'], lm['y'], lm['z']) for lm in landmarks]
        # Predict sign
        prediction = sign_model.predict(mp_landmarks)
        confidence = 0.8 if prediction != "UNCERTAIN" else 0.3
        print(f"Prediction: {prediction}, Confidence: {confidence}")
        return jsonify({
            "text": prediction,
            "confidence": confidence
        })
    except Exception as e:
        print(f"Error in /detect_sign: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/stt_predict_image', methods=['POST'])
def stt_predict_image():
    """Sequence-based sign-to-text prediction from an uploaded image.
    Maintains a rolling buffer per session_id and predicts when enough frames are accumulated.
    """
    try:
        model_ok = _try_load_stt_model()

        if 'image' not in request.files:
            return jsonify({"error": "No image uploaded"}), 400
        session_id = request.form.get('session_id') or request.args.get('session_id') or 'default'

        file = request.files['image']
        file_bytes = file.read()
        npimg = np.frombuffer(file_bytes, np.uint8)
        img = cv2.imdecode(npimg, cv2.IMREAD_COLOR)
        if img is None:
            return jsonify({"error": "Invalid image"}), 400

        # Run MediaPipe Holistic to extract landmarks
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        with mp_holistic.Holistic(static_image_mode=True, min_detection_confidence=0.5, min_tracking_confidence=0.5) as holistic:
            results = holistic.process(img_rgb)

        # Count hands
        num_hands = 0
        if results.left_hand_landmarks is not None:
            num_hands += 1
        if results.right_hand_landmarks is not None:
            num_hands += 1

        kpts = _extract_holistic_keypoints(results, hands_only=True)

        # Collect normalized 2D hand landmark coordinates for UI overlay
        def _lm2d(lmklist):
            arr = []
            if lmklist:
                for l in lmklist.landmark:
                    arr.append({ 'x': float(l.x), 'y': float(l.y) })
            return arr
        hand_landmarks = {
            'left': _lm2d(results.left_hand_landmarks),
            'right': _lm2d(results.right_hand_landmarks)
        }

        # For word detection, use sequence model (words need multiple frames)
        # But also support single-frame detection for quick testing
        # Check if we have hands and try word detection first
        if num_hands > 0 and (results.left_hand_landmarks is not None or results.right_hand_landmarks is not None):
            # Use the sign_model for word detection (single frame)
            hand_landmarks_obj = results.left_hand_landmarks if results.left_hand_landmarks else results.right_hand_landmarks
            landmarks_list = []
            for landmark in hand_landmarks_obj.landmark:
                class Landmark:
                    def __init__(self, x, y, z):
                        self.x = x
                        self.y = y
                        self.z = z
                landmarks_list.append(Landmark(landmark.x, landmark.y, landmark.z))
            
            # Ensure model is loaded
            if sign_model.model is None:
                print("[DEBUG] Loading word detection model...")
                sign_model.load_model()
            
            # Predict using word detection model (single frame, but words may need sequences)
            # Bypass the confidence threshold in predict() by getting raw prediction
            try:
                # Use enhanced features if the trained model expects them (72 dims)
                expected = getattr(sign_model.model, 'n_features_in_', None)
                features = sign_model.extract_features(landmarks_list, use_enhanced=(expected == 72))
                if features is not None:
                    # Check if scaler is fitted and feature dimensions match
                    if sign_model.scaler is not None and hasattr(sign_model.scaler, 'n_features_in_'):
                        if features.shape[1] != sign_model.scaler.n_features_in_:
                            print(f"[ERROR] Feature dimension mismatch: got {features.shape[1]}, expected {sign_model.scaler.n_features_in_}")
                            # Try to use model without scaling as fallback
                            features_scaled = features
                        else:
                            features_scaled = sign_model.scaler.transform(features)
                    else:
                        # Scaler not fitted, use features as-is
                        print("[WARNING] Scaler not fitted, using raw features")
                        features_scaled = features
                    
                    if hasattr(sign_model.model, 'predict_proba'):
                        proba = sign_model.model.predict_proba(features_scaled)[0]
                        idx = int(np.argmax(proba))
                        conf = float(proba[idx])
                        # Get the actual prediction (bypass confidence check)
                        prediction = sign_model.model.predict(features_scaled)[0]
                        # Show top 5 predictions for debugging (to see HAT vs SHIRT confusion)
                        top_indices = np.argsort(proba)[-5:][::-1]
                        top_predictions = [(sign_model.labels[i], proba[i]) for i in top_indices]
                        print(f"[DEBUG] Top 5 predictions: {top_predictions}")
                        
                        # Special check: if HAT and SHIRT are both in top predictions, log the difference
                        hat_idx = None
                        shirt_idx = None
                        for i, label in enumerate(sign_model.labels):
                            if label == 'HAT':
                                hat_idx = i
                            elif label == 'SHIRT':
                                shirt_idx = i
                        
                        if hat_idx is not None and shirt_idx is not None:
                            hat_conf = proba[hat_idx]
                            shirt_conf = proba[shirt_idx]
                            print(f"[DEBUG] HAT confidence: {hat_conf:.4f}, SHIRT confidence: {shirt_conf:.4f}, Diff: {abs(hat_conf - shirt_conf):.4f}")
                        
                        # Always show the prediction, even with low confidence
                        # This helps when the model is not well-trained
                        if prediction in ["UNCERTAIN", "NO_HANDS_DETECTED"]:
                            # If prediction is uncertain, use the top prediction from labels
                            if top_predictions:
                                final_prediction = top_predictions[0][0]
                                conf = top_predictions[0][1]
                            else:
                                final_prediction = "UNCERTAIN"
                        else:
                            final_prediction = prediction
                        
                        print(f"[DEBUG] Word detection model: {final_prediction}, confidence: {conf:.3f}, raw: {prediction}")
                    else:
                        final_prediction = sign_model.predict(landmarks_list)
                        conf = 0.8 if final_prediction not in ["UNCERTAIN", "NO_HANDS_DETECTED"] else 0.3
                else:
                    final_prediction = "NO_HANDS_DETECTED"
                    conf = 0.0
            except Exception as e:
                print(f"[DEBUG] Error in alphabet prediction: {e}")
                final_prediction = sign_model.predict(landmarks_list)
                conf = 0.5 if final_prediction not in ["UNCERTAIN", "NO_HANDS_DETECTED"] else 0.3
            
            prediction = final_prediction
            
            # Also maintain buffer for sequence model if needed later
            kpts_valid = kpts is not None and len(kpts) > 0 and np.any(kpts != 0)
            buf = stt_session_buffers.get(session_id, [])
            
            if kpts_valid:
                if len(buf) == 0 or not np.array_equal(buf[-1], kpts):
                    buf.append(kpts)
                    if len(buf) > 2:  # Keep only last 2 frames for alphabet
                        buf = buf[-2:]
                    stt_session_buffers[session_id] = buf
            
            # Return word detection immediately (single frame for quick detection)
            # Note: For better accuracy, collect 2-5 frames of the same word
            return jsonify({
                'translation': prediction,
                'confidence': conf,
                'num_hands': num_hands,
                'frames_buffered': len(buf) if kpts_valid else 0,
                'frames_needed': 1,  # Single frame for quick detection, but more frames improve accuracy
                'hand_landmarks': hand_landmarks,
                'model_type': 'word'  # Indicate which model was used
            })

        # Check if keypoints are valid (not all zeros)
        kpts_valid = kpts is not None and len(kpts) > 0 and np.any(kpts != 0)
        
        # Append to buffer - only add if keypoints are valid and different from last frame
        buf = stt_session_buffers.get(session_id, [])
        
        # Only append if we have valid keypoints and they're different from the last frame
        if kpts_valid:
            # Check if this is different from the last frame (avoid duplicates)
            if len(buf) == 0 or not np.array_equal(buf[-1], kpts):
                buf.append(kpts)
                if len(buf) > stt_seq_len:
                    buf = buf[-stt_seq_len:]
                stt_session_buffers[session_id] = buf
                print(f"[DEBUG] Added frame {len(buf)}/{stt_seq_len} for session {session_id}")
            else:
                # Frame is same as last, but still update buffer to maintain size
                # Replace last frame to ensure we're working with latest data
                if len(buf) > 0:
                    buf[-1] = kpts  # Update last frame
                    stt_session_buffers[session_id] = buf
                print(f"[DEBUG] Frame same as previous, updating last frame for session {session_id}")
        else:
            # No hands detected - don't add to buffer to avoid filling with empty frames
            print(f"[DEBUG] No valid keypoints detected for session {session_id}, buffer size: {len(buf)}")

        # For TCN sequence model, we need the full sequence length for best accuracy
        # But we can also use shorter sequences with padding
        min_frames_needed = stt_seq_len  # TCN works best with full sequences
        if len(buf) < min_frames_needed:
            return jsonify({
                'translation': 'UNCERTAIN',
                'confidence': 0.0,
                'num_hands': num_hands,
                'frames_buffered': len(buf),
                'frames_needed': stt_seq_len,
                'hand_landmarks': hand_landmarks
            })

        # Prepare sequence for TCN model
        arr = np.array(buf, dtype=np.float32)
        
        # Pad or trim to sequence length
        if len(arr) < stt_seq_len:
            # Pad with zeros (last frame repeated)
            pad_len = stt_seq_len - len(arr)
            if len(arr) > 0:
                last_frame = arr[-1]
                padding = np.tile(last_frame, (pad_len, 1))
                arr = np.vstack([arr, padding])
            else:
                arr = np.zeros((stt_seq_len, arr.shape[1] if arr.shape[0] > 0 else 126), dtype=np.float32)
        elif len(arr) > stt_seq_len:
            # Take last stt_seq_len frames
            arr = arr[-stt_seq_len:]
        
        # Apply scaling if available
        if stt_scaler is not None and 'mean' in stt_scaler:
            N, T, D = 1, arr.shape[0], arr.shape[1]
            flat = arr.reshape(1, T * D)
            # Handle different scaler formats
            if isinstance(stt_scaler['mean'], np.ndarray):
                if len(stt_scaler['mean']) == len(flat[0]):
                    flat = (flat - stt_scaler['mean']) / (stt_scaler['std'] + 1e-6)
                else:
                    # Mismatch - don't scale
                    flat = flat
            else:
                flat = (flat - stt_scaler['mean']) / (stt_scaler['std'] + 1e-6)
            inp = flat.reshape(1, T, D)
        else:
            inp = np.expand_dims(arr, axis=0)

        if not model_ok or stt_model is None or not stt_labels:
            # Fallback to single-frame alphabet detection if sequence model not available
            if num_hands > 0 and (results.left_hand_landmarks is not None or results.right_hand_landmarks is not None):
                # Use the simpler sign_model for alphabet detection
                hand_landmarks_obj = results.left_hand_landmarks if results.left_hand_landmarks else results.right_hand_landmarks
                landmarks_list = []
                for landmark in hand_landmarks_obj.landmark:
                    class Landmark:
                        def __init__(self, x, y, z):
                            self.x = x
                            self.y = y
                            self.z = z
                    landmarks_list.append(Landmark(landmark.x, landmark.y, landmark.z))
                
                # Predict using alphabet model
                prediction = sign_model.predict(landmarks_list)
                conf = 0.8 if prediction not in ["UNCERTAIN", "NO_HANDS_DETECTED"] else 0.3
                
                return jsonify({
                    'translation': prediction,
                    'confidence': conf,
                    'num_hands': num_hands,
                    'frames_buffered': len(buf),
                    'frames_needed': stt_seq_len,
                    'hand_landmarks': hand_landmarks,
                    'model_type': 'alphabet'  # Indicate which model was used
                })
            else:
                return jsonify({
                    'translation': 'UNCERTAIN',
                    'confidence': 0.0,
                    'num_hands': num_hands,
                    'frames_buffered': len(buf),
                    'frames_needed': stt_seq_len,
                    'hand_landmarks': hand_landmarks
                })

        probs = stt_model.predict(inp, verbose=0)[0]
        idx = int(np.argmax(probs))
        conf = float(probs[idx])
        word = str(stt_labels[idx]) if stt_labels and idx < len(stt_labels) else 'UNKNOWN'
        
        print(f"[DEBUG] Sequence model prediction: {word}, confidence: {conf:.3f}, labels available: {len(stt_labels) if stt_labels else 0}")

        return jsonify({
            'translation': word,
            'confidence': conf,
            'num_hands': num_hands,
            'frames_buffered': len(buf),
            'frames_needed': stt_seq_len,
            'hand_landmarks': hand_landmarks,
            'model_type': 'sequence'  # Indicate which model was used
        })

    except Exception as e:
        import traceback
        error_msg = str(e)
        error_trace = traceback.format_exc()
        print('Error in /stt_predict_image:', error_msg)
        print('Traceback:', error_trace)
        return jsonify({
            "error": error_msg,
            "traceback": error_trace.split('\n')[-5:] if 'traceback' in locals() else []
        }), 500


@app.route('/alphabet_model_status', methods=['GET'])
def alphabet_model_status():
    """Check alphabet model status"""
    try:
        model_loaded = sign_model.model is not None
        model_path = sign_model.model_path
        model_exists = os.path.exists(model_path) if model_path else False
        scaler_exists = os.path.exists(sign_model.scaler_path) if sign_model.scaler_path else False
        labels_count = len(sign_model.labels) if sign_model.labels else 0
        
        return jsonify({
            'loaded': model_loaded,
            'model_path': model_path,
            'model_exists': model_exists,
            'scaler_exists': scaler_exists,
            'labels': sign_model.labels if sign_model.labels else [],
            'labels_count': labels_count,
            'is_dummy': not (model_exists and scaler_exists)  # Likely dummy if files don't exist
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/stt_debug_status', methods=['GET'])
def stt_debug_status():
    ok = _try_load_stt_model()
    try:
        buffers = { k: len(v) for k, v in stt_session_buffers.items() }
    except Exception:
        buffers = {}
    return jsonify({
        'loaded': ok and stt_loaded_info.get('loaded', False),
        'model_path': stt_loaded_info.get('model_path'),
        'labels_count': stt_loaded_info.get('labels_count', 0),
        'has_scaler': stt_loaded_info.get('scaler', False),
        'seq_len': stt_seq_len,
        'buffers': buffers
    })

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
        print(f"Error in /convert_text_to_avatar: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == "__main__":
    import os
    print("Starting Sign Language Translator Server...")
    print("Loading ML model...")
    sign_model.load_model()
    print("Server ready!")
    
    # Check for SSL certificates
    cert_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    cert_files = [f for f in os.listdir(cert_path) if f.endswith('.pem') and '-key' not in f] if os.path.exists(cert_path) else []
    
    # Prioritize localhost.pem if it exists
    if 'localhost.pem' in cert_files:
        cert_files.remove('localhost.pem')
        cert_files.insert(0, 'localhost.pem')
    
    if cert_files and os.getenv('USE_HTTPS', '').lower() != 'false':
        cert_file = cert_files[0]
        key_file = cert_file.replace('.pem', '-key.pem')
        cert_file_path = os.path.join(cert_path, cert_file)
        key_file_path = os.path.join(cert_path, key_file)
        
        if os.path.exists(cert_file_path) and os.path.exists(key_file_path):
            print(f"🔒 Using HTTPS with certificate: {cert_file}")
            context = (cert_file_path, key_file_path)
            app.run(debug=True, host="0.0.0.0", port=5000, ssl_context=context)
        else:
            print("⚠️  Certificate files not found, using HTTP")
            app.run(debug=True, host="0.0.0.0", port=5000)
    else:
        if os.getenv('USE_HTTPS', '').lower() == 'false':
            print("ℹ️  HTTPS disabled via environment variable, using HTTP")
        else:
            print("⚠️  No SSL certificates found, using HTTP")
            print("💡 To enable HTTPS, run: generate_certs.bat")
            print("💡 Or set USE_HTTPS=false to suppress this warning")
        app.run(debug=True, host="0.0.0.0", port=5000)

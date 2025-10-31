from flask import Flask, Response, request, jsonify, send_from_directory
from flask_cors import CORS
import cv2
import mediapipe as mp
import numpy as np
import json
import os
from sign_language_model import sign_model
from werkzeug.utils import secure_filename
from isl_text_to_sign import ISLTextToSign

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

@app.route("/gifs/<filename>")
def serve_gif(filename):
    """Serve ISL GIF files"""
    gifs_path = os.path.join(os.path.dirname(__file__), '..', 'gifs')
    return send_from_directory(gifs_path, filename)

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

@app.route("/get_sign_alphabet", methods=["GET"])
def get_sign_alphabet():
    """Get the complete sign language alphabet"""
    return jsonify({
        "alphabet": SIGN_LANGUAGE_MAP,
        "total_signs": len(SIGN_LANGUAGE_MAP)
    })

@app.route("/get_isl_words", methods=["GET"])
def get_isl_words():
    """Get available ISL words and their GIFs"""
    return jsonify({
        "isl_words": list(ISL_GIF_MAP.keys()),
        "total_words": len(ISL_GIF_MAP)
    })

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
    print("Starting Sign Language Translator Server...")
    print("Loading ML model...")
    sign_model.load_model()
    print("Server ready!")
    app.run(debug=True, host="0.0.0.0", port=5000)

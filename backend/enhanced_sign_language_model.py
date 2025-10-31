import numpy as np
import pickle
import os
import cv2
import mediapipe as mp
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
import joblib
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout, Flatten, TimeDistributed, Conv2D, MaxPooling2D
from tensorflow.keras.optimizers import Adam
import json

class EnhancedSignLanguageModel:
    def __init__(self):
        self.landmark_model = None
        self.video_model = None
        self.scaler = StandardScaler()
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        
        # Enhanced labels including common phrases
        self.labels = [
            'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M',
            'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z',
            'SPACE', 'DELETE', 'NOTHING', 'HELLO', 'THANK_YOU', 'GOOD_MORNING',
            'GOOD_NIGHT', 'HOW_ARE_YOU', 'YES', 'NO', 'PLEASE', 'SORRY'
        ]
        
        self.model_path = 'enhanced_sign_language_model.pkl'
        self.scaler_path = 'enhanced_sign_language_scaler.pkl'
        self.video_model_path = 'video_sign_language_model.h5'
        
    def extract_landmark_features(self, landmarks):
        """Extract features from hand landmarks"""
        if not landmarks:
            return None
            
        # Convert landmarks to feature vector
        features = []
        for landmark in landmarks:
            features.extend([landmark.x, landmark.y, landmark.z])
        
        # Add relative distances between key points
        if len(landmarks) >= 21:  # Full hand landmarks
            # Distance between thumb tip and index tip
            thumb_tip = landmarks[4]
            index_tip = landmarks[8]
            distance = np.sqrt((thumb_tip.x - index_tip.x)**2 + 
                             (thumb_tip.y - index_tip.y)**2 + 
                             (thumb_tip.z - index_tip.z)**2)
            features.append(distance)
            
            # Distance between wrist and middle finger tip
            wrist = landmarks[0]
            middle_tip = landmarks[12]
            distance = np.sqrt((wrist.x - middle_tip.x)**2 + 
                             (wrist.y - middle_tip.y)**2 + 
                             (wrist.z - middle_tip.z)**2)
            features.append(distance)
        
        features = np.array(features).reshape(1, -1)
        return features
    
    def extract_video_features(self, video_frames):
        """Extract features from video frames"""
        if not video_frames or len(video_frames) == 0:
            return None
            
        # Resize and normalize frames
        processed_frames = []
        for frame in video_frames:
            if frame is not None:
                frame = cv2.resize(frame, (64, 64))
                frame = frame / 255.0
                processed_frames.append(frame)
        
        if len(processed_frames) == 0:
            return None
            
        # Pad or truncate to fixed length
        max_frames = 30
        if len(processed_frames) < max_frames:
            # Pad with last frame
            last_frame = processed_frames[-1]
            while len(processed_frames) < max_frames:
                processed_frames.append(last_frame)
        else:
            # Truncate to max_frames
            processed_frames = processed_frames[:max_frames]
        
        return np.array(processed_frames)
    
    def predict_landmarks(self, landmarks):
        """Predict sign language from hand landmarks"""
        if self.landmark_model is None:
            self.load_models()
            
        features = self.extract_landmark_features(landmarks)
        if features is None:
            return "NO_HANDS_DETECTED"
            
        # Scale features
        features_scaled = self.scaler.transform(features)
        
        # Predict
        prediction = self.landmark_model.predict(features_scaled)[0]
        confidence = np.max(self.landmark_model.predict_proba(features_scaled))
        
        # Return prediction with confidence
        if confidence > 0.6:
            return prediction
        else:
            return "UNCERTAIN"
    
    def predict_video(self, video_frames):
        """Predict sign language from video frames"""
        if self.video_model is None:
            self.load_models()
            
        features = self.extract_video_features(video_frames)
        if features is None:
            return "NO_VIDEO_DETECTED"
            
        # Reshape for model input
        features = features.reshape(1, features.shape[0], features.shape[1], features.shape[2], features.shape[3])
        
        # Predict
        prediction_proba = self.video_model.predict(features)
        prediction_idx = np.argmax(prediction_proba)
        confidence = np.max(prediction_proba)
        
        if confidence > 0.6:
            return self.labels[prediction_idx]
        else:
            return "UNCERTAIN"
    
    def load_models(self):
        """Load pre-trained models"""
        try:
            # Load landmark model
            if os.path.exists(self.model_path) and os.path.exists(self.scaler_path):
                self.landmark_model = joblib.load(self.model_path)
                self.scaler = joblib.load(self.scaler_path)
                print("Landmark model loaded successfully")
            else:
                print("No pre-trained landmark model found. Creating new model.")
                self._create_landmark_model()
            
            # Load video model
            if os.path.exists(self.video_model_path):
                self.video_model = tf.keras.models.load_model(self.video_model_path)
                print("Video model loaded successfully")
            else:
                print("No pre-trained video model found. Creating new model.")
                self._create_video_model()
                
        except Exception as e:
            print(f"Error loading models: {e}")
            self._create_landmark_model()
            self._create_video_model()
    
    def _create_landmark_model(self):
        """Create a new landmark-based model"""
        # Create a gradient boosting classifier for better performance
        self.landmark_model = GradientBoostingClassifier(
            n_estimators=200, 
            learning_rate=0.1, 
            max_depth=6, 
            random_state=42
        )
        
        # Create dummy training data
        X_dummy = np.random.rand(2000, 65)  # 21 landmarks * 3 coordinates + 2 distances
        y_dummy = np.random.choice(self.labels, 2000)
        
        # Fit the model
        self.landmark_model.fit(X_dummy, y_dummy)
        
        # Fit scaler
        self.scaler.fit(X_dummy)
        
        # Save the model
        self.save_models()
    
    def _create_video_model(self):
        """Create a new video-based model"""
        self.video_model = Sequential([
            TimeDistributed(Conv2D(32, (3, 3), activation='relu', padding='same'), 
                          input_shape=(30, 64, 64, 3)),
            TimeDistributed(MaxPooling2D(pool_size=(2, 2))),
            TimeDistributed(Conv2D(64, (3, 3), activation='relu', padding='same')),
            TimeDistributed(MaxPooling2D(pool_size=(2, 2))),
            TimeDistributed(Flatten()),
            LSTM(128, return_sequences=False),
            Dropout(0.3),
            Dense(64, activation='relu'),
            Dropout(0.3),
            Dense(len(self.labels), activation='softmax')
        ])
        
        self.video_model.compile(
            optimizer=Adam(learning_rate=0.001), 
            loss='categorical_crossentropy', 
            metrics=['accuracy']
        )
        
        # Save the model
        self.save_models()
    
    def save_models(self):
        """Save the trained models"""
        try:
            joblib.dump(self.landmark_model, self.model_path)
            joblib.dump(self.scaler, self.scaler_path)
            if self.video_model:
                self.video_model.save(self.video_model_path)
            print("Models saved successfully")
        except Exception as e:
            print(f"Error saving models: {e}")
    
    def train_landmark_model(self, X, y):
        """Train the landmark model with new data"""
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Train model
        self.landmark_model = GradientBoostingClassifier(
            n_estimators=200, 
            learning_rate=0.1, 
            max_depth=6, 
            random_state=42
        )
        self.landmark_model.fit(X_scaled, y)
        
        # Save model
        self.save_models()
        
        print("Landmark model trained and saved successfully")
    
    def train_video_model(self, X, y):
        """Train the video model with new data"""
        # Convert labels to categorical
        y_categorical = tf.keras.utils.to_categorical(y, num_classes=len(self.labels))
        
        # Train model
        history = self.video_model.fit(
            X, y_categorical,
            batch_size=8,
            epochs=20,
            validation_split=0.2,
            verbose=1
        )
        
        # Save model
        self.save_models()
        
        print("Video model trained and saved successfully")
        return history
    
    def get_hand_landmarks(self, frame):
        """Extract hand landmarks from a frame"""
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb_frame)
        
        landmarks = []
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                landmarks.extend(hand_landmarks.landmark)
        
        return landmarks
    
    def predict_combined(self, frame, video_frames=None):
        """Combined prediction using both landmark and video models"""
        # Get landmarks from current frame
        landmarks = self.get_hand_landmarks(frame)
        
        # Predict using landmarks
        landmark_prediction = self.predict_landmarks(landmarks)
        
        # Predict using video if available
        video_prediction = None
        if video_frames is not None:
            video_prediction = self.predict_video(video_frames)
        
        # Combine predictions (simple voting for now)
        if video_prediction and video_prediction != "UNCERTAIN":
            if landmark_prediction == video_prediction:
                return landmark_prediction
            else:
                # Return the more confident prediction
                return landmark_prediction if landmark_prediction != "UNCERTAIN" else video_prediction
        
        return landmark_prediction

# Global model instance
enhanced_sign_model = EnhancedSignLanguageModel() 
import numpy as np
import pickle
import os
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
import joblib

class SignLanguageModel:
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        # Word-based labels instead of alphabet
        self.labels = [
            'HELLO', 'THANK_YOU', 'YES', 'NO', 'PLEASE', 'SORRY', 'GOOD_MORNING',
            'GOOD_NIGHT', 'HOW_ARE_YOU', 'I_LOVE_YOU', 'WELCOME', 'GOODBYE',
            'EAT', 'DRINK', 'WATER', 'FOOD', 'SLEEP', 'WAKE_UP', 'NOTHING',
            'HAT', 'DRESS', 'SUIT', 'SKIRT', 'SHIRT'  # Clothes words
        ]
        self.model_path = 'sign_language_model.pkl'
        self.scaler_path = 'sign_language_scaler.pkl'
        
    def extract_features(self, landmarks, use_enhanced=False):
        """Extract features from hand landmarks
        
        Args:
            landmarks: List of landmark objects with x, y, z attributes
            use_enhanced: If True, add distance features (requires model trained with enhanced features)
        """
        if not landmarks:
            return None
        
        if len(landmarks) < 21:
            return None
            
        # Convert landmarks to feature vector (basic coordinates)
        features = []
        for landmark in landmarks:
            features.extend([landmark.x, landmark.y, landmark.z])
        
        # Only add enhanced features if requested AND model supports it
        if use_enhanced:
            # Check if model exists and supports enhanced features
            # Enhanced features add 9 more dimensions (72 total vs 63)
            if self.model is not None and hasattr(self.model, 'n_features_in_'):
                expected_features = self.model.n_features_in_
                if expected_features == 72:  # Model was trained with enhanced features
                    # Add enhanced features: distances between key points
                    def calc_distance(lm1, lm2):
                        return np.sqrt((lm1.x - lm2.x)**2 + (lm1.y - lm2.y)**2 + (lm1.z - lm2.z)**2)
                    
                    # Key landmark indices (MediaPipe hand landmarks)
                    wrist = landmarks[0]
                    thumb_tip = landmarks[4]
                    index_tip = landmarks[8]
                    middle_tip = landmarks[12]
                    ring_tip = landmarks[16]
                    pinky_tip = landmarks[20]
                    
                    # Add relative distances
                    features.append(calc_distance(wrist, thumb_tip))
                    features.append(calc_distance(wrist, index_tip))
                    features.append(calc_distance(wrist, middle_tip))
                    features.append(calc_distance(thumb_tip, index_tip))
                    features.append(calc_distance(index_tip, middle_tip))
                    features.append(calc_distance(middle_tip, ring_tip))
                    features.append(calc_distance(ring_tip, pinky_tip))
                    features.append(calc_distance(thumb_tip, pinky_tip))  # Hand span
                    
                    # Hand center
                    center_x = (thumb_tip.x + index_tip.x + middle_tip.x + ring_tip.x + pinky_tip.x) / 5
                    center_y = (thumb_tip.y + index_tip.y + middle_tip.y + ring_tip.y + pinky_tip.y) / 5
                    center_z = (thumb_tip.z + index_tip.z + middle_tip.z + ring_tip.z + pinky_tip.z) / 5
                    
                    class Point:
                        def __init__(self, x, y, z):
                            self.x, self.y, self.z = x, y, z
                    center = Point(center_x, center_y, center_z)
                    features.append(calc_distance(wrist, center))
        
        # Normalize features
        features = np.array(features).reshape(1, -1)
        return features
    
    def predict(self, landmarks):
        """Predict sign language from hand landmarks"""
        if self.model is None:
            # Load pre-trained model or return default
            self.load_model()
            
        # Match feature dimension to trained model
        expected_features = getattr(self.model, 'n_features_in_', None)
        use_enhanced = (expected_features == 72)
        features = self.extract_features(landmarks, use_enhanced=use_enhanced)
        if features is None:
            return "NO_HANDS_DETECTED"
            
        # Scale features (check if scaler is fitted)
        if self.scaler is not None and hasattr(self.scaler, 'n_features_in_'):
            if features.shape[1] != self.scaler.n_features_in_:
                print(f"[WARNING] Feature dimension mismatch in predict: got {features.shape[1]}, expected {self.scaler.n_features_in_}")
                features_scaled = features  # Use unscaled features as fallback
            else:
                features_scaled = self.scaler.transform(features)
        else:
            features_scaled = features  # Scaler not fitted, use raw features
        
        # Predict
        prediction = self.model.predict(features_scaled)[0]
        confidence = np.max(self.model.predict_proba(features_scaled))
        
        # Return prediction with confidence (lower threshold for words)
        if confidence > 0.5:  # Lower threshold for word detection
            return prediction
        else:
            return "UNCERTAIN"
    
    def load_model(self):
        """Load pre-trained model"""
        try:
            if os.path.exists(self.model_path) and os.path.exists(self.scaler_path):
                self.model = joblib.load(self.model_path)
                self.scaler = joblib.load(self.scaler_path)
                print("Model loaded successfully")
            else:
                print("No pre-trained model found. Using dummy model.")
                self._create_dummy_model()
        except Exception as e:
            print(f"Error loading model: {e}")
            self._create_dummy_model()
    
    def _create_dummy_model(self):
        """Create a dummy model for testing"""
        # Create a simple random forest classifier
        self.model = RandomForestClassifier(n_estimators=100, random_state=42)
        
        # Create dummy training data
        X_dummy = np.random.rand(1000, 63)  # 21 landmarks * 3 coordinates
        y_dummy = np.random.choice(self.labels, 1000)
        
        # Fit the model
        self.model.fit(X_dummy, y_dummy)
        
        # Fit scaler
        self.scaler.fit(X_dummy)
        
        # Save the model
        self.save_model()
    
    def save_model(self):
        """Save the trained model"""
        try:
            joblib.dump(self.model, self.model_path)
            joblib.dump(self.scaler, self.scaler_path)
            print("Model saved successfully")
        except Exception as e:
            print(f"Error saving model: {e}")
    
    def train_model(self, X, y):
        """Train the model with new data"""
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Train model
        self.model = RandomForestClassifier(n_estimators=100, random_state=42)
        self.model.fit(X_scaled, y)
        
        # Save model
        self.save_model()
        
        print("Model trained and saved successfully")

# Global model instance
sign_model = SignLanguageModel() 
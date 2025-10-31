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
        self.labels = [
            'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M',
            'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z',
            'SPACE', 'DELETE', 'NOTHING'
        ]
        self.model_path = 'sign_language_model.pkl'
        self.scaler_path = 'sign_language_scaler.pkl'
        
    def extract_features(self, landmarks):
        """Extract features from hand landmarks"""
        if not landmarks:
            return None
            
        # Convert landmarks to feature vector
        features = []
        for landmark in landmarks:
            features.extend([landmark.x, landmark.y, landmark.z])
        
        # Normalize features
        features = np.array(features).reshape(1, -1)
        return features
    
    def predict(self, landmarks):
        """Predict sign language from hand landmarks"""
        if self.model is None:
            # Load pre-trained model or return default
            self.load_model()
            
        features = self.extract_features(landmarks)
        if features is None:
            return "NO_HANDS_DETECTED"
            
        # Scale features
        features_scaled = self.scaler.transform(features)
        
        # Predict
        prediction = self.model.predict(features_scaled)[0]
        confidence = np.max(self.model.predict_proba(features_scaled))
        
        # Return prediction with confidence
        if confidence > 0.7:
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
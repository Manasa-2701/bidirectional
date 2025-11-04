"""
Simple script to collect training data for word-based sign language detection
Usage: Run this script and follow prompts to collect samples for each word
"""

import cv2
import mediapipe as mp
import numpy as np
import os
import pickle
from sign_language_model import sign_model

# Initialize MediaPipe
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=2,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.5
)

def extract_features_from_frame(frame):
    """Extract hand landmarks from a frame"""
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(frame_rgb)
    
    if not results.multi_hand_landmarks:
        return None
    
    # Use the first detected hand
    hand_landmarks = results.multi_hand_landmarks[0]
    landmarks = []
    for landmark in hand_landmarks.landmark:
        landmarks.append({
            'x': landmark.x,
            'y': landmark.y,
            'z': landmark.z
        })
    
    # Convert to feature vector
    features = []
    for lm in landmarks:
        features.extend([lm['x'], lm['y'], lm['z']])
    
    return np.array(features).reshape(1, -1)

def collect_training_data(word_label):
    """Collect training samples for a specific word"""
    cap = cv2.VideoCapture(0)
    samples = []
    
    print(f"\n=== Collecting samples for word: {word_label} ===")
    print("Press SPACE to capture a sample (hold the sign steady)")
    print("Press 'q' when done collecting samples")
    print("Aim for 10-20 samples per word\n")
    
    sample_count = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Flip frame horizontally for mirror effect
        frame = cv2.flip(frame, 1)
        
        # Extract features
        features = extract_features_from_frame(frame)
        
        if features is not None:
            # Draw landmarks on frame
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(frame_rgb)
            if results.multi_hand_landmarks:
                mp.solutions.drawing_utils.draw_landmarks(
                    frame, results.multi_hand_landmarks[0], mp_hands.HAND_CONNECTIONS
                )
        
        # Display frame
        cv2.putText(frame, f"Word: {word_label} | Samples: {sample_count} | Press SPACE to capture", 
                   (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.imshow('Training Data Collection', frame)
        
        key = cv2.waitKey(1) & 0xFF
        
        if key == ord(' '):  # Space bar to capture
            if features is not None:
                samples.append(features.flatten())
                sample_count += 1
                print(f"Sample {sample_count} captured!")
            else:
                print("No hands detected! Please show your hands.")
        
        elif key == ord('q'):  # Quit
            break
    
    cap.release()
    cv2.destroyAllWindows()
    
    return np.array(samples) if samples else None

def main():
    print("=" * 60)
    print("Word-Based Sign Language Training Data Collection")
    print("=" * 60)
    
    # Load existing training data if available
    training_data_file = 'word_training_data.pkl'
    if os.path.exists(training_data_file):
        with open(training_data_file, 'rb') as f:
            all_X, all_y = pickle.load(f)
        print(f"\nLoaded existing training data: {len(all_X)} samples")
    else:
        all_X = []
        all_y = []
    
    # Available words
    words = sign_model.labels
    
    print("\nAvailable words to train:")
    for i, word in enumerate(words, 1):
        print(f"  {i}. {word}")
    
    while True:
        print("\n" + "=" * 60)
        print("Options:")
        print("  1. Collect training data for a word")
        print("  2. Train the model with collected data")
        print("  3. View collected data statistics")
        print("  4. Exit")
        
        choice = input("\nEnter your choice (1-4): ").strip()
        
        if choice == '1':
            print("\nEnter word label (or number from list):")
            word_input = input().strip().upper()
            
            # Check if it's a number
            try:
                word_idx = int(word_input) - 1
                if 0 <= word_idx < len(words):
                    word_label = words[word_idx]
                else:
                    print("Invalid number!")
                    continue
            except ValueError:
                word_label = word_input
                if word_label not in words:
                    print(f"Word '{word_label}' not in available words. Adding it...")
                    sign_model.labels.append(word_label)
                    words = sign_model.labels
            
            # Collect samples
            samples = collect_training_data(word_label)
            
            if samples is not None and len(samples) > 0:
                # Add to training data
                all_X.extend(samples)
                all_y.extend([word_label] * len(samples))
                
                # Save training data
                with open(training_data_file, 'wb') as f:
                    pickle.dump((all_X, all_y), f)
                
                print(f"\n✅ Collected {len(samples)} samples for '{word_label}'")
                print(f"Total samples: {len(all_X)}")
            else:
                print("❌ No samples collected!")
        
        elif choice == '2':
            if len(all_X) == 0:
                print("❌ No training data collected yet!")
                continue
            
            print(f"\nTraining model with {len(all_X)} samples...")
            print(f"Words: {set(all_y)}")
            
            X = np.array(all_X)
            y = np.array(all_y)
            
            # Train the model
            sign_model.train_model(X, y)
            
            print("✅ Model trained and saved successfully!")
        
        elif choice == '3':
            if len(all_X) == 0:
                print("❌ No training data collected yet!")
                continue
            
            print(f"\nTraining Data Statistics:")
            print(f"  Total samples: {len(all_X)}")
            print(f"  Unique words: {len(set(all_y))}")
            
            from collections import Counter
            word_counts = Counter(all_y)
            print("\n  Samples per word:")
            for word, count in sorted(word_counts.items()):
                print(f"    {word}: {count}")
        
        elif choice == '4':
            print("\nExiting...")
            break
        
        else:
            print("Invalid choice!")

if __name__ == "__main__":
    main()


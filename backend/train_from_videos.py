"""
Train sign language model from video files in a folder
Processes video files and extracts hand landmarks for training
"""

import cv2
import mediapipe as mp
import numpy as np
import os
import pickle
from pathlib import Path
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
    """Extract hand landmarks from a frame with enhanced features"""
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(frame_rgb)
    
    if not results.multi_hand_landmarks:
        return None
    
    # Use the first detected hand
    hand_landmarks = results.multi_hand_landmarks[0]
    landmarks = hand_landmarks.landmark
    
    if len(landmarks) < 21:
        return None
    
    # Convert landmarks to feature vector (basic coordinates)
    features = []
    for landmark in landmarks:
        features.extend([landmark.x, landmark.y, landmark.z])
    
    # Add enhanced features: distances between key points
    def calc_distance(lm1, lm2):
        return np.sqrt((lm1.x - lm2.x)**2 + (lm1.y - lm2.y)**2 + (lm1.z - lm2.z)**2)
    
    # Key landmark indices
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
    
    # Create a simple object for center point
    class Point:
        def __init__(self, x, y, z):
            self.x, self.y, self.z = x, y, z
    
    center = Point(center_x, center_y, center_z)
    features.append(calc_distance(wrist, center))
    
    return np.array(features)

def process_video(video_path, label, frames_per_video=10):
    """
    Process a video file and extract features
    Args:
        video_path: Path to video file
        label: Label for this video (e.g., "HAT")
        frames_per_video: Number of frames to extract per video (default: 10)
    Returns:
        List of feature vectors
    """
    print(f"Processing: {os.path.basename(video_path)}")
    
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        print(f"  [ERROR] Could not open {video_path}")
        return []
    
    # Get video properties
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    
    # Calculate frame interval (to sample evenly)
    if total_frames > frames_per_video:
        frame_interval = total_frames // frames_per_video
    else:
        frame_interval = 1
    
    samples = []
    frame_count = 0
    extracted_count = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Extract frame at intervals
        if frame_count % frame_interval == 0 and extracted_count < frames_per_video:
            features = extract_features_from_frame(frame)
            if features is not None:
                samples.append(features)
                extracted_count += 1
        
        frame_count += 1
    
    cap.release()
    print(f"  [OK] Extracted {len(samples)} samples from {total_frames} frames")
    return samples

def train_from_folder(folder_path, label, frames_per_video=10):
    """
    Train model from all videos in a folder
    Args:
        folder_path: Path to folder containing video files
        label: Label for these videos (e.g., "HAT")
        frames_per_video: Number of frames to extract per video
    """
    folder = Path(folder_path)
    if not folder.exists():
        print(f"[ERROR] Folder not found: {folder_path}")
        return False
    
    # Find all video files
    video_extensions = ['.mp4', '.mov', '.MP4', '.MOV', '.avi', '.AVI']
    video_files = []
    for ext in video_extensions:
        video_files.extend(list(folder.glob(f'*{ext}')))
    
    if not video_files:
        print(f"[ERROR] No video files found in {folder_path}")
        return False
    
    print(f"\nFound {len(video_files)} video files")
    print(f"Label: {label}")
    print(f"Extracting {frames_per_video} frames per video\n")
    
    # Process all videos
    all_samples = []
    for video_file in video_files:
        samples = process_video(video_file, label, frames_per_video)
        all_samples.extend(samples)
    
    if not all_samples:
        print(f"[ERROR] No samples extracted from videos!")
        return False
    
    print(f"\n[SUCCESS] Total samples extracted: {len(all_samples)}")
    
    # Load existing training data
    training_data_file = 'word_training_data.pkl'
    if os.path.exists(training_data_file):
        with open(training_data_file, 'rb') as f:
            existing_X, existing_y = pickle.load(f)
        print(f"[INFO] Loaded existing training data: {len(existing_X)} samples")
    else:
        existing_X = []
        existing_y = []
    
    # Add new samples
    all_X = existing_X + all_samples
    all_y = existing_y + [label] * len(all_samples)
    
    # Save updated training data
    with open(training_data_file, 'wb') as f:
        pickle.dump((all_X, all_y), f)
    
    print(f"[SAVED] Saved {len(all_samples)} new samples for '{label}'")
    print(f"[INFO] Total samples now: {len(all_X)}")
    
    # Train the model
    print(f"\n[INFO] Training model...")
    
    # Ensure label is in model labels
    if label not in sign_model.labels:
        print(f"[INFO] Adding '{label}' to model labels")
        sign_model.labels.append(label)
    
    X = np.array(all_X)
    y = np.array(all_y)
    
    # Train the model
    sign_model.train_model(X, y)
    
    print(f"[SUCCESS] Model trained successfully!")
    print(f"[INFO] Labels: {sign_model.labels}")
    
    return True

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Train sign language model from video folder')
    parser.add_argument('folder', type=str, help='Path to folder containing video files')
    parser.add_argument('--label', type=str, default=None, help='Label for the videos (default: folder name)')
    parser.add_argument('--frames', type=int, default=10, help='Number of frames to extract per video (default: 10)')
    
    args = parser.parse_args()
    
    # Determine label from folder name if not provided
    if args.label is None:
        folder_name = Path(args.folder).name
        # Extract label from folder name (e.g., "37. Hat" -> "HAT")
        label = folder_name.split('.')[-1].strip().upper().replace(' ', '_')
    else:
        label = args.label.upper().replace(' ', '_')
    
    print("=" * 60)
    print("Video-Based Sign Language Training")
    print("=" * 60)
    print(f"Folder: {args.folder}")
    print(f"Label: {label}")
    print(f"Frames per video: {args.frames}")
    print("=" * 60)
    
    success = train_from_folder(args.folder, label, args.frames)
    
    if success:
        print("\n[SUCCESS] Training completed successfully!")
        print(f"[INFO] The model can now detect '{label}'")
        print(f"[INFO] Restart your Flask backend to use the updated model")
    else:
        print("\n[ERROR] Training failed!")

if __name__ == "__main__":
    main()


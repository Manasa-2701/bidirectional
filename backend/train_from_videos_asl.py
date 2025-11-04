"""
ASL-only trainer using a separate training data file to avoid mixing with other datasets.
"""
import cv2
import mediapipe as mp
import numpy as np
import os
import pickle
from pathlib import Path
from sign_language_model import sign_model

mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=2,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.5
)

def extract_features_from_frame(frame):
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(frame_rgb)
    if not results.multi_hand_landmarks:
        return None
    hand_landmarks = results.multi_hand_landmarks[0]
    landmarks = hand_landmarks.landmark
    if len(landmarks) < 21:
        return None
    features = []
    for landmark in landmarks:
        features.extend([landmark.x, landmark.y, landmark.z])
    # Enhanced distances
    def d(a, b):
        return np.sqrt((a.x-b.x)**2 + (a.y-b.y)**2 + (a.z-b.z)**2)
    w = landmarks[0]; t=landmarks[4]; i=landmarks[8]; m=landmarks[12]; r=landmarks[16]; p=landmarks[20]
    features += [d(w,t), d(w,i), d(w,m), d(t,i), d(i,m), d(m,r), d(r,p), d(t,p)]
    cx = (t.x+i.x+m.x+r.x+p.x)/5; cy=(t.y+i.y+m.y+r.y+p.y)/5; cz=(t.z+i.z+m.z+r.z+p.z)/5
    class P: 
        def __init__(self,x,y,z): self.x,self.y,self.z=x,y,z
    features.append(d(w, P(cx,cy,cz)))
    return np.array(features)

def process_video(video_path, frames_per_video=10):
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        print(f"  [ERROR] Could not open {video_path}")
        return []
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frame_interval = total_frames // frames_per_video if total_frames > frames_per_video else 1
    samples = []
    frame_count = 0
    extracted_count = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        if frame_count % frame_interval == 0 and extracted_count < frames_per_video:
            feat = extract_features_from_frame(frame)
            if feat is not None:
                samples.append(feat)
                extracted_count += 1
        frame_count += 1
    cap.release()
    return samples

def train_from_folder_asl(folder_path, label, frames_per_video=10):
    folder = Path(folder_path)
    if not folder.exists():
        print(f"[ERROR] Folder not found: {folder_path}")
        return False
    exts = ['.mp4', '.mov', '.MP4', '.MOV', '.avi', '.AVI']
    files = []
    for ext in exts:
        files.extend(list(folder.glob(f'*{ext}')))
    if not files:
        print(f"[ERROR] No video files found in {folder_path}")
        return False
    print(f"\n[ASL] {label}: {len(files)} videos")
    all_samples = []
    for f in files:
        all_samples.extend(process_video(f, frames_per_video))
    if not all_samples:
        print("[ERROR] No samples extracted!")
        return False
    print(f"[ASL] Samples: {len(all_samples)}")
    # Use separate ASL training file, but don't load existing to avoid mixing dims
    training_data_file = 'word_training_data_asl.pkl'
    all_X = all_samples
    all_y = [label] * len(all_samples)
    with open(training_data_file, 'ab') as _:
        pass
    # Train immediately on this label plus any accumulated in ASL file
    if os.path.getsize(training_data_file) > 0:
        try:
            with open(training_data_file, 'rb') as f:
                existing = pickle.load(f)
            if isinstance(existing, tuple) and len(existing) == 2:
                exX, exY = existing
                if isinstance(exX, list) and isinstance(exY, list):
                    all_X = exX + all_X
                    all_y = exY + all_y
        except Exception:
            # Start fresh if unreadable
            pass
    with open(training_data_file, 'wb') as f:
        pickle.dump((all_X, all_y), f)
    if label not in sign_model.labels:
        sign_model.labels.append(label)
    X = np.array(all_X)
    y = np.array(all_y)
    sign_model.train_model(X, y)
    print(f"[ASL] Trained model with labels: {sign_model.labels}")
    return True



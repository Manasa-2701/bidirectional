"""
Train TCN model from video folders for clothes words
TCN (Temporal Convolutional Network) is better for distinguishing similar signs
"""

import os
import cv2
import numpy as np
import argparse
from pathlib import Path
from tensorflow.keras.models import Model, load_model
from tensorflow.keras.layers import Input, Conv1D, BatchNormalization, ReLU, Dropout, Add, GlobalAveragePooling1D, Dense
from tensorflow.keras.utils import to_categorical
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint, ReduceLROnPlateau
from sklearn.model_selection import train_test_split
from sklearn.utils.class_weight import compute_class_weight
import mediapipe as mp

mp_holistic = mp.solutions.holistic

def residual_block(x, filters, kernel, dilation, dropout_rate=0.2):
    y = Conv1D(filters, kernel, padding='causal', dilation_rate=dilation)(x)
    y = BatchNormalization()(y)
    y = ReLU()(y)
    y = Dropout(dropout_rate)(y)
    y = Conv1D(filters, kernel, padding='causal', dilation_rate=dilation)(y)
    y = BatchNormalization()(y)
    if x.shape[-1] != filters:
        x = Conv1D(filters, 1, padding='same')(x)
    out = Add()([x, y])
    out = ReLU()(out)
    return out

def build_tcn(input_shape, num_classes):
    inp = Input(shape=input_shape)
    x = inp
    # Stack of dilated residual blocks
    for filters in [128, 128, 256]:
        for dilation in [1, 2, 4]:
            x = residual_block(x, filters=filters, kernel=3, dilation=dilation, dropout_rate=0.25)
    x = GlobalAveragePooling1D()(x)
    x = Dense(128, activation='relu')(x)
    x = Dropout(0.3)(x)
    out = Dense(num_classes, activation='softmax')(x)
    return Model(inp, out)

def extract_keypoints(results, hands_only=True):
    """Extract hand landmarks from MediaPipe results"""
    lh = np.zeros(21 * 3, dtype=np.float32)
    rh = np.zeros(21 * 3, dtype=np.float32)
    if results.left_hand_landmarks:
        lh = np.array([[lmk.x, lmk.y, lmk.z] for lmk in results.left_hand_landmarks.landmark], dtype=np.float32).flatten()
    if results.right_hand_landmarks:
        rh = np.array([[lmk.x, lmk.y, lmk.z] for lmk in results.right_hand_landmarks.landmark], dtype=np.float32).flatten()
    if hands_only:
        return np.concatenate([lh, rh], axis=0)
    pose = np.zeros(33 * 3, dtype=np.float32)
    if results.pose_landmarks:
        pose = np.array([[lmk.x, lmk.y, lmk.z] for lmk in results.pose_landmarks.landmark], dtype=np.float32).flatten()
    return np.concatenate([pose, lh, rh], axis=0)

def process_video_folder(folder_path, label, seq_len=30):
    """Process all videos in a folder and extract sequences"""
    folder = Path(folder_path)
    video_extensions = ['.mp4', '.mov', '.MP4', '.MOV', '.avi', '.AVI']
    video_files = []
    for ext in video_extensions:
        video_files.extend(list(folder.glob(f'*{ext}')))
    
    if not video_files:
        print(f"[ERROR] No video files in {folder_path}")
        return []
    
    sequences = []
    print(f"Processing {len(video_files)} videos for {label}...")
    
    with mp_holistic.Holistic(min_detection_confidence=0.5, min_tracking_confidence=0.5) as holistic:
        for video_file in video_files:
            cap = cv2.VideoCapture(str(video_file))
            if not cap.isOpened():
                continue
            
            frame_features = []
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = holistic.process(frame_rgb)
                kpts = extract_keypoints(results, hands_only=True)
                
                # Only add if we detected hands
                if np.any(kpts != 0):
                    frame_features.append(kpts)
            
            cap.release()
            
            # Create sequences from this video
            if len(frame_features) >= seq_len:
                # Take the middle sequence
                start_idx = (len(frame_features) - seq_len) // 2
                sequence = np.stack(frame_features[start_idx:start_idx + seq_len], axis=0)
                sequences.append(sequence)
            elif len(frame_features) > 0:
                # Pad shorter sequences
                pad_len = seq_len - len(frame_features)
                padded = frame_features + [np.zeros_like(frame_features[0])] * pad_len
                sequence = np.stack(padded, axis=0)
                sequences.append(sequence)
    
    print(f"  Extracted {len(sequences)} sequences from {label}")
    return sequences

def train_tcn_from_folders(base_folder, output_dir=None, seq_len=30, epochs=100, batch_size=16):
    """Train TCN model from multiple video folders"""
    base_path = Path(base_folder)
    if not base_path.exists():
        print(f"[ERROR] Folder not found: {base_folder}")
        return False
    
    if output_dir is None:
        output_dir = Path(__file__).parent / 'tcn_models'
    else:
        output_dir = Path(output_dir)
    output_dir.mkdir(exist_ok=True)
    
    # Find all subfolders
    subfolders = [f for f in base_path.iterdir() if f.is_dir()]
    
    if not subfolders:
        print(f"[ERROR] No subfolders found")
        return False
    
    print("=" * 60)
    print("TCN Training from Video Folders")
    print("=" * 60)
    print(f"Base folder: {base_folder}")
    print(f"Found {len(subfolders)} folders")
    print(f"Sequence length: {seq_len}")
    print(f"Output directory: {output_dir}")
    print("=" * 60)
    
    # Process all folders
    all_sequences = []
    all_labels = []
    label_map = {}
    
    for folder in subfolders:
        folder_name = folder.name
        label = folder_name.split('.')[-1].strip().upper().replace(' ', '_')
        
        if label not in label_map:
            label_map[label] = len(label_map)
        
        sequences = process_video_folder(folder, label, seq_len)
        all_sequences.extend(sequences)
        all_labels.extend([label_map[label]] * len(sequences))
    
    if not all_sequences:
        print("[ERROR] No sequences extracted!")
        return False
    
    # Convert to numpy arrays
    X = np.stack(all_sequences, axis=0).astype(np.float32)
    y_idx = np.array(all_labels)
    
    print(f"\n[INFO] Total sequences: {len(X)}")
    print(f"[INFO] Sequence shape: {X[0].shape}")
    print(f"[INFO] Labels: {list(label_map.keys())}")
    
    # Global standardization
    N, T, D = X.shape
    flat = X.reshape(N, T * D)
    mean = flat.mean(axis=0)
    std = flat.std(axis=0) + 1e-6
    flat = (flat - mean) / std
    X = flat.reshape(N, T, D).astype(np.float32)
    
    # Convert labels to categorical
    num_classes = len(label_map)
    y = to_categorical(y_idx, num_classes=num_classes)
    
    # Split data
    X_train, X_val, y_train, y_val, y_idx_train, y_idx_val = train_test_split(
        X, y, y_idx, test_size=0.2, stratify=y_idx, random_state=42
    )
    
    print(f"[INFO] Training samples: {len(X_train)}")
    print(f"[INFO] Validation samples: {len(X_val)}")
    
    # Compute class weights
    class_weights = compute_class_weight('balanced', classes=np.arange(num_classes), y=y_idx_train)
    class_weights = {i: float(w) for i, w in enumerate(class_weights)}
    
    # Build model
    model = build_tcn((T, D), num_classes=num_classes)
    model.compile(optimizer='adam', loss='categorical_crossentropy', metrics=['accuracy'])
    model.summary()
    
    # Callbacks
    ckpt_path = output_dir / 'best_tcn_model.h5'
    callbacks = [
        EarlyStopping(monitor='val_accuracy', patience=15, restore_best_weights=True, verbose=1),
        ModelCheckpoint(str(ckpt_path), monitor='val_accuracy', save_best_only=True, verbose=1),
        ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=6, verbose=1)
    ]
    
    # Train
    print("\n[INFO] Starting training...")
    history = model.fit(
        X_train, y_train,
        validation_data=(X_val, y_val),
        epochs=epochs,
        batch_size=batch_size,
        class_weight=class_weights,
        callbacks=callbacks,
        verbose=1
    )
    
    # Save artifacts
    model_path = output_dir / 'tcn_sign_model.h5'
    labels_path = output_dir / 'labels.npy'
    scaler_path = output_dir / 'scaler.npz'
    
    model.save(str(model_path))
    np.save(str(labels_path), np.array(list(label_map.keys())))
    np.savez_compressed(str(scaler_path), mean=mean, std=std, T=T, D=D)
    
    print(f"\n[SUCCESS] Training completed!")
    print(f"[SAVED] Model: {model_path}")
    print(f"[SAVED] Labels: {labels_path}")
    print(f"[SAVED] Scaler: {scaler_path}")
    print(f"[SAVED] Best checkpoint: {ckpt_path}")
    
    return True

def main():
    parser = argparse.ArgumentParser(description='Train TCN model from video folders')
    parser.add_argument('base_folder', type=str, help='Path to folder containing subfolders with videos')
    parser.add_argument('--output', type=str, default=None, help='Output directory for models')
    parser.add_argument('--seq_len', type=int, default=30, help='Sequence length (default: 30)')
    parser.add_argument('--epochs', type=int, default=100, help='Training epochs (default: 100)')
    parser.add_argument('--batch', type=int, default=16, help='Batch size (default: 16)')
    
    args = parser.parse_args()
    
    success = train_tcn_from_folders(
        args.base_folder,
        args.output,
        seq_len=args.seq_len,
        epochs=args.epochs,
        batch_size=args.batch
    )
    
    if success:
        print("\n[SUCCESS] TCN model trained successfully!")
        print("[INFO] Restart your Flask backend to use the TCN model")
    else:
        print("\n[ERROR] Training failed!")

if __name__ == "__main__":
    main()


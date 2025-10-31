import os
import cv2
import argparse
import numpy as np
from tensorflow.keras.models import load_model

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

try:
    import mediapipe as mp
except Exception:
    raise SystemExit("mediapipe is required. Install with: pip install mediapipe opencv-python")


def extract_keypoints(results, hands_only: bool = True) -> np.ndarray:
    """Hands-only by default for better robustness; match training if you used hands_only."""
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


def main():
    parser = argparse.ArgumentParser(description="Real-time ISL word recognition using webcam")
    parser.add_argument("--processed", default=os.path.join(".", "isl video", "processed"))
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--hands_only", action='store_true', help='Use hands-only features (match extractor)')
    parser.add_argument("--model_path", default=None, help='Optional explicit model path (.h5)')
    args = parser.parse_args()

    proc_dir = os.path.abspath(args.processed)
    # Prefer best checkpoint if present
    if args.model_path:
        model_path = args.model_path
    else:
        best_path = os.path.join(proc_dir, 'best_sign_to_text_model.h5')
        tcn_best = os.path.join(proc_dir, 'best_tcn_model.h5')
        # Preference: user-specified > TCN best > LSTM best > default LSTM
        if os.path.exists(tcn_best):
            model_path = tcn_best
        elif os.path.exists(best_path):
            model_path = best_path
        else:
            model_path = os.path.join(proc_dir, 'sign_to_text_model.h5')
    model = load_model(model_path)
    labels = np.load(os.path.join(proc_dir, 'labels.npy'))

    # Load scaler if available
    scaler = None
    scaler_file = os.path.join(proc_dir, 'scaler.npz')
    if os.path.exists(scaler_file):
        z = np.load(scaler_file)
        scaler = { 'mean': z['mean'], 'std': z['std'], 'T': int(z['T']), 'D': int(z['D']) }

    mp_holistic = mp.solutions.holistic
    sequence = []
    seq_len = 30
    smooth_k = 5
    recent_preds = []

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise SystemExit("Cannot open webcam")

    with mp_holistic.Holistic(min_detection_confidence=0.5, min_tracking_confidence=0.5) as holistic:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = holistic.process(rgb)
            kpts = extract_keypoints(results, hands_only=args.hands_only)
            sequence.append(kpts)
            sequence = sequence[-seq_len:]

            if len(sequence) == seq_len:
                arr = np.array(sequence, dtype=np.float32)
                if scaler is not None:
                    N, T, D = 1, arr.shape[0], arr.shape[1]
                    flat = arr.reshape(1, T * D)
                    flat = (flat - scaler['mean']) / (scaler['std'] + 1e-6)
                    inp = flat.reshape(1, T, D)
                else:
                    inp = np.expand_dims(arr, axis=0)
                probs = model.predict(inp, verbose=0)[0]
                idx = int(np.argmax(probs))
                conf = float(probs[idx])
                recent_preds.append(idx)
                recent_preds = recent_preds[-smooth_k:]
                # Majority vote smoothing
                if len(recent_preds) == smooth_k:
                    maj = max(set(recent_preds), key=recent_preds.count)
                    maj_conf = float(probs[maj])
                    if maj_conf >= args.threshold:
                        word = str(labels[maj])
                        cv2.putText(frame, f"{word} ({maj_conf:.2f})", (30, 80), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (0, 220, 0), 3)
                    else:
                        cv2.putText(frame, f"UNCERTAIN ({maj_conf:.2f})", (30, 80), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (0, 140, 255), 3)
                # Show top-3 for debugging
                top3 = np.argsort(probs)[-3:][::-1]
                txt = " | ".join([f"{labels[i]}:{probs[i]:.2f}" for i in top3])
                cv2.putText(frame, txt, (30, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

            cv2.imshow('ISL Real-time', frame)
            if cv2.waitKey(10) & 0xFF == ord('q'):
                break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == '__main__':
    main()



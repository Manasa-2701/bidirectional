import os
import cv2
import argparse
import numpy as np

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

try:
    import mediapipe as mp
except Exception as e:
    raise SystemExit("mediapipe is required. Install with: pip install mediapipe opencv-python")


mp_drawing = mp.solutions.drawing_utils
mp_holistic = mp.solutions.holistic

ALLOWED_EXT = (".mp4", ".mov", ".avi", ".MP4", ".MOV", ".AVI")
SEQUENCE_LENGTH_DEFAULT = 30

# Global toggle set by args
HANDS_ONLY = False


def extract_keypoints(results: "mp.solutions.holistic.Holistic") -> np.ndarray:
    """Return feature vector for a frame. Hands-only if HANDS_ONLY else pose+hands."""
    pose = np.zeros(33 * 3, dtype=np.float32)
    lh = np.zeros(21 * 3, dtype=np.float32)
    rh = np.zeros(21 * 3, dtype=np.float32)
    if results.left_hand_landmarks:
        lh = np.array([[lmk.x, lmk.y, lmk.z] for lmk in results.left_hand_landmarks.landmark], dtype=np.float32).flatten()
    if results.right_hand_landmarks:
        rh = np.array([[lmk.x, lmk.y, lmk.z] for lmk in results.right_hand_landmarks.landmark], dtype=np.float32).flatten()
    if HANDS_ONLY:
        return np.concatenate([lh, rh], axis=0)
    if results.pose_landmarks:
        pose = np.array([[lmk.x, lmk.y, lmk.z] for lmk in results.pose_landmarks.landmark], dtype=np.float32).flatten()
    return np.concatenate([pose, lh, rh], axis=0)


def process_video(video_path: str, sequence_length: int, visualize: bool) -> tuple[list[np.ndarray], list[np.ndarray]] | None:
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"[WARN] Cannot open video: {video_path}")
        return None

    frames_features: list[np.ndarray] = []
    frames_viz: list[np.ndarray] = []
    with mp_holistic.Holistic(min_detection_confidence=0.5, min_tracking_confidence=0.5) as holistic:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = holistic.process(image_rgb)
            kpts = extract_keypoints(results)
            frames_features.append(kpts)

            if visualize:
                # Draw landmarks on the original frame
                image_bgr = frame.copy()
                # 1. Draw landmark connections
                mp_drawing.draw_landmarks(image_bgr, results.face_landmarks, mp_holistic.FACEMESH_TESSELATION, 
                                         mp_drawing.DrawingSpec(color=(80,110,10), thickness=1, circle_radius=1),
                                         mp_drawing.DrawingSpec(color=(80,256,121), thickness=1, circle_radius=1))
                mp_drawing.draw_landmarks(image_bgr, results.pose_landmarks, mp_holistic.POSE_CONNECTIONS, 
                                         mp_drawing.DrawingSpec(color=(80,22,10), thickness=2, circle_radius=4),
                                         mp_drawing.DrawingSpec(color=(80,44,121), thickness=2, circle_radius=2))
                mp_drawing.draw_landmarks(image_bgr, results.left_hand_landmarks, mp_holistic.HAND_CONNECTIONS, 
                                         mp_drawing.DrawingSpec(color=(121,22,76), thickness=2, circle_radius=4),
                                         mp_drawing.DrawingSpec(color=(121,44,250), thickness=2, circle_radius=2))
                mp_drawing.draw_landmarks(image_bgr, results.right_hand_landmarks, mp_holistic.HAND_CONNECTIONS, 
                                         mp_drawing.DrawingSpec(color=(245,117,66), thickness=2, circle_radius=4),
                                         mp_drawing.DrawingSpec(color=(245,66,230), thickness=2, circle_radius=2))
                frames_viz.append(image_bgr)
    cap.release()

    if len(frames_features) == 0:
        print(f"[WARN] No features extracted from video: {video_path}")
        return None

    return frames_features, frames_viz


def save_visualization(frames_viz: list[np.ndarray], output_path: str, fps: int = 10):
    if not frames_viz:
        return
    h, w, _ = frames_viz[0].shape
    out = cv2.VideoWriter(output_path, cv2.VideoWriter_fourcc(*'mp4v'), fps, (w, h))
    for frame in frames_viz:
        out.write(frame)
    out.release()
    print(f"[INFO] Saved visualization video to {output_path}")


def pad_or_trim_sequence(frames: list[np.ndarray], target_len: int, feat_dim: int) -> np.ndarray:
    if len(frames) >= target_len:
        return np.stack(frames[:target_len], axis=0)
    else:
        pad = [np.zeros(feat_dim, dtype=np.float32)] * (target_len - len(frames))
        return np.stack(frames + pad, axis=0)


def main():
    parser = argparse.ArgumentParser(description="Extract MediaPipe Holistic landmarks (supports subfolders per class)")
    parser.add_argument("--data_dir", default=os.path.join(".", "isl video"), help="Root with videos or class subfolders")
    parser.add_argument("--save_dir", default=None, help="Folder to save processed .npy files (default: <data_dir>/processed)")
    parser.add_argument("--seq_len", type=int, default=SEQUENCE_LENGTH_DEFAULT, help="Frames per sample")
    parser.add_argument("--stride", type=int, default=8, help="Sliding window stride (frames)")
    parser.add_argument("--hands_only", action="store_true", help="Extract only hand landmarks (126 dims)")
    parser.add_argument("--visualize", action="store_true", help="Generate MP4 videos with overlaid landmarks for first frame of each sample")
    args = parser.parse_args()

    data_dir = os.path.abspath(args.data_dir)
    save_dir = os.path.abspath(args.save_dir) if args.save_dir else os.path.join(data_dir, "processed")
    os.makedirs(save_dir, exist_ok=True)
    global HANDS_ONLY
    HANDS_ONLY = bool(args.hands_only)

    # Determine if dataset uses subfolders per class
    entries = [os.path.join(data_dir, e) for e in os.listdir(data_dir)]
    class_dirs = [p for p in entries if os.path.isdir(p)]
    use_subdirs = len(class_dirs) > 0

    print(f"[INFO] Data: {data_dir}\n[INFO] Save: {save_dir}\n[INFO] Mode: {'subfolders' if use_subdirs else 'flat'}\n[INFO] Sequence length: {args.seq_len} stride={args.stride} hands_only={HANDS_ONLY}")

    total_samples = 0
    if use_subdirs:
        for cdir in sorted(class_dirs):
            label = os.path.basename(cdir).strip()
            vids = [f for f in os.listdir(cdir) if f.lower().endswith(ALLOWED_EXT)]
            if not vids:
                continue
            for fname in sorted(vids):
                vpath = os.path.join(cdir, fname)
                processed_data = process_video(vpath, args.seq_len, args.visualize)
                if processed_data is None:
                    continue
                frames_features, frames_viz = processed_data
                T = len(frames_features)
                D = len(frames_features[0])
                made_any = False
                for start in range(0, max(0, T - args.seq_len + 1), args.stride):
                    window = frames_features[start:start + args.seq_len]
                    if len(window) < args.seq_len:
                        break
                    arr = np.stack(window, axis=0).astype(np.float32)
                    stem = os.path.splitext(fname)[0]
                    out_name = f"{label}__{stem}__{start}.npy"
                    out_path = os.path.join(save_dir, out_name)
                    np.save(out_path, arr)
                    total_samples += 1
                    made_any = True
                    if args.visualize and frames_viz and len(frames_viz) >= start + args.seq_len:
                        viz_path = os.path.join(save_dir, f"{label}__{stem}__{start}.mp4")
                        save_visualization(frames_viz[start:start+args.seq_len], viz_path, fps=10)
                if not made_any and T > 0:
                    # Fallback: pad/truncate one sample if video shorter than seq_len
                    if T >= args.seq_len:
                        arr = pad_or_trim_sequence(frames_features, args.seq_len, D)
                    else:
                        arr = pad_or_trim_sequence(frames_features, args.seq_len, D)
                    stem = os.path.splitext(fname)[0]
                    out_name = f"{label}__{stem}__0.npy"
                    out_path = os.path.join(save_dir, out_name)
                    np.save(out_path, arr)
                    total_samples += 1
                    if args.visualize and frames_viz:
                        viz_path = os.path.join(save_dir, f"{label}__{stem}__0.mp4")
                        save_visualization(frames_viz, viz_path, fps=10)
        print(f"[OK] Generated {total_samples} samples for subdirs.")
    else:
        files = [f for f in os.listdir(data_dir) if f.lower().endswith(ALLOWED_EXT)]
        if not files:
            raise SystemExit(f"No video files found in {data_dir}")
        for fname in sorted(files):
            label = os.path.splitext(fname)[0]
            vpath = os.path.join(data_dir, fname)
            processed_data = process_video(vpath, args.seq_len, args.visualize)
            if processed_data is None:
                continue
            frames_features, frames_viz = processed_data
            T = len(frames_features)
            D = len(frames_features[0])
            made_any = False
            for start in range(0, max(0, T - args.seq_len + 1), args.stride):
                window = frames_features[start:start + args.seq_len]
                if len(window) < args.seq_len:
                    break
                arr = np.stack(window, axis=0).astype(np.float32)
                stem = os.path.splitext(fname)[0]
                out_name = f"{label}__{stem}__{start}.npy"
                out_path = os.path.join(save_dir, out_name)
                np.save(out_path, arr)
                total_samples += 1
                made_any = True
                if args.visualize and frames_viz and len(frames_viz) >= start + args.seq_len:
                    viz_path = os.path.join(save_dir, f"{label}__{stem}__{start}.mp4")
                    save_visualization(frames_viz[start:start+args.seq_len], viz_path, fps=10)
            if not made_any and T > 0:
                if T >= args.seq_len:
                    arr = pad_or_trim_sequence(frames_features, args.seq_len, D)
                else:
                    arr = pad_or_trim_sequence(frames_features, args.seq_len, D)
                out_path = os.path.join(save_dir, f"{label}__{label}__0.npy")
                np.save(out_path, arr)
                total_samples += 1
                if args.visualize and frames_viz:
                    viz_path = os.path.join(save_dir, f"{label}__{label}__0.mp4")
                    save_visualization(frames_viz, viz_path, fps=10)
        print(f"[OK] Generated {total_samples} samples for flat dir.")

    print("[DONE] Feature extraction complete.")


if __name__ == "__main__":
    main()



"""
Batch train ASL word model using a separate ASL cache file to avoid mixing dims
"""
import os
from pathlib import Path
from train_from_videos_asl import train_from_folder_asl


def train_all_folders_asl(base_folder, frames_per_video=15):
    base_path = Path(base_folder)
    if not base_path.exists():
        print(f"[ERROR] Folder not found: {base_folder}")
        return False
    subfolders = [f for f in base_path.iterdir() if f.is_dir()]
    if not subfolders:
        print(f"[ERROR] No subfolders found in {base_folder}")
        return False
    print("=" * 60)
    print("ASL Batch Training (separate cache)")
    print("=" * 60)
    print(f"Base folder: {base_folder}")
    print(f"Found {len(subfolders)} folders")
    print(f"Frames per video: {frames_per_video}")
    print("=" * 60)
    success = 0
    failed = []
    for idx, folder in enumerate(subfolders, 1):
        label = folder.name.strip().upper().replace(' ', '_')
        print(f"\n[{idx}/{len(subfolders)}] {label}")
        try:
            ok = train_from_folder_asl(str(folder), label, frames_per_video)
            if ok:
                success += 1
            else:
                failed.append(label)
        except Exception as e:
            print(f"[ERROR] {label}: {e}")
            failed.append(label)
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    print(f"Success: {success}/{len(subfolders)}")
    if failed:
        print("Failed:", failed)
    return success > 0


def main():
    import argparse
    ap = argparse.ArgumentParser(description='ASL batch trainer (separate cache)')
    ap.add_argument('base_folder', type=str)
    ap.add_argument('--frames', type=int, default=15)
    args = ap.parse_args()
    ok = train_all_folders_asl(args.base_folder, frames_per_video=args.frames)
    print("\n[SUCCESS]" if ok else "\n[ERROR]")


if __name__ == '__main__':
    main()



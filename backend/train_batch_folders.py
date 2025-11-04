"""
Batch train model from multiple folders
Processes all folders in a directory and trains on each word
"""

import os
import sys
from pathlib import Path
from train_from_videos import train_from_folder

def train_all_folders(base_folder, frames_per_video=15):
    """
    Train model from all subfolders in a directory
    Args:
        base_folder: Path to folder containing subfolders (e.g., "Clothes")
        frames_per_video: Number of frames to extract per video
    """
    base_path = Path(base_folder)
    if not base_path.exists():
        print(f"[ERROR] Folder not found: {base_folder}")
        return False
    
    # Find all subfolders
    subfolders = [f for f in base_path.iterdir() if f.is_dir()]
    
    if not subfolders:
        print(f"[ERROR] No subfolders found in {base_folder}")
        return False
    
    print("=" * 60)
    print("Batch Training from Multiple Folders")
    print("=" * 60)
    print(f"Base folder: {base_folder}")
    print(f"Found {len(subfolders)} folders")
    print(f"Frames per video: {frames_per_video}")
    print("=" * 60)
    
    success_count = 0
    failed_folders = []
    
    for i, folder in enumerate(subfolders, 1):
        folder_name = folder.name
        # Extract label from folder name (e.g., "37. Hat" -> "HAT")
        label = folder_name.split('.')[-1].strip().upper().replace(' ', '_')
        
        print(f"\n[{i}/{len(subfolders)}] Processing: {folder_name}")
        print(f"Label: {label}")
        print("-" * 60)
        
        try:
            success = train_from_folder(str(folder), label, frames_per_video)
            if success:
                success_count += 1
                print(f"[SUCCESS] Completed training for '{label}'")
            else:
                failed_folders.append(folder_name)
                print(f"[ERROR] Failed to train '{label}'")
        except Exception as e:
            failed_folders.append(folder_name)
            print(f"[ERROR] Exception while training '{label}': {e}")
    
    # Final summary
    print("\n" + "=" * 60)
    print("Training Summary")
    print("=" * 60)
    print(f"Successfully trained: {success_count}/{len(subfolders)} folders")
    
    if failed_folders:
        print(f"\nFailed folders:")
        for folder in failed_folders:
            print(f"  - {folder}")
    else:
        print("\nAll folders trained successfully!")
    
    print("\n[INFO] Restart your Flask backend to use the updated model")
    return success_count > 0

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Batch train model from multiple folders')
    parser.add_argument('base_folder', type=str, help='Path to folder containing subfolders with videos')
    parser.add_argument('--frames', type=int, default=15, help='Number of frames to extract per video (default: 15)')
    parser.add_argument('--limit', type=int, default=None, help='Limit number of folders to process (for testing)')
    
    args = parser.parse_args()
    
    # Get base path
    base_path = Path(args.base_folder)
    subfolders = [f for f in base_path.iterdir() if f.is_dir()]
    
    if args.limit:
        subfolders = subfolders[:args.limit]
        print(f"[INFO] Limiting to first {args.limit} folders")
    
    success = train_all_folders(args.base_folder, args.frames)
    
    if success:
        print("\n[SUCCESS] Batch training completed!")
    else:
        print("\n[ERROR] Batch training failed!")

if __name__ == "__main__":
    main()


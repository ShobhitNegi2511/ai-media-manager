
import os
import subprocess
import shutil

VIDEO_DIR = os.path.join(os.path.dirname(__file__), "video_output")


def fix_video(path: str) -> bool:
    """Re-mux a single MP4 with faststart. Returns True on success."""
    tmp = path + ".tmp.mp4"
    try:
        result = subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", path,
                "-c", "copy",            # no re-encoding, just remux
                "-movflags", "faststart",
                tmp,
            ],
            capture_output=True, text=True, timeout=60,
        )
        if result.returncode != 0:
            print(f"  ✗ ffmpeg error: {result.stderr[:200]}")
            if os.path.exists(tmp):
                os.remove(tmp)
            return False

        # Replace original with fixed version
        os.replace(tmp, path)
        return True

    except FileNotFoundError:
        print("  ✗ ffmpeg not found! Install it: https://ffmpeg.org/download.html")
        return False
    except Exception as e:
        print(f"  ✗ Error: {e}")
        if os.path.exists(tmp):
            os.remove(tmp)
        return False


def main():
    if not os.path.exists(VIDEO_DIR):
        print(f"Video directory not found: {VIDEO_DIR}")
        return

    mp4s = [f for f in os.listdir(VIDEO_DIR) if f.endswith(".mp4")]
    if not mp4s:
        print("No MP4 files found.")
        return

    print(f"Found {len(mp4s)} video(s) to fix:\n")

    fixed, failed = 0, 0
    for filename in mp4s:
        path = os.path.join(VIDEO_DIR, filename)
        size_mb = os.path.getsize(path) / (1024 * 1024)
        print(f"  [{fixed+failed+1}/{len(mp4s)}] {filename} ({size_mb:.1f} MB) ... ", end="", flush=True)

        if fix_video(path):
            new_size_mb = os.path.getsize(path) / (1024 * 1024)
            print(f"✓ fixed ({new_size_mb:.1f} MB)")
            fixed += 1
        else:
            failed += 1

    print(f"\nDone: {fixed} fixed, {failed} failed.")


if __name__ == "__main__":
    main()

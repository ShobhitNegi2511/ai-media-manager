
import os, sys, zipfile, shutil, subprocess, urllib.request

FFMPEG_URL  = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
INSTALL_DIR = r"C:\ffmpeg"
BIN_DIR     = os.path.join(INSTALL_DIR, "bin")

def run():
    if shutil.which("ffmpeg"):
        print("✓ ffmpeg already in PATH:", shutil.which("ffmpeg"))
        return

    # Check common install locations
    candidates = [
        r"C:\ffmpeg\bin\ffmpeg.exe",
        r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
    ]
    for c in candidates:
        if os.path.exists(c):
            print(f"✓ ffmpeg found at {c}")
            _add_to_path(os.path.dirname(c))
            return

    print("ffmpeg not found — downloading...")
    zip_path = os.path.join(os.environ["TEMP"], "ffmpeg.zip")
    print(f"  Downloading from {FFMPEG_URL}")
    print("  This is ~75 MB, please wait...")

    urllib.request.urlretrieve(FFMPEG_URL, zip_path, _progress)
    print("\n  Extracting...")

    with zipfile.ZipFile(zip_path, "r") as z:
        # The zip has one top-level folder like ffmpeg-7.x-essentials_build
        top = z.namelist()[0].split("/")[0]
        z.extractall(os.environ["TEMP"])

    extracted = os.path.join(os.environ["TEMP"], top)
    if os.path.exists(INSTALL_DIR):
        shutil.rmtree(INSTALL_DIR)
    shutil.copytree(os.path.join(extracted, "bin"), BIN_DIR)
    os.remove(zip_path)

    print(f"  Installed to {BIN_DIR}")
    _add_to_path(BIN_DIR)
    print("\n✓ Done! Restart your terminal / PowerShell then run the backend again.")
    print("  Verify with:  ffmpeg -version")


def _add_to_path(bin_dir: str):
    """Permanently add bin_dir to the user PATH via setx."""
    current = subprocess.run(
        ["powershell", "-Command",
         "[Environment]::GetEnvironmentVariable('PATH','User')"],
        capture_output=True, text=True,
    ).stdout.strip()
    if bin_dir.lower() not in current.lower():
        new_path = current + ";" + bin_dir
        subprocess.run(["setx", "PATH", new_path], check=True)
        print(f"  Added {bin_dir} to user PATH (restart terminal to take effect)")
    else:
        print(f"  {bin_dir} already in user PATH")


def _progress(count, block, total):
    pct = min(count * block / total * 100, 100)
    bar = "█" * int(pct / 2) + "░" * (50 - int(pct / 2))
    print(f"\r  [{bar}] {pct:.0f}%", end="", flush=True)


if __name__ == "__main__":
    if sys.platform != "win32":
        print("This script is for Windows only.")
        print("Linux/Mac: sudo apt install ffmpeg  or  brew install ffmpeg")
        sys.exit(0)
    run()

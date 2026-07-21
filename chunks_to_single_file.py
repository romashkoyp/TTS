# Concatenate all temp_chunk_*.mp3 files into a single MP3 using FFmpeg concat demuxer.
# Uses zero RAM regardless of file count (FFmpeg streams frame-by-frame).
# No re-encoding (-c copy) so it's lossless and near-instant.

import os
import re
import subprocess
import sys
import tempfile

OUTPUT_FILE = "audiobook.mp3"
MIN_FILE_SIZE = 1024  # bytes — skip files smaller than this (likely corrupted)


def find_chunk_files() -> list[str]:
    """Find and sort all temp_chunk_*.mp3 files by their numeric index."""
    pattern = re.compile(r'^temp_chunk_(\d+)\.mp3$')
    files = []
    for f in os.listdir('.'):
        m = pattern.match(f)
        if m:
            files.append((int(m.group(1)), f))
    files.sort()
    return [name for _, name in files]


def validate_files(files: list[str]) -> list[str]:
    """Filter out empty or too-small files and warn the user."""
    valid = []
    for f in files:
        size = os.path.getsize(f)
        if size < MIN_FILE_SIZE:
            print(f"  WARNING: {f} is too small ({size} bytes), skipping.")
        else:
            valid.append(f)
    return valid


def merge_with_ffmpeg(files: list[str], output: str) -> bool:
    """Merge MP3 files using FFmpeg concat demuxer. Returns True on success."""
    # Write the file list that FFmpeg concat expects
    filelist_path = os.path.join('.', '_ffmpeg_filelist.txt')
    try:
        with open(filelist_path, 'w', encoding='utf-8') as flist:
            for f in files:
                # FFmpeg requires forward slashes and escaped single quotes
                safe_name = f.replace("'", "'\\''")
                flist.write(f"file '{safe_name}'\n")

        cmd = [
            'ffmpeg',
            '-y',                   # overwrite output without asking
            '-f', 'concat',         # use concat demuxer
            '-safe', '0',           # allow relative paths
            '-i', filelist_path,    # input file list
            '-c', 'copy',           # copy streams, no re-encoding
            output
        ]

        print(f"\nRunning: {' '.join(cmd)}")
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode != 0:
            print(f"FFmpeg error:\n{result.stderr}")
            return False

        return True

    finally:
        # Clean up the temporary file list
        if os.path.isfile(filelist_path):
            os.remove(filelist_path)


def main():
    print("Scanning for chunk files...")
    files = find_chunk_files()
    if not files:
        print("No temp_chunk_*.mp3 files found.")
        sys.exit(1)

    print(f"Found {len(files)} chunk files (#{files[0]} ... #{files[-1]})")

    valid = validate_files(files)
    if not valid:
        print("No valid files to merge.")
        sys.exit(1)

    skipped = len(files) - len(valid)
    if skipped:
        print(f"  {skipped} file(s) skipped, {len(valid)} will be merged.")

    if merge_with_ffmpeg(valid, OUTPUT_FILE):
        size_mb = os.path.getsize(OUTPUT_FILE) / (1024 * 1024)
        print(f"\nDone! Saved as {OUTPUT_FILE} ({size_mb:.1f} MB)")
    else:
        print("\nMerge failed. Check FFmpeg output above.")
        sys.exit(1)


if __name__ == "__main__":
    main()
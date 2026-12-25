"""
Analyze the latest video to verify script ending is complete.
"""
import subprocess
import json
import os
import sys
import imageio_ffmpeg

sys.stdout.reconfigure(encoding='utf-8')

# Use bundled ffmpeg from imageio_ffmpeg
FFMPEG_PATH = imageio_ffmpeg.get_ffmpeg_exe()
# ffprobe is in the same directory as ffmpeg
FFPROBE_PATH = FFMPEG_PATH.replace('ffmpeg-win-x86_64-v7.1.exe', 'ffprobe-win-x86_64-v7.1.exe')
if not os.path.exists(FFPROBE_PATH):
    # fallback: use ffmpeg directly for probing
    FFPROBE_PATH = FFMPEG_PATH.replace('ffmpeg', 'ffprobe')

VIDEO_DIR = os.path.join(os.path.dirname(__file__), 'data', 'videos')

# Find all mp4 files sorted by modification time (newest first)
files = sorted(
    [f for f in os.listdir(VIDEO_DIR) if f.endswith('.mp4')],
    key=lambda x: os.path.getmtime(os.path.join(VIDEO_DIR, x)),
    reverse=True
)

print(f"Found {len(files)} video(s). Analyzing the 3 most recent complete ones...\n")

analyzed = 0
for fname in files:
    fpath = os.path.join(VIDEO_DIR, fname)
    size = os.path.getsize(fpath)
    if size < 1_000_000:  # skip tiny/incomplete files
        print(f"SKIP {fname} (size={size} bytes - too small, likely still compiling)")
        continue

    # Use ffmpeg with -i flag to get stream info (works when ffprobe not separately available)
    result = subprocess.run(
        [FFMPEG_PATH, '-v', 'quiet', '-print_format', 'json', '-show_streams', '-show_format', '-i', fpath],
        capture_output=True, text=True
    )
    # ffmpeg outputs probe data to stdout
    if not result.stdout.strip():
        # try with ffprobe path if it exists
        result = subprocess.run(
            [FFPROBE_PATH, '-v', 'error', '-show_streams', '-show_format', '-of', 'json', fpath],
            capture_output=True, text=True
        )

    if result.returncode != 0:
        print(f"ERROR analyzing {fname}: {result.stderr[:200]}")
        continue

    info = json.loads(result.stdout)
    fmt = info.get('format', {})
    duration = float(fmt.get('duration', 0))
    size_mb = size / (1024 * 1024)

    video_stream = next((s for s in info.get('streams', []) if s['codec_type'] == 'video'), None)
    audio_stream = next((s for s in info.get('streams', []) if s['codec_type'] == 'audio'), None)

    audio_dur = float(audio_stream.get('duration', 0)) if audio_stream else 0

    print(f"Video: {fname}")
    print(f"  Size: {size_mb:.1f} MB")
    print(f"  Total duration: {duration:.2f}s")
    print(f"  Video stream dur: {float(video_stream.get('duration', 0)):.2f}s" if video_stream else "  No video stream")
    print(f"  Audio stream dur: {audio_dur:.2f}s" if audio_stream else "  No audio stream")

    # Check if audio ends before video (which would mean script got cut off)
    if audio_dur > 0 and abs(audio_dur - duration) < 2:
        print(f"  STATUS: GOOD - Audio matches video duration (diff={abs(audio_dur-duration):.2f}s)")
    elif audio_dur > 0 and audio_dur < duration - 2:
        print(f"  STATUS: WARNING - Audio ends {duration - audio_dur:.2f}s BEFORE video ends (script may have been cut off!)")
    elif audio_dur > 0 and audio_dur > duration + 2:
        print(f"  STATUS: OK - Audio slightly longer than video (difference={audio_dur - duration:.2f}s)")
    print()

    analyzed += 1
    if analyzed >= 3:
        break

print("Analysis complete.")

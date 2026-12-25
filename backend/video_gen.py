import os
import requests
import random
import time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import PIL.Image
if not hasattr(PIL.Image, 'ANTIALIAS'):
    PIL.Image.ANTIALIAS = PIL.Image.Resampling.LANCZOS
PILImage = Image

from moviepy.editor import VideoFileClip, AudioFileClip, concatenate_videoclips, CompositeVideoClip, ImageClip
from moviepy.audio.fx.all import volumex
from backend.config import CACHE_DIR, VIDEOS_DIR, load_settings

# Royalty-free music fallback URL (Lofi beat)
DEFAULT_MUSIC_URL = "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3"
DEFAULT_MUSIC_PATH = CACHE_DIR / "background_music.mp3"

def download_file(url: str, dest_path: Path, timeout: int = 60):
    """Utility to download a file with stream visualization."""
    if dest_path.exists():
        return
    print(f"Downloading {url} to {dest_path}...")
    try:
        response = requests.get(url, stream=True, timeout=timeout)
        response.raise_for_status()
        with open(dest_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        print("Download complete.")
    except Exception as e:
        print(f"Failed to download file: {e}")

def get_pexels_video(query: str) -> str:
    """
    Searches Pexels for a vertical stock video based on query.
    Returns path to downloaded video, or None if failed.
    """
    settings = load_settings()
    api_key = settings.get("pexels_api_key", "").strip()
    
    # Ensure cache directory is ready
    os.makedirs(CACHE_DIR, exist_ok=True)
    
    clean_query = query.replace(" ", "_")
    local_video_path = CACHE_DIR / f"pexels_{clean_query}.mp4"
    
    if local_video_path.exists():
        return str(local_video_path)
        
    if not api_key:
        print("Pexels API key not configured. Video search skipped.")
        return None
        
    headers = {"Authorization": api_key}
    url = f"https://api.pexels.com/videos/search?query={query}&per_page=5&orientation=portrait"
    
    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        data = response.json()
        
        videos = data.get("videos", [])
        if not videos:
            print(f"No videos found on Pexels for: {query}")
            return None
            
        # Select a random video from results
        video = random.choice(videos)
        video_files = video.get("video_files", [])
        
        # Filter for vertical files (height > width)
        vertical_files = []
        for vf in video_files:
            w = vf.get("width")
            h = vf.get("height")
            link = vf.get("link")
            if w and h and link and h > w:
                vertical_files.append(vf)
                
        # Sort vertical files to find resolution closest to 720p width (faster rendering)
        best_file = None
        if vertical_files:
            vertical_files.sort(key=lambda x: abs(x.get("width", 0) - 720))
            best_file = vertical_files[0].get("link")
            
        if not best_file and video_files:
            best_file = video_files[0].get("link")
            
        if best_file:
            download_file(best_file, local_video_path)
            return str(local_video_path)
            
    except Exception as e:
        print(f"Error fetching video from Pexels: {e}")
        
    return None

def get_youtube_video(query: str) -> str:
    import subprocess
    import os
    
    os.makedirs(CACHE_DIR, exist_ok=True)
    clean_query = "".join([c for c in query if c.isalnum() or c == " "]).strip().replace(" ", "_")
    local_video_path = CACHE_DIR / f"yt_{clean_query}.mp4"
    
    if local_video_path.exists():
        return str(local_video_path)
        
    print(f"Downloading YouTube video for query: {query}")
    try:
        search_query = f"ytsearch1:{query} background video no copyright"
        cmd = [
            "yt-dlp",
            "--format", "bestvideo[ext=mp4][height<=1080]+bestaudio[ext=m4a]/best[ext=mp4]/best",
            "--output", str(local_video_path),
            "--no-playlist",
            "--match-filter", "duration <= 600",
            search_query
        ]
        
        subprocess.run(cmd, check=True, capture_output=True)
        
        if local_video_path.exists():
            return str(local_video_path)
    except Exception as e:
        print(f"Error downloading from YouTube: {e}")
        
    return None

def create_gradient_frame(width: int, height: int, t: float) -> np.ndarray:
    """Generates an animated gradient frame for dynamic fallback."""
    # Create smooth color waves using time t
    r1 = int(127 + 127 * np.sin(t * 0.5))
    g1 = int(127 + 127 * np.sin(t * 0.3 + 1.0))
    b1 = int(200 + 55 * np.cos(t * 0.4))
    
    r2 = int(30 + 30 * np.sin(t * 0.2))
    g2 = int(20 + 20 * np.cos(t * 0.6))
    b2 = int(80 + 30 * np.sin(t * 0.1))
    
    # Form a vertical gradient using vectorized operations
    ratio = np.linspace(0, 1, height).reshape(height, 1)
    
    r = (r1 * (1 - ratio) + r2 * ratio).astype(np.uint8)
    g = (g1 * (1 - ratio) + g2 * ratio).astype(np.uint8)
    b = (b1 * (1 - ratio) + b2 * ratio).astype(np.uint8)
    
    col = np.stack([r, g, b], axis=-1)  # shape: (height, 1, 3)
    base = np.tile(col, (1, width, 1))  # shape: (height, width, 3)
    return base

def make_gradient_clip(duration: float, width: int = 1080, height: int = 1920):
    """Creates an animated gradient background clip using MoviePy."""
    from moviepy.editor import VideoClip
    
    # We define a function to return the frame at time t
    def make_frame(t):
        return create_gradient_frame(width, height, t)
        
    return VideoClip(make_frame, duration=duration)

def create_3d_cube_frame(width: int, height: int, t: float) -> np.ndarray:
    import numpy as np
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (width, height), (20, 20, 30))
    draw = ImageDraw.Draw(img)
    
    vertices = np.array([
        [-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
        [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]
    ], dtype=float)
    scale = min(width, height) * 0.3
    angle_x, angle_y, angle_z = t * 0.8, t * 1.1, t * 0.5
    
    Rx = np.array([[1, 0, 0], [0, np.cos(angle_x), -np.sin(angle_x)], [0, np.sin(angle_x), np.cos(angle_x)]])
    Ry = np.array([[np.cos(angle_y), 0, np.sin(angle_y)], [0, 1, 0], [-np.sin(angle_y), 0, np.cos(angle_y)]])
    Rz = np.array([[np.cos(angle_z), -np.sin(angle_z), 0], [np.sin(angle_z), np.cos(angle_z), 0], [0, 0, 1]])
    
    pts = []
    for v in vertices:
        v_rot = v @ Rx @ Ry @ Rz
        z = v_rot[2] + 4
        f = 500 / z
        x = int(v_rot[0] * f * scale/500 + width/2)
        y = int(v_rot[1] * f * scale/500 + height/2)
        pts.append((x, y))
        
    edges = [(0,1), (1,2), (2,3), (3,0), (4,5), (5,6), (6,7), (7,4), (0,4), (1,5), (2,6), (3,7)]
    for e in edges:
        p1, p2 = pts[e[0]], pts[e[1]]
        draw.line([p1, p2], fill=(0, 255, 255), width=max(2, int(scale/30)))
        
    return np.array(img)

def make_3d_clip(duration: float, width: int = 1080, height: int = 1920):
    from moviepy.editor import VideoClip
    def make_frame(t):
        return create_3d_cube_frame(width, height, t)
    return VideoClip(make_frame, duration=duration)

def get_topic_image(query: str) -> str:
    """
    Fetch a relevant image for a given keyword.
    Priority: Pexels Photos API (keyword-matched) -> Picsum (random beautiful photo).
    """
    import os
    os.makedirs(CACHE_DIR, exist_ok=True)
    clean_query = "".join([c for c in query if c.isalnum() or c == " "]).strip().replace(" ", "_")[:50]
    local_image_path = CACHE_DIR / f"img_{clean_query}.jpg"
    
    # Use cache if valid
    if local_image_path.exists() and os.path.getsize(local_image_path) > 5000:
        print(f"Using cached image for '{query}'")
        return str(local_image_path)
    if local_image_path.exists():
        os.remove(local_image_path)
    
    # 1. Try Pexels Photos API (free, keyword-matched)
    settings = load_settings()
    pexels_key = settings.get("pexels_api_key", "").strip()
    if pexels_key:
        try:
            print(f"Fetching Pexels photo for: '{query}'")
            headers = {"Authorization": pexels_key}
            url = f"https://api.pexels.com/v1/search?query={query}&per_page=10&orientation=portrait"
            r = requests.get(url, headers=headers, timeout=15)
            if r.status_code == 200:
                photos = r.json().get("photos", [])
                if photos:
                    # Pick a random one from first 10 for variety
                    photo = random.choice(photos[:10])
                    img_url = photo["src"].get("portrait") or photo["src"]["original"]
                    print(f"Downloading Pexels photo: {img_url[:60]}...")
                    download_file(img_url, local_image_path, timeout=30)
                    if local_image_path.exists() and os.path.getsize(local_image_path) > 5000:
                        print(f"Pexels photo saved for '{query}'")
                        return str(local_image_path)
        except Exception as e:
            print(f"Pexels photo fetch failed: {e}")
    
    # 2. Fallback: Picsum (free, beautiful random photos — no key needed)
    try:
        print(f"Using Picsum fallback for '{query}'")
        # Use a seed based on query for consistent results per topic
        seed = abs(hash(query)) % 1000
        img_url = f"https://picsum.photos/seed/{seed}/1080/1920"
        download_file(img_url, local_image_path, timeout=20)
        if local_image_path.exists() and os.path.getsize(local_image_path) > 5000:
            return str(local_image_path)
    except Exception as e:
        print(f"Picsum fallback failed: {e}")
    
    return None

# Keep old name as alias for backward compat
get_pollinations_image = get_topic_image

def draw_subtitle_image(text: str, width: int = 1080, height: int = 1920, font_size: int = 75) -> np.ndarray:
    """
    Renders text onto a transparent PIL image for subtitles with word-by-word styling.
    Uses thick, bold viral fonts (Impact or Arial Black) and professional color highlighting.
    """
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Try standard Impact font (standard on Windows/macOS), fallback to Arial Black / Arial Bold
    try:
        font = ImageFont.truetype("impact.ttf", font_size)
    except:
        try:
            font = ImageFont.truetype("ariblk.ttf", font_size)
        except:
            try:
                # Linux DejaVuSans-Bold fallback
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", font_size)
            except:
                try:
                    font = ImageFont.truetype("arialbd.ttf", font_size)
                except:
                    font = ImageFont.load_default()
            
    # Wrap text to fit screen width (with padding)
    max_width = int(width * 0.85)
    words = text.split()
    lines = []
    current_line = []
    
    for word in words:
        current_line.append(word)
        test_line = " ".join(current_line)
        bbox = draw.textbbox((0, 0), test_line, font=font)
        line_w = bbox[2] - bbox[0]
        if line_w > max_width:
            if len(current_line) > 1:
                current_line.pop()
                lines.append(current_line)
                current_line = [word]
            else:
                lines.append(current_line)
                current_line = []
    if current_line:
        lines.append(current_line)
        
    # Render each line near the center-bottom of screen (slightly raised to avoid YouTube UI overlap)
    line_height = font_size + 20
    total_text_height = len(lines) * line_height
    start_y = int(height * 0.58) - (total_text_height // 2)
    
    for i, line_words in enumerate(lines):
        # Calculate space width
        space_bbox = draw.textbbox((0, 0), " ", font=font)
        space_w = space_bbox[2] - space_bbox[0]
        
        # Calculate individual word widths
        word_widths = []
        for word in line_words:
            w_bbox = draw.textbbox((0, 0), word, font=font)
            word_widths.append(w_bbox[2] - w_bbox[0])
            
        total_line_w = sum(word_widths) + space_w * (len(line_words) - 1)
        start_x = (width - total_line_w) // 2
        y = start_y + (i * line_height)
        
        current_x = start_x
        for idx, word in enumerate(line_words):
            # Select word highlight color (Yellow / Neon Green / White)
            # Alternate or center-focus word highlighting
            if len(line_words) > 1 and idx == 1:
                fill_color = (0, 255, 127, 255)  # Neon Green
            elif len(line_words) == 1 or idx == 0:
                fill_color = (255, 223, 0, 255)  # Bright Yellow
            else:
                fill_color = (255, 255, 255, 255)  # White

            # Outline shadow border for maximum readability on any background video
            border_thickness = 5
            for bx in range(-border_thickness, border_thickness + 1):
                for by in range(-border_thickness, border_thickness + 1):
                    if bx != 0 or by != 0:
                        draw.text((current_x + bx, y + by), word, font=font, fill=(0, 0, 0, 255))
                        
            # Draw actual word text
            draw.text((current_x, y), word, font=font, fill=fill_color)
            
            # Move cursor to next word start position
            current_x += word_widths[idx] + space_w
            
    return np.array(img)

def make_ken_burns_clip(img_path: str, duration: float, width: int = 1080, height: int = 1920):
    """
    Applies an animated Ken Burns effect (zoom-in, zoom-out, or pan) to a still image.
    Returns a VideoClip with smooth motion, making static images feel cinematic.
    """
    from moviepy.editor import VideoClip
    from PIL import Image as PILImage
    import numpy as np

    try:
        pil_img = PILImage.open(img_path).convert("RGB")
        # Upscale to 120% of target so we have room to pan/zoom without black borders
        pad_w = int(width * 1.25)
        pad_h = int(height * 1.25)
        pil_img = pil_img.resize((pad_w, pad_h), PILImage.LANCZOS)
        img_array = np.array(pil_img)

        # Pick random animation style
        effect = random.choice(["zoom_in", "zoom_out", "pan_right", "pan_left"])

        def make_frame(t):
            progress = t / max(duration, 0.001)  # 0.0 → 1.0

            if effect == "zoom_in":
                # Start at 100% of target size, zoom to 115%
                scale = 1.0 + 0.15 * progress
            elif effect == "zoom_out":
                # Start at 115%, zoom back to 100%
                scale = 1.15 - 0.15 * progress
            else:
                scale = 1.05  # Fixed slight zoom for pan effects

            crop_w = int(width * scale)
            crop_h = int(height * scale)
            crop_w = min(crop_w, pad_w)
            crop_h = min(crop_h, pad_h)

            if effect == "pan_right":
                x_offset = int((pad_w - crop_w) * progress)
                y_offset = (pad_h - crop_h) // 2
            elif effect == "pan_left":
                x_offset = int((pad_w - crop_w) * (1.0 - progress))
                y_offset = (pad_h - crop_h) // 2
            else:
                x_offset = (pad_w - crop_w) // 2
                y_offset = (pad_h - crop_h) // 2

            x_offset = max(0, min(x_offset, pad_w - crop_w))
            y_offset = max(0, min(y_offset, pad_h - crop_h))

            cropped = img_array[y_offset:y_offset + crop_h, x_offset:x_offset + crop_w]

            # Resize back to target
            pil_cropped = PILImage.fromarray(cropped).resize((width, height), PILImage.BILINEAR)
            return np.array(pil_cropped)

        clip = VideoClip(make_frame, duration=duration)
        clip = clip.set_fps(24)
        return clip

    except Exception as e:
        print(f"Ken Burns failed for {img_path}: {e} — falling back to static")
        return ImageClip(img_path).set_duration(duration).resize(height=height).crop(x_center=width / 2, width=width)


def make_progress_bar_clip(segment_start: float, total_duration: float,
                           seg_duration: float, width: int = 1080, height: int = 1920):
    """
    Draws a glowing horizontal progress bar at the top of the video that fills
    across the entire video duration, giving viewers a subconscious completion hook.
    """
    from moviepy.editor import VideoClip
    import numpy as np

    bar_height = 8  # px
    clip_h = bar_height + 4 # 12 px height instead of 1920 px!
    bar_color = (255, 80, 80)   # bright red-pink
    glow_color = (255, 160, 160)  # lighter glow

    def make_frame(t):
        frame = np.zeros((clip_h, width, 3), dtype=np.uint8)  # RGB (12 x 1080)
        global_t = segment_start + t
        fill_w = int((global_t / max(total_duration, 1)) * (width - 40)) + 20
        fill_w = min(fill_w, width - 20)

        # Draw glow (slightly taller, lighter)
        frame[0:clip_h, 20:fill_w] = glow_color
        # Draw bar
        frame[2:2 + bar_height, 20:fill_w] = bar_color
        return frame

    def make_mask(t):
        mask = np.zeros((clip_h, width), dtype=np.float32)  # 1-channel grayscale
        global_t = segment_start + t
        fill_w = int((global_t / max(total_duration, 1)) * (width - 40)) + 20
        fill_w = min(fill_w, width - 20)

        # Glow transparency mask
        mask[0:clip_h, 20:fill_w] = 100 / 255.0
        # Bar transparency mask
        mask[2:2 + bar_height, 20:fill_w] = 230 / 255.0
        return mask

    clip = VideoClip(make_frame, duration=seg_duration)
    clip.mask = VideoClip(make_mask, duration=seg_duration, ismask=True)
    clip = clip.set_fps(24)
    clip = clip.set_position((0, 30))
    return clip


def make_subtitle_clips(text: str, duration: float, width: int = 1080, height: int = 1920) -> list:
    """Splits text into 3-word chunks and returns animated ImageClips with pop-in effect."""
    from moviepy.editor import VideoClip
    import numpy as np
    from PIL import Image as PILImage

    words = text.split()
    chunk_size = 3
    chunks = [" ".join(words[i:i+chunk_size]) for i in range(0, len(words), chunk_size)]
    if not chunks:
        return []

    chunk_duration = duration / len(chunks)
    sub_clips = []
    current_time = 0.0

    for chunk in chunks:
        # Render the subtitle image
        sub_img_array = draw_subtitle_image(chunk, width, height, font_size=75)
        
        # Split into RGB and Alpha
        rgb_img = sub_img_array[:, :, :3]
        alpha_img = sub_img_array[:, :, 3]

        pop_duration = min(0.12, chunk_duration * 0.3)

        def scale_image(img, scale, w, h, channels):
            if scale >= 1.0:
                return img
            new_w = max(1, int(w * scale))
            new_h = max(1, int(h * scale))
            
            # Use PIL to resize
            pil_img = PILImage.fromarray(img)
            resized = pil_img.resize((new_w, new_h), PILImage.BILINEAR)
            
            # Paste onto center of canvas
            if channels == 3:
                canvas = np.zeros((h, w, 3), dtype=np.uint8)
            else:
                canvas = np.zeros((h, w), dtype=np.uint8)
                
            x0 = (w - new_w) // 2
            y0 = (h - new_h) // 2
            canvas[y0:y0 + new_h, x0:x0 + new_w] = np.array(resized)
            return canvas

        def make_color_frame(t, rgb=rgb_img, cd=chunk_duration, pd=pop_duration, w=width, h=height):
            scale = 0.85 + (0.15 * (t / pd)) if t < pd else 1.0
            return scale_image(rgb, scale, w, h, channels=3)

        def make_mask_frame(t, alpha=alpha_img, cd=chunk_duration, pd=pop_duration, w=width, h=height):
            scale = 0.85 + (0.15 * (t / pd)) if t < pd else 1.0
            scaled_alpha = scale_image(alpha, scale, w, h, channels=1)
            return scaled_alpha.astype(np.float32) / 255.0

        color_clip = VideoClip(make_color_frame, duration=chunk_duration)
        color_clip.mask = VideoClip(make_mask_frame, duration=chunk_duration, ismask=True)
        color_clip = color_clip.set_start(current_time).set_fps(24)
        sub_clips.append(color_clip)
        current_time += chunk_duration

    return sub_clips

def compile_video(segments: list, output_filename: str = None) -> str:
    """
    Compiles voiceovers, stock footage/gradient backgrounds, subtitles, and music.
    Returns path of the compiled video.
    """
    if not output_filename:
        output_filename = f"video_{int(time.time())}.mp4"
        
    output_path = VIDEOS_DIR / output_filename
    print(f"Stitch engine starting. Target output: {output_path}")
    
    # Download background music
    download_file(DEFAULT_MUSIC_URL, DEFAULT_MUSIC_PATH)
    
    video_segments = []
    width, height = 1080, 1920  # Standard Shorts dimensions
    
    settings = load_settings()
    video_source = settings.get("video_source", "pexels").lower()
    target_duration = int(settings.get("video_duration", 30))

    # Estimate total assembled duration to pass to progress bar
    total_script_duration = sum(seg["duration"] for seg in segments)
    cumulative_time = 0.0
    
    for i, seg in enumerate(segments):
        duration = seg["duration"]
        audio_path = seg["audio_path"]
        visual_query = seg.get("visual_keyword", "abstract motion")
        text = seg["text"]
        
        print(f"Processing clip {i} (duration {duration}s) | source: {video_source} | query: '{visual_query}'...")
        
        # 1. Fetch background media
        bg_clip = None
        bg_video_path = None
        
        # Fetch video file for video-based sources
        if video_source == "pexels":
            bg_video_path = get_pexels_video(visual_query)
        elif video_source == "youtube":
            bg_video_path = get_youtube_video(visual_query)
            
        # Build background clip based on source
        if video_source == "python_3d":
            bg_clip = make_3d_clip(duration, width, height)
            print("Using Python 3D Engine")
        elif video_source in ("pollinations", "pexels_image"):
            # Image mode: use animated Ken Burns effect instead of static ImageClip
            img_path = get_topic_image(visual_query)
            if img_path:
                try:
                    bg_clip = make_ken_burns_clip(img_path, duration, width, height)
                    print(f"Ken Burns clip created for '{visual_query}'")
                except Exception as e:
                    print(f"Ken Burns failed ({e}), falling back to static for '{visual_query}'")
                    try:
                        bg_clip = ImageClip(img_path).set_duration(duration).resize(height=height).crop(x_center=width/2, width=width)
                    except Exception as e2:
                        print(f"Static fallback also failed: {e2}")
                        bg_clip = None
            else:
                print(f"Image fetch failed for '{visual_query}', using gradient")
        elif bg_video_path:
            try:
                # Load stock video
                full_clip = VideoFileClip(bg_video_path)
                
                # Check video dimensions and fit/crop to vertical 9:16
                clip_w, clip_h = full_clip.size
                target_ratio = width / height
                clip_ratio = clip_w / clip_h
                
                if clip_ratio > target_ratio:
                    # Video is wider than 9:16 (horizontal) - crop sides
                    new_w = int(clip_h * target_ratio)
                    x_offset = (clip_w - new_w) // 2
                    cropped = full_clip.crop(x1=x_offset, y1=0, x2=x_offset+new_w, y2=clip_h)
                else:
                    # Video is taller than 9:16 - crop top/bottom
                    new_h = int(clip_w / target_ratio)
                    y_offset = (clip_h - new_h) // 2
                    cropped = full_clip.crop(x1=0, y1=y_offset, x2=clip_w, y2=y_offset+new_h)
                
                # Resize and loop/trim to duration
                resized = cropped.resize((width, height))
                
                if resized.duration < duration:
                    repeats = int(np.ceil(duration / resized.duration))
                    from moviepy.video.fx.all import loop
                    bg_clip = loop(resized, n=repeats).subclip(0, duration)
                else:
                    start_t = 0
                    if resized.duration - duration > 2:
                        start_t = random.uniform(0, resized.duration - duration - 1)
                    bg_clip = resized.subclip(start_t, start_t + duration)
                    
            except Exception as e:
                print(f"Failed to process stock video {bg_video_path}: {e}. Falling back to gradient.")
                bg_clip = None
                
        if not bg_clip:
            # Fallback: create dynamic gradient background
            bg_clip = make_gradient_clip(duration, width, height)
            
        # 2. Add Audio
        audio_clip = AudioFileClip(audio_path)
        bg_clip = bg_clip.set_audio(audio_clip)
        
        # 3. Progress bar overlay
        progress_clip = make_progress_bar_clip(
            segment_start=cumulative_time,
            total_duration=total_script_duration,
            seg_duration=duration,
            width=width,
            height=height
        )
        
        # 4. Subtitles with pop-in animation
        sub_clips = make_subtitle_clips(text, duration, width, height)
        
        # Composite: background + progress bar + subtitles
        segment_composite = CompositeVideoClip(
            [bg_clip, progress_clip] + sub_clips,
            size=(width, height)
        ).set_duration(duration)
        video_segments.append(segment_composite)

        cumulative_time += duration

    # Add beat-cut white flash (0.08s) between segments for rhythmic visual energy
    print("Adding beat-cut flashes between segments...")
    flash_duration = 0.08
    flash_arr = np.full((height, width, 3), 255, dtype=np.uint8)  # pure white
    flash_clip = ImageClip(flash_arr).set_duration(flash_duration).set_fps(24)

    interleaved = []
    for idx, seg_clip in enumerate(video_segments):
        interleaved.append(seg_clip)
        if idx < len(video_segments) - 1:  # no flash after the very last segment
            interleaved.append(flash_clip)

    # Concatenate all video segments with flashes
    print("Concatenating all segments...")
    final_video = concatenate_videoclips(interleaved, method="compose")
    
    actual_dur = final_video.duration
    print(f"Assembled video duration: {actual_dur:.1f}s | Target: {target_duration}s")
    
    # NO DURATION TRIM OR PAD (AS REQUESTED)
    # The script duration is generated to target (video_duration - 5)s.
    # The final video duration should be exactly the speech duration (actual_dur).
    # This prevents any cutoffs or silent/boring padding at the end of the video.
    print(f"Keeping natural video duration of {actual_dur:.1f}s to ensure script finishes completely without cutoffs or boring padding.")
    
    # 4. Add Background Music
    if DEFAULT_MUSIC_PATH.exists():
        try:
            print("Mixing background music...")
            bg_music = AudioFileClip(str(DEFAULT_MUSIC_PATH))
            # Loop music if it is shorter than the video
            if bg_music.duration < final_video.duration:
                from moviepy.audio.fx.all import audio_loop
                bg_music = audio_loop(bg_music, duration=final_video.duration)
            else:
                bg_music = bg_music.subclip(0, final_video.duration)
                
            # Reduce background music volume to 10% so it doesn't drown the voiceover
            bg_music = volumex(bg_music, 0.12)
            
            # Combine original audio (TTS) and music
            from moviepy.audio.AudioClip import CompositeAudioClip
            combined_audio = CompositeAudioClip([final_video.audio, bg_music])
            final_video = final_video.set_audio(combined_audio)
        except Exception as e:
            print(f"Could not add background music: {e}")
            
    # Render video
    print(f"Rendering final video file to {output_path}...")
    # Using libx264 and aac audio
    final_video.write_videofile(
        str(output_path),
        fps=24,
        codec="libx264",
        preset="ultrafast",
        audio_codec="aac",
        threads=4,
        logger=None # Suppress verbose progress bars in logs
    )
    
    # Close resources
    final_video.close()
    for clip in video_segments:
        clip.close()
        
    print("Video compilation finished successfully.")
    return str(output_path)

if __name__ == "__main__":
    # Test video compiler
    # Generate mock inputs
    test_segs = [
        {"text": "Space is completely silent because there is no atmosphere.", "duration": 5.0, "audio_path": str(CACHE_DIR / "segment_0.mp3")},
        {"text": "This means sound waves have no medium to travel through.", "duration": 4.5, "audio_path": str(CACHE_DIR / "segment_1.mp3")}
    ]
    # Make sure mock audio files exist
    from PIL import Image
    os.makedirs(CACHE_DIR, exist_ok=True)
    # create empty audio files if not exist
    for i, ts in enumerate(test_segs):
        if not os.path.exists(ts["audio_path"]):
            # Write a dummy silent audio/file for testing, or run voice_gen first
            from backend.voice_gen import generate_segment_audio
            generate_segment_audio(ts["text"], "en-US-GuyNeural", f"segment_{i}.mp3")
            
    compile_video(test_segs, "test_short.mp4")

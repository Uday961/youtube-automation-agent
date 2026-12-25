import os
import json
from pathlib import Path

# Base Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
CACHE_DIR = DATA_DIR / "cache"
VIDEOS_DIR = DATA_DIR / "videos"
FRONTEND_DIR = BASE_DIR / "frontend"

# Ensure all directories exist
for directory in [DATA_DIR, CACHE_DIR, VIDEOS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

SETTINGS_FILE = DATA_DIR / "settings.json"
YOUTUBE_CLIENT_SECRETS_FILE = DATA_DIR / "client_secret.json"
YOUTUBE_TOKENS_FILE = DATA_DIR / "youtube_tokens.json"

DEFAULT_SETTINGS = {
    "gemini_api_key": "",
    "openai_api_key": "",
    "claude_api_key": "",
    "pexels_api_key": "",
    "elevenlabs_api_key": "",
    "selected_niches": ["psychology_secrets", "unbelievable_realities", "cosmic_mysteries", "stoic_quotes", "trending", "satisfaction"],
    "selected_voice": "en-US-GuyNeural",
    "content_language": "english",  # "english" or "telugu"
    "daily_time_1": "12:00",
    "daily_time_2": "18:00",
    "daily_time_3": "21:00",
    "scheduler_active": True,
    "background_music": "default",
    "video_format": "shorts", # shorts (9:16) or long (16:9)
    "video_duration": 45, # Target duration in seconds — 45s is sweet spot for Shorts algorithm
    "video_source": "pexels" # pexels, youtube, or gradient
}


def load_settings():
    if not SETTINGS_FILE.exists():
        save_settings(DEFAULT_SETTINGS)
        return DEFAULT_SETTINGS
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            current = json.load(f)
            # Ensure any new keys are added
            updated = {**DEFAULT_SETTINGS, **current}
            return updated
    except Exception as e:
        print(f"Error loading settings: {e}")
        return DEFAULT_SETTINGS

def save_settings(settings_dict):
    try:
        # Load existing first to merge
        existing = load_settings() if SETTINGS_FILE.exists() else {}
        merged = {**existing, **settings_dict}
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(merged, f, indent=4)
        return True
    except Exception as e:
        print(f"Error saving settings: {e}")
        return False

# Load settings at startup
settings = load_settings()

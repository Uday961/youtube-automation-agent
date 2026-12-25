import os
import json
import time
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

from backend.config import DATA_DIR, load_settings
from backend.script_gen import generate_script
from backend.voice_gen import generate_voiceovers
from backend.video_gen import compile_video
from backend.uploader import upload_video_to_youtube, is_youtube_authenticated

HISTORY_FILE = DATA_DIR / "history.json"

def load_history() -> list:
    if not HISTORY_FILE.exists():
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading history: {e}")
        return []

def save_history(history: list):
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=4)
    except Exception as e:
        print(f"Error saving history: {e}")

def add_to_history(video_record: dict):
    history = load_history()
    # Add to start of list so it is sorted newest first
    history.insert(0, video_record)
    save_history(history)

# Global status tracking variable for active execution progress
pipeline_status = {
    "is_running": False,
    "current_step": "idle", # "idle", "script", "voice", "video", "uploading", "done", "error"
    "progress": 0,
    "message": "Agent idle. Ready to start.",
    "logs": []
}

def get_pipeline_status():
    return pipeline_status

def run_agent_pipeline(niche: str = None, force_privacy: str = None, script_mode: str = "auto", manual_script: str = "") -> dict:
    """
    Orchestrates the entire script -> voice -> video -> upload pipeline.
    Runs synchronously but intended to be run in a background thread.
    """
    global pipeline_status
    
    if pipeline_status["is_running"]:
        print("Pipeline is already running!")
        return {"error": "Pipeline already active."}
        
    pipeline_status["is_running"] = True
    pipeline_status["progress"] = 0
    pipeline_status["logs"] = []
    
    settings = load_settings()
    selected_niche = niche or settings.get("selected_niche", "fun_facts")
    voice = settings.get("selected_voice", "en-US-GuyNeural")
    video_format = settings.get("video_format", "shorts")
    
    video_filename = f"short_{int(time.time())}.mp4"
    record = {
        "timestamp": time.time(),
        "niche": selected_niche,
        "title": "Pending...",
        "filename": video_filename,
        "youtube_id": None,
        "status": "Running",
        "logs": []
    }
    
    def log(msg):
        try:
            print(f"[AGENT] {msg}")
        except UnicodeEncodeError:
            try:
                import sys
                sys.stdout.buffer.write(f"[AGENT] {msg}\n".encode('utf-8'))
            except Exception:
                print(f"[AGENT] {msg.encode('ascii', errors='replace').decode('ascii')}")
        formatted_log = f"{time.strftime('%H:%M:%S')} - {msg}"
        record["logs"].append(formatted_log)
        pipeline_status["logs"].append(formatted_log)
        pipeline_status["message"] = msg
        
    try:
        # Step 1: Script Generation
        pipeline_status["current_step"] = "script"
        pipeline_status["progress"] = 15
        log(f"Step 1: Generating script for niche '{selected_niche}'...")
        
        script = generate_script(selected_niche, script_mode, manual_script)
        record["title"] = script.get("title", "Untitled Short")
        record["description"] = script.get("description", "")
        record["tags"] = script.get("tags", [])
        log(f"Script generated successfully: '{record['title']}'")
        
        # Step 2: Voice Generation
        pipeline_status["current_step"] = "voice"
        pipeline_status["progress"] = 35
        log("Step 2: Generating Text-To-Speech audio files...")
        
        segments_with_audio = generate_voiceovers(script["segments"], voice)
        log("TTS voice files generated and timed successfully.")
        
        # Step 3: Video Compilation
        pipeline_status["current_step"] = "video"
        pipeline_status["progress"] = 60
        log("Step 3: Stitched media compilation (stock videos/gradients, subtitles, audio)...")
        
        video_path = compile_video(segments_with_audio, video_filename)
        log(f"Video compiled and saved to {video_path}")
        
        # Step 4: YouTube Upload
        pipeline_status["current_step"] = "uploading"
        pipeline_status["progress"] = 85
        log("Step 4: Preparing for YouTube upload...")
        
        if is_youtube_authenticated():
            privacy = force_privacy or "private" # Default to private for safety
            log(f"Uploading to YouTube as '{privacy}'...")
            try:
                youtube_id = upload_video_to_youtube(
                    video_path,
                    script["title"],
                    script["description"],
                    script["tags"],
                    privacy_status=privacy
                )
                record["youtube_id"] = youtube_id
                record["status"] = "Uploaded"
                log(f"Successfully uploaded! Video ID: {youtube_id}")
            except Exception as e:
                err_str = str(e)
                if "uploadLimitExceeded" in err_str:
                    record["status"] = "Rendered Locally (YouTube Quota Full)"
                    log("YouTube daily upload quota exceeded — video saved locally. Quota resets at midnight Pacific Time.")
                elif "quotaExceeded" in err_str:
                    record["status"] = "Rendered Locally (API Quota Exceeded)"
                    log(f"YouTube API quota exceeded — video saved locally. Try again tomorrow.")
                elif "forbidden" in err_str.lower() or "403" in err_str:
                    record["status"] = "Rendered Locally (Upload Permission Denied)"
                    log(f"YouTube upload permission denied. Check OAuth scopes.")
                else:
                    record["status"] = "Rendered (Upload Failed)"
                    log(f"YouTube upload failed: {e}")
        else:
            record["status"] = "Rendered Locally (Auth Required)"
            log("YouTube not authenticated. Video saved locally in Library.")
            
        pipeline_status["current_step"] = "done"
        pipeline_status["progress"] = 100
        log("Pipeline execution finished successfully.")
        
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        record["status"] = "Failed"
        pipeline_status["current_step"] = "error"
        log(f"Agent pipeline encountered an error: {e}")
        print(error_details)
        
    finally:
        pipeline_status["is_running"] = False
        add_to_history(record)
        
    return record

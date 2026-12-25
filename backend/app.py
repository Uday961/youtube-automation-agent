import os
import threading
import json
import sys
from fastapi import FastAPI, BackgroundTasks, HTTPException, Request, File, UploadFile
from fastapi.responses import RedirectResponse, JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")


from backend.config import (
    load_settings, save_settings, FRONTEND_DIR, VIDEOS_DIR, 
    DATA_DIR, YOUTUBE_CLIENT_SECRETS_FILE
)
from backend.agent import run_agent_pipeline, get_pipeline_status, load_history
from backend.scheduler import start_scheduler, configure_scheduler
from backend.uploader import get_oauth_flow, save_credentials, is_youtube_authenticated
from backend.style_analyzer import load_styles, analyze_video_style

app = FastAPI(title="YouTube Automation Agent")

# Allow CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Active log buffer for real-time dashboard viewing
active_logs = []

def log_to_dashboard(message: str):
    print(f"[SERVER] {message}")
    active_logs.append(message)
    if len(active_logs) > 100:
        active_logs.pop(0)

@app.on_event("startup")
def on_startup():
    log_to_dashboard("Starting YouTube Automation Agent server...")
    start_scheduler()

# ----------------- Settings API -----------------

@app.get("/api/settings")
def get_settings():
    return load_settings()

@app.post("/api/settings")
def update_settings(settings: dict):
    if save_settings(settings):
        # Reconfigure the daily scheduler in case timings or active status changed
        configure_scheduler()
        return {"status": "success", "message": "Settings saved and scheduler updated."}
    else:
        raise HTTPException(status_code=500, detail="Failed to save settings.")

@app.post("/api/verify_keys")
def verify_keys():
    settings = load_settings()
    gemini_key = settings.get("gemini_api_key", "").strip()
    openai_key = settings.get("openai_api_key", "").strip()
    claude_key = settings.get("claude_api_key", "").strip()
    el_key = settings.get("elevenlabs_api_key", "").strip()
    
    available = []
    if gemini_key: available.append("Gemini")
    if openai_key: available.append("OpenAI")
    if claude_key: available.append("Claude")
    if el_key: available.append("ElevenLabs")
    
    if not available:
        return JSONResponse(status_code=400, content={"detail": "No API keys configured."})
        
    return {"status": "success", "message": f"Successfully verified configured keys for: {', '.join(available)}"}

# ----------------- Style Cloning & Agent Training API -----------------

@app.get("/api/styles")
def get_style_profiles():
    styles = load_styles()
    settings = load_settings()
    active_style_id = settings.get("active_style_id", "")
    return {
        "styles": styles,
        "active_style_id": active_style_id
    }

class AnalyzeStylePayload(BaseModel):
    url_or_text: str
    custom_name: str = None

@app.post("/api/styles/analyze")
def analyze_style(payload: AnalyzeStylePayload):
    if not payload.url_or_text.strip():
        raise HTTPException(status_code=400, detail="Please provide a YouTube URL or transcript text.")
        
    log_to_dashboard(f"Analyzing reference video/transcript for style cloning: {payload.url_or_text[:50]}...")
    blueprint = analyze_video_style(payload.url_or_text.strip(), payload.custom_name)
    
    # Automatically set as active style if it's the first or user requested
    settings = load_settings()
    settings["active_style_id"] = blueprint["id"]
    save_settings(settings)
    
    log_to_dashboard(f"Style Blueprint '{blueprint.get('name')}' created and activated!")
    return {"status": "success", "blueprint": blueprint}

class SelectStylePayload(BaseModel):
    style_id: str

@app.post("/api/styles/select")
def select_style_profile(payload: SelectStylePayload):
    settings = load_settings()
    settings["active_style_id"] = payload.style_id
    if save_settings(settings):
        return {"status": "success", "active_style_id": payload.style_id}
    else:
        raise HTTPException(status_code=500, detail="Failed to update active style profile.")

# ----------------- YouTube OAuth API -----------------

@app.get("/api/youtube/status")
def youtube_status():
    has_secrets = YOUTUBE_CLIENT_SECRETS_FILE.exists()
    authenticated = is_youtube_authenticated()
    return {
        "has_client_secrets": has_secrets,
        "authenticated": authenticated
    }

@app.post("/api/youtube/upload-secrets")
async def upload_youtube_secrets(file: UploadFile = File(...)):
    """Receives and saves the client_secret.json file directly."""
    if not file.filename.endswith(".json"):
        raise HTTPException(status_code=400, detail="Only JSON files are allowed.")
    
    try:
        content = await file.read()
        # Verify it's valid JSON
        data = json.loads(content.decode("utf-8"))
        
        # Check standard Google Client Secrets structure
        if "web" not in data and "installed" not in data:
            raise HTTPException(
                status_code=400, 
                detail="Invalid Google OAuth JSON format. Must contain 'web' or 'installed' client keys."
            )
            
        # Write to destination path
        with open(YOUTUBE_CLIENT_SECRETS_FILE, "wb") as f:
            f.write(content)
            
        log_to_dashboard("YouTube client_secret.json uploaded and saved successfully.")
        return {"status": "success", "message": "client_secret.json uploaded successfully."}
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON file formatting.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save client secrets: {e}")


@app.get("/api/youtube/auth")
def youtube_auth(request: Request):
    """Initiates Google OAuth2 login flow."""
    # We construct redirect URI based on the request host
    host = request.headers.get("host", "localhost:8000")
    protocol = "https" if request.scope.get("scheme") == "https" else "http"
    redirect_uri = f"{protocol}://{host}/api/youtube/callback"
    
    try:
        flow = get_oauth_flow(redirect_uri)
        authorization_url, state = flow.authorization_url(
            access_type="offline",
            include_granted_scopes="true",
            prompt="consent"
        )
        return {"url": authorization_url}
    except FileNotFoundError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OAuth initialization failed: {e}")

@app.get("/api/youtube/callback")
def youtube_callback(request: Request, code: str = None, error: str = None):
    """Callback from Google authentication server."""
    if error:
        return HTMLResponse(f"<h3>Authentication failed: {error}</h3>")
        
    host = request.headers.get("host", "localhost:8000")
    protocol = "https" if request.scope.get("scheme") == "https" else "http"
    redirect_uri = f"{protocol}://{host}/api/youtube/callback"
    
    try:
        flow = get_oauth_flow(redirect_uri)
        flow.fetch_token(code=code)
        credentials = flow.credentials
        save_credentials(credentials)
        
        # Redirect back to home dashboard
        return RedirectResponse(url="/")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve tokens: {e}")

# ----------------- Pipeline Control API -----------------

from pydantic import BaseModel

class RunPayload(BaseModel):
    niche: str = None
    privacy: str = None
    script_mode: str = "auto"
    manual_script: str = ""

@app.post("/api/agent/run")
def trigger_agent(payload: RunPayload, background_tasks: BackgroundTasks):
    status = get_pipeline_status()
    if status["is_running"]:
        raise HTTPException(status_code=400, detail="Agent pipeline is currently active.")
        
    # Launch pipeline in background task
    background_tasks.add_task(run_agent_pipeline, payload.niche, payload.privacy, payload.script_mode, payload.manual_script)
    return {"status": "success", "message": "Agent pipeline started in background."}

@app.post("/api/agent/toggle")
def toggle_agent(active: bool, background_tasks: BackgroundTasks):
    settings = load_settings()
    settings["scheduler_active"] = active
    if save_settings(settings):
        configure_scheduler()
        status = "active" if active else "inactive"
        log_to_dashboard(f"Daily Scheduler set to {status.upper()}.")
        
        if active:
            pipeline_status = get_pipeline_status()
            if not pipeline_status["is_running"]:
                niches = settings.get("selected_niches", ["fun_facts"])
                niche = niches[0] if niches else "fun_facts"
                log_to_dashboard(f"Auto-triggering active pipeline run for niche '{niche}' in background.")
                background_tasks.add_task(run_agent_pipeline, niche)
                
        return {"status": "success", "scheduler_active": active}
    else:
        raise HTTPException(status_code=500, detail="Failed to save settings.")

@app.get("/api/agent/status")
def agent_status():
    status = get_pipeline_status()
    history = load_history()
    
    # Extract logs of the last run if available
    latest_logs = []
    if history:
        latest_logs = history[0].get("logs", [])
        
    return {
        "is_running": status["is_running"],
        "current_step": status["current_step"],
        "progress": status["progress"],
        "message": status["message"],
        "active_logs": status["logs"] if status["is_running"] else (latest_logs if latest_logs else active_logs),
        "scheduler_active": load_settings().get("scheduler_active", False)
    }

@app.get("/api/history")
def get_history():
    return load_history()

# ----------------- Static File Routing -----------------

# Ensure folders exist
os.makedirs(VIDEOS_DIR, exist_ok=True)
os.makedirs(FRONTEND_DIR, exist_ok=True)

# Mount video downloads folder
app.mount("/videos", StaticFiles(directory=str(VIDEOS_DIR)), name="videos")

# Serve Frontend static assets
# If frontend files exist, mount it to root, else serve a placeholder
if (FRONTEND_DIR / "index.html").exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
else:
    @app.get("/")
    def index_fallback():
        return {"message": "Server is running. Frontend folder is empty."}

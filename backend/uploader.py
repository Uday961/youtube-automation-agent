import os
import json
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from backend.config import YOUTUBE_CLIENT_SECRETS_FILE, YOUTUBE_TOKENS_FILE

# OAuth 2.0 Scopes required for YouTube uploading
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

def get_oauth_flow(redirect_uri: str) -> Flow:
    """Creates an OAuth flow instance using client_secret.json."""
    if not YOUTUBE_CLIENT_SECRETS_FILE.exists():
        raise FileNotFoundError(
            f"client_secret.json is missing in data/. Please download it from Google Cloud Console."
        )
    
    return Flow.from_client_secrets_file(
        str(YOUTUBE_CLIENT_SECRETS_FILE),
        scopes=SCOPES,
        redirect_uri=redirect_uri
    )

def save_credentials(credentials):
    """Saves OAuth credentials to youtube_tokens.json."""
    creds_data = {
        "token": credentials.token,
        "refresh_token": credentials.refresh_token,
        "token_uri": credentials.token_uri,
        "client_id": credentials.client_id,
        "client_secret": credentials.client_secret,
        "scopes": credentials.scopes
    }
    with open(YOUTUBE_TOKENS_FILE, "w", encoding="utf-8") as f:
        json.dump(creds_data, f, indent=4)
    print("YouTube credentials saved successfully.")

def load_credentials() -> Credentials:
    """Loads and refreshes YouTube OAuth credentials if they exist."""
    if not YOUTUBE_TOKENS_FILE.exists():
        return None
        
    try:
        with open(YOUTUBE_TOKENS_FILE, "r", encoding="utf-8") as f:
            creds_data = json.load(f)
            
        credentials = Credentials(
            token=creds_data.get("token"),
            refresh_token=creds_data.get("refresh_token"),
            token_uri=creds_data.get("token_uri"),
            client_id=creds_data.get("client_id"),
            client_secret=creds_data.get("client_secret"),
            scopes=creds_data.get("scopes")
        )
        
        # Refresh token if expired
        if credentials.expired and credentials.refresh_token:
            try:
                credentials.refresh(Request())
                save_credentials(credentials)
            except Exception as refresh_err:
                err_str = str(refresh_err)
                if "invalid_grant" in err_str or "Token has been expired or revoked" in err_str:
                    print("[AUTH] Refresh token revoked/expired. Deleting token file so user can re-auth.")
                    YOUTUBE_TOKENS_FILE.unlink(missing_ok=True)
                    return None
                raise
            
        return credentials
    except Exception as e:
        print(f"Error loading YouTube credentials: {e}")
        return None

def is_youtube_authenticated() -> bool:
    """Checks if valid YouTube credentials exist by attempting a refresh."""
    if not YOUTUBE_TOKENS_FILE.exists():
        return False
    try:
        import json as _json, requests as _req
        with open(YOUTUBE_TOKENS_FILE, "r", encoding="utf-8") as f:
            t = _json.load(f)
        r = _req.post("https://oauth2.googleapis.com/token", data={
            "client_id": t.get("client_id"),
            "client_secret": t.get("client_secret"),
            "refresh_token": t.get("refresh_token"),
            "grant_type": "refresh_token"
        }, timeout=10)
        if r.status_code == 200:
            # Save refreshed token for use during upload
            t["token"] = r.json().get("access_token", t["token"])
            with open(YOUTUBE_TOKENS_FILE, "w", encoding="utf-8") as f:
                _json.dump(t, f, indent=4)
            return True
        else:
            # Token is revoked — delete it so dashboard shows Disconnected
            print(f"[AUTH] Token invalid ({r.json().get('error_description', 'unknown')}). Removing token file.")
            YOUTUBE_TOKENS_FILE.unlink(missing_ok=True)
            return False
    except Exception as e:
        print(f"[AUTH] Could not verify token: {e}")
        # File exists but couldn't validate; assume it might work
        creds = load_credentials()
        return creds is not None

def upload_video_to_youtube(video_path: str, title: str, description: str, tags: list, privacy_status: str = "private") -> str:
    """
    Uploads a video to YouTube.
    Returns the uploaded Video ID, or raises exception.
    """
    creds = load_credentials()
    if not creds:
        raise PermissionError("YouTube not authenticated. Please log in on the Web Dashboard first.")
        
    print(f"Initializing YouTube upload for {video_path}...")
    youtube = build("youtube", "v3", credentials=creds)
    
    body = {
        "snippet": {
            "title": title[:100], # YouTube limit is 100 characters
            "description": description,
            "tags": tags,
            "categoryId": "22" # People & Blogs category
        },
        "status": {
            "privacyStatus": privacy_status, # "private", "public", or "unlisted"
            "selfDeclaredMadeForKids": False
        }
    }
    
    # Upload media file
    media = MediaFileUpload(
        video_path,
        mimetype="video/mp4",
        chunksize=1024*1024, # 1MB chunks
        resumable=True
    )
    
    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media
    )
    
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"Uploading progress: {int(status.progress() * 100)}%")
            
    video_id = response.get("id")
    print(f"Successfully uploaded video to YouTube! Video ID: {video_id}")
    return video_id

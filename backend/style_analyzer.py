import os
import json
import urllib.request
import yt_dlp
import google.generativeai as genai
from backend.config import DATA_DIR, load_settings

STYLES_FILE = DATA_DIR / "styles.json"

def load_styles() -> dict:
    if not STYLES_FILE.exists():
        return {}
    try:
        with open(STYLES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading styles: {e}")
        return {}

def save_style(style_id: str, style_data: dict) -> bool:
    try:
        styles = load_styles()
        styles[style_id] = style_data
        with open(STYLES_FILE, "w", encoding="utf-8") as f:
            json.dump(styles, f, indent=4)
        return True
    except Exception as e:
        print(f"Error saving style: {e}")
        return False

def fetch_youtube_transcript(url: str) -> dict:
    """
    Extracts video title, description, and transcript from a YouTube URL.
    """
    ydl_opts = {
        'skip_download': True,
        'writesubtitles': True,
        'writeautomaticsub': True,
        'subtitlesformat': 'json3',
        'quiet': True,
        'no_warnings': True
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            title = info.get('title', 'Unknown Title')
            description = info.get('description', '')
            
            # Fetch captions
            sub_url = None
            captions = info.get('automatic_captions') or info.get('subtitles') or {}
            for lang in ['en', 'en-orig', 'en-US', 'en-GB']:
                if lang in captions and len(captions[lang]) > 0:
                    sub_url = captions[lang][0].get('url')
                    break
            
            if not sub_url and len(captions) > 0:
                first_lang = list(captions.keys())[0]
                sub_url = captions[first_lang][0].get('url')
                
            transcript_text = ""
            if sub_url:
                req = urllib.request.urlopen(sub_url)
                data = json.loads(req.read().decode('utf-8'))
                events = data.get('events', [])
                text_chunks = []
                for e in events:
                    if 'segs' in e:
                        chunk = ''.join([s.get('utf8', '') for s in e.get('segs', [])]).strip()
                        if chunk and (not text_chunks or text_chunks[-1] != chunk):
                            text_chunks.append(chunk)
                transcript_text = ' '.join(text_chunks)
                
            return {
                "title": title,
                "description": description,
                "transcript": transcript_text or title
            }
    except Exception as e:
        print(f"Error extracting YouTube video transcript: {e}")
        return {
            "title": "Reference Video",
            "description": "",
            "transcript": ""
        }

def analyze_video_style(url_or_text: str, custom_name: str = None) -> dict:
    """
    Analyzes a reference video URL or text transcript and extracts a Style Blueprint using Gemini.
    """
    transcript_info = {}
    if "youtube.com" in url_or_text or "youtu.be" in url_or_text:
        transcript_info = fetch_youtube_transcript(url_or_text)
        sample_text = f"Title: {transcript_info['title']}\n\nTranscript: {transcript_info['transcript']}"
    else:
        sample_text = url_or_text
        transcript_info = {"title": "Custom Reference", "transcript": url_or_text}

    settings = load_settings()
    gemini_key = settings.get("gemini_api_key", "").strip()
    
    default_blueprint = {
        "id": "what_happens_if",
        "name": custom_name or transcript_info.get("title", "Curious Science / What Happens If Style"),
        "hook_formula": "Starts with 'If you [do X action], you will see...', stating a shocking anatomical or physical situation in the first 3 seconds.",
        "storytelling_arc": "1. Shocking Hook -> 2. Biological/Physical consequence -> 3. Medical/Scientific cause -> 4. How it is fixed or what happens next.",
        "tone": "Curious, educational, slightly shocking, fast-paced",
        "visual_style_prompt": "3D anatomical render, micro-medical footage, crisp high-contrast science visuals",
        "sentence_structure": "Direct, punchy, 8-12 words per sentence",
        "example_topics": [
            "What happens if you cut off a cow horn?",
            "What happens if a snake bites its own tail?",
            "What happens if you swallow chewing gum?",
            "What happens if a bee stings your eyeball?"
        ],
        "raw_reference": sample_text
    }

    if not gemini_key:
        save_style(default_blueprint["id"], default_blueprint)
        return default_blueprint

    prompt = f"""
    You are an elite YouTube Shorts Strategist & Content Analyst.
    Analyze the following viral YouTube Short transcript and title:

    {sample_text}

    Extract the exact structural blueprint, storytelling formula, and style guidelines that make this video viral.
    Return ONLY a valid JSON object with the following structure (no markdown formatting):

    {{
        "name": "Catchy name for this style profile (e.g. 'What Happens If... (Anatomical Science Style)')",
        "hook_formula": "Exact pattern used in the first 3 seconds to grab attention",
        "storytelling_arc": "Step-by-step breakdown of how the narrative progresses from start to end",
        "tone": "Overall emotional tone and delivery style (e.g., curious, shocking, educational, rapid)",
        "visual_style_prompt": "Specific visual style for stock footage searches (e.g., medical 3D renders, cinematic science, dark macro photography)",
        "sentence_structure": "Rule for sentence length and vocabulary (MUST specify ultra-simple words that even a 10-year-old child can understand, zero complex jargon)",
        "example_topics": [
            "3 specific viral video topic ideas following this exact formula"
        ]
    }}
    """

    try:
        genai.configure(api_key=gemini_key)
        available_models = [m.name for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
        flash_models = [m for m in available_models if 'flash' in m.lower()]
        target_model = flash_models[0] if flash_models else 'models/gemini-2.0-flash'
        
        model = genai.GenerativeModel(target_model)
        response = model.generate_content(
            prompt,
            generation_config={"response_mime_type": "application/json"},
            request_options={"timeout": 20.0}
        )
        blueprint = json.loads(response.text)
        
        style_id = custom_name.lower().replace(" ", "_") if custom_name else f"style_{int(os.urandom(3).hex(), 16)}"
        blueprint["id"] = style_id
        if custom_name:
            blueprint["name"] = custom_name
        blueprint["raw_reference"] = sample_text
        blueprint["reference_title"] = transcript_info.get("title", "")
        
        save_style(style_id, blueprint)
        return blueprint
    except Exception as e:
        print(f"Error analyzing style with Gemini: {e}")
        save_style(default_blueprint["id"], default_blueprint)
        return default_blueprint

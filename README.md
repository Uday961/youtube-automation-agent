# 🎬 YoutubeAutoAgent

**AI-Powered End-to-End YouTube Shorts & Video Automation Dashboard**

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![YouTube Data API v3](https://img.shields.io/badge/YouTube%20Data%20API-v3-FF0000?logo=youtube&logoColor=white)](https://developers.google.com/youtube/v3)
[![MoviePy](https://img.shields.io/badge/MoviePy-1.0.3-4B8BBE)](https://zulko.github.io/moviepy/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

YoutubeAutoAgent automates the entire YouTube content pipeline—from **script writing** and **AI style cloning** to **realistic voiceover synthesis**, **dynamic caption rendering**, **stock/background media compilation**, and **scheduled YouTube uploads**—all controlled from a modern local web dashboard.

---

## ✨ Key Features

- **Multi-LLM Script Generation** — Supports **Google Gemini** (`gemini-2.5-flash`), **OpenAI** (`gpt-4o-mini`), and **Anthropic Claude** with built-in fallback scripts if no API key is configured.
- **Viral Script Framework** — Structured hooks, pattern interrupts, concrete *how/why* explanations, engagement prompts, SEO titles, descriptions, and tags across rotating niches:
  - Psychology Secrets
  - Unbelievable Realities
  - Cosmic Mysteries
  - Stoic Quotes
  - Trending Topics
  - Satisfaction / ASMR
- **AI Style Cloning** — Paste any reference YouTube Short URL or transcript to extract a reusable Style Blueprint (hook formula, storytelling arc, tone, and visual style) using `yt-dlp` and Gemini.
- **Multi-Engine Voice Narration** — Choose between:
  - Free neural voices via **Edge TTS** (US, UK, AU, IN, and native Telugu)
  - Premium voices via **OpenAI TTS** (`tts-1`: Onyx, Alloy, Nova, Shimmer)
  - Hyper-realistic voices via **ElevenLabs** (`eleven_multilingual_v2`)
- **Dual-Language Telugu / Tenglish Pipeline** — Generates Romanized Tenglish captions for clean rendering alongside native Telugu Unicode text routed to native Telugu TTS voices (`te-IN-MohanNeural` / `te-IN-ShrutiNeural`).
- **Automated Video Compilation** — Combines **Pexels** vertical stock videos/photos, **YouTube CC** footage (`yt-dlp`), procedural visuals, background music, and bold word-highlighted captions via **MoviePy** & **Pillow**.
- **YouTube OAuth 2.0 Resumable Upload** — Upload `client_secret.json` directly through the dashboard, authorize once, and automatically refresh tokens and upload as `private` (safe default), `unlisted`, or `public`.
- **3× Daily Auto-Pilot Scheduler** — Powered by **APScheduler** (configured for `Asia/Kolkata` / IST with misfire grace handling), plus optional Windows auto-start & wake timer scripts.
- **Live Web Dashboard** — Real-time pipeline progress bar, streaming terminal logs, manual or automated script mode, key verification, and local video library with built-in preview modal.

---

## 🏗️ Architecture

```mermaid
flowchart LR
    UI["Web Dashboard<br/>(HTML / CSS / JS)"] --> API["FastAPI Backend<br/>(backend/app.py)"]
    SCH["APScheduler<br/>(3× Daily Jobs)"] --> AGENT["Agent Pipeline<br/>(backend/agent.py)"]
    API --> AGENT
    AGENT --> SCRIPT["1. Script Generator<br/>(Gemini / OpenAI / Claude)"]
    SCRIPT --> VOICE["2. Voice Synthesis<br/>(Edge TTS / OpenAI / ElevenLabs)"]
    VOICE --> VIDEO["3. Video Compiler<br/>(Pexels / yt-dlp / MoviePy)"]
    VIDEO --> UPLOAD["4. YouTube Uploader<br/>(OAuth 2.0 / Data API v3)"]
    STYLE["Style Analyzer<br/>(yt-dlp + Gemini)"] -.-> SCRIPT
```

---

## 📁 Project Structure

```text
youtube_automation_agent/
├── backend/
│   ├── app.py                  # FastAPI server, REST API routes, static hosting
│   ├── agent.py                # End-to-end pipeline orchestrator & history tracking
│   ├── config.py               # Paths, default configuration, settings loader/saver
│   ├── script_gen.py           # Multi-LLM script writer & niche/SEO prompt engine
│   ├── style_analyzer.py       # Reference YouTube URL/transcript style cloning
│   ├── voice_gen.py            # Edge TTS, OpenAI TTS & ElevenLabs integration
│   ├── video_gen.py            # Media fetching, caption rendering & MoviePy compiler
│   ├── uploader.py             # Google OAuth 2.0 flow & resumable YouTube uploader
│   ├── scheduler.py            # APScheduler daily rotation & cron management
│   └── fallback_scripts.json   # Offline fallback script bank
├── frontend/
│   ├── index.html              # Dashboard UI
│   ├── style.css               # Glassmorphism dark UI styling
│   └── app.js                  # Dashboard state, polling, OAuth & controls
├── data/
│   └── settings.example.json   # Sample config template (copy to settings.json)
├── analyze_video.py            # Utility script to inspect audio/video durations
├── requirements.txt            # Python dependencies
├── run.bat                     # One-click Windows setup & server launch
├── Start_Agent.bat             # Launch server silently in background (Windows)
├── start_server.ps1            # PowerShell background launcher
├── start_server_silent.vbs     # Hidden wrapper for PowerShell launcher
├── Launch_Dashboard.vbs        # Ensures server is running & opens dashboard
├── Setup_AutoStart.bat         # Optional Windows Task Scheduler & wake timer setup
├── stop_server.bat             # Stops the running server on port 8000
├── LICENSE                     # MIT License
└── .gitignore                  # Protects secrets, tokens, logs & media
```

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+**
- **Git**
- At least one AI script API key (optional — fallback scripts work without keys): **Google Gemini** (free tier available), **OpenAI**, or **Anthropic**
- **Google Cloud Console** project with **YouTube Data API v3** enabled (for automatic uploads)

### Installation (Windows — One Click)

1. Clone the repository:
   ```bash
   git clone https://github.com/<your-username>/<your-repo-name>.git
   cd <your-repo-name>
   ```
2. Run the setup and launcher script:
   ```bat
   run.bat
   ```
   This creates `venv/`, installs `requirements.txt`, starts the FastAPI server on `http://localhost:8000`, and opens the dashboard in your browser.

### Manual Installation (Any OS)

```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate

pip install --upgrade pip
pip install -r requirements.txt

uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

Then open **http://localhost:8000** in your browser.

---

## ⚙️ Configuration

All settings can be configured directly from the **Control Center** in the web dashboard, which saves them locally to `data/settings.json` (git-ignored). Alternatively, copy the template:

```bash
cp data/settings.example.json data/settings.json
```

| Key | Purpose | Required |
| --- | --- | --- |
| `gemini_api_key` | Script generation & AI style cloning (`gemini-2.5-flash`) | Optional |
| `openai_api_key` | Script generation (`gpt-4o-mini`) & OpenAI TTS voices | Optional |
| `claude_api_key` | Script generation (Anthropic Claude) | Optional |
| `pexels_api_key` | Vertical stock videos & photos from Pexels | Optional |
| `elevenlabs_api_key` | Hyper-realistic TTS voices (`eleven_multilingual_v2`) | Optional |
| `content_language` | `"english"` or `"telugu"` (Tenglish captions + Telugu voice) | Yes |
| `selected_voice` | Edge TTS, `openai:<voice>`, or `elevenlabs:<voice_id>` | Yes |
| `video_format` | `"shorts"` (9:16 vertical) or `"long"` (16:9 horizontal) | Yes |
| `video_duration` | Target duration in seconds (`15`–`60`, default `45`) | Yes |
| `daily_time_1..3` | Daily cron schedule in `HH:MM` (24-hour, IST) | Optional |
| `scheduler_active` | Enable/disable automated daily runs | Optional |

### Setting Up YouTube Auto-Upload (OAuth 2.0)

1. Open [Google Cloud Console](https://console.cloud.google.com/) and create a new project.
2. Enable **YouTube Data API v3** under **APIs & Services → Library**.
3. Configure **OAuth consent screen** (User Type: *External*) and add your YouTube channel Gmail under **Test users**.
4. Go to **Credentials → Create Credentials → OAuth client ID** and choose **Desktop app** (or *Web application* with redirect URI `http://localhost:8000/api/youtube/callback`).
5. Download the JSON file and upload it via the **YouTube Credentials & Connection** panel on the dashboard (saved locally to `data/client_secret.json`).
6. Click **Authorize YouTube Channel** to complete OAuth login.

---

## 🖥️ Usage & Utility Scripts

- **`Launch_Dashboard.vbs`** — Starts the server silently (if not already running) and opens the dashboard.
- **`Start_Agent.bat`** — Runs the backend silently in the background via `start_server.ps1`.
- **`stop_server.bat`** — Stops the server process on port `8000`.
- **`Setup_AutoStart.bat`** *(Run as Administrator)* — Registers Windows Task Scheduler tasks for login auto-start and scheduled wake timers.
- **`python analyze_video.py`** — Checks the latest rendered MP4 files in `data/videos/` to verify audio/video stream durations.

> **Tip:** Uploaded videos default to **`private`** so you can review captions, add trending YouTube audio, and verify metadata before switching them to **Public** in YouTube Studio.

---

## 🔒 Security Notice

This repository is configured to keep your secrets out of version control. **Never commit or share**:

- `data/settings.json` (contains your API keys)
- `data/client_secret.json` (Google OAuth client credentials)
- `data/youtube_tokens.json` (live OAuth access & refresh tokens)
- `data/history.json` / `data/*.log` / `data/videos/`

---

## 📄 License

Distributed under the **MIT License**. See [LICENSE](LICENSE) for more information.

> **Disclaimer:** Make sure your automated content complies with the [YouTube Terms of Service](https://www.youtube.com/t/terms), API Services Terms, and applicable copyright/licensing rules for stock media, music, and voices.

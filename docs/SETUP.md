# AI Media Manager — Complete Setup Guide
**Version 2.0 | Full-Stack AI Content Generator**

---

## Project Structure

```
AiMediaManager/
├── backend/
│   ├── app.py                  ← Flask entry point
│   ├── config.py               ← All settings (loaded from .env)
│   ├── requirements.txt
│   ├── .env.example            ← Copy to .env and fill in keys
│   ├── scraper/
│   │   ├── __init__.py         ← Unified scraper orchestrator
│   │   ├── youtube_scraper.py  ← YouTube API + Playwright fallback
│   │   ├── reddit_scraper.py   ← PRAW + JSON API fallback
│   │   └── news_scraper.py     ← NewsAPI + Google RSS fallback
│   ├── ai/
│   │   ├── trend_scorer.py     ← ML scoring engine (TF-IDF + signals)
│   │   ├── content_generator.py← OpenAI GPT-4o-mini + Ollama + template
│   │   └── video_planner.py    ← Script → frames → MP4 pipeline
│   ├── models/
│   │   └── trend.py            ← All dataclasses
│   ├── routes/
│   │   ├── trends.py           ← GET /trends
│   │   ├── ideas.py            ← GET /ideas
│   │   ├── generate.py         ← POST /generate-script, /generate-video
│   │   └── history.py          ← GET /history/*, DELETE /history/clear
│   └── utils/
│       ├── logger.py           ← Colour-coded logging
│       ├── cache.py            ← Disk cache with TTL
│       ├── helpers.py          ← Utility functions
│       └── database.py         ← TinyDB persistence
└── android_app/
    └── app/src/main/
        ├── AndroidManifest.xml
        ├── java/com/aimediamanager/
        │   ├── network/        ← Retrofit ApiClient + ApiService
        │   ├── models/         ← Response POJOs
        │   ├── ui/             ← All Activities + RecyclerView Adapters
        │   └── utils/          ← Prefs, UiUtils
        └── res/                ← Layouts, colors, themes, drawables
```

---

## Step 1 — Python Backend Setup

### 1.1 Create virtual environment

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate

# Linux / Mac
source venv/bin/activate
```

### 1.2 Install dependencies

```bash
pip install -r requirements.txt
playwright install chromium       # One-time browser download (~150MB)
```

### 1.3 Configure API keys

```bash
cp .env.example .env
```

Open `.env` and fill in:

| Key | Where to get | Free tier |
|-----|-------------|-----------|
| `OPENAI_API_KEY` | platform.openai.com | Pay-per-use (~$0.01/request) |
| `YOUTUBE_API_KEY` | console.cloud.google.com → YouTube Data API v3 | 10,000 units/day free |
| `REDDIT_CLIENT_ID/SECRET` | reddit.com/prefs/apps → "Script" app | Unlimited free |
| `NEWS_API_KEY` | newsapi.org | 100 req/day free |

> **All keys are optional.** Without them the app uses:
> - YouTube: Playwright scrape fallback
> - Reddit: Public JSON API (no auth needed)
> - News: Google News RSS (no auth needed)
> - AI Generation: Template-based fallback

### 1.4 Start the server

```bash
python app.py
```

You will see:
```
══════════════════════════════════════════════════════════════
   🚀  AI MEDIA MANAGER — BACKEND SERVER  v2.0
══════════════════════════════════════════════════════════════
   Local  → http://127.0.0.1:5000
   LAN    → http://192.168.1.42:5000  ← paste this in Android app
══════════════════════════════════════════════════════════════
```

---

## Step 2 — API Testing (cURL / Postman)

### Health check
```bash
curl http://localhost:5000/health
```

### Get all trending content
```bash
curl "http://localhost:5000/trends?limit=20&source=all"
```

### Get ideas for a specific topic
```bash
curl "http://localhost:5000/ideas?topic=fitness&limit=25"
```

### Generate full content package
```bash
curl -X POST http://localhost:5000/generate-script \
  -H "Content-Type: application/json" \
  -d '{"topic": "fitness", "idea": "5 morning habits that 10x productivity"}'
```

Expected response:
```json
{
  "success": true,
  "data": {
    "hook": "Nobody talks about morning routines like this...",
    "script": "Okay so fitness. Here's what nobody tells you...",
    "hashtags": ["#fitness", "#viral", "#morningroutine", "#fyp", "..."],
    "taglines": ["The fitness truth nobody tells you", "..."],
    "cta": "Follow for daily content tips 🚀",
    "format": "Reel / Short",
    "duration": "30s",
    "outline": [
      {"second": "0-5", "action": "Hook"},
      {"second": "5-20", "action": "Main tips"},
      {"second": "20-28", "action": "Demo"},
      {"second": "28-30", "action": "CTA"}
    ]
  }
}
```

### Start video generation
```bash
curl -X POST http://localhost:5000/generate-video \
  -H "Content-Type: application/json" \
  -d '{"topic":"fitness","script":"Okay so fitness. Here is what works..."}'
```
Returns: `{"data": {"job_id": "a1b2c3d4", "status": "queued"}}`

### Poll video status
```bash
curl http://localhost:5000/video-status/a1b2c3d4
```

### Download video (when status = done)
```
http://localhost:5000/video-download/a1b2c3d4
```

### Search history
```bash
curl http://localhost:5000/history/searches?limit=10
```

### Clear cache
```bash
curl -X DELETE http://localhost:5000/history/clear
```

---

## Step 3 — Android App Setup

### 3.1 Open in Android Studio

1. Open **Android Studio Hedgehog** or newer
2. File → Open → select `android_app/` folder
3. Wait for Gradle sync to complete (~2 min first time)

### 3.2 Set server IP

Open `SettingsActivity` in the app:
- Tap ⚙️ Settings on the home screen
- Enter your **PC's LAN IP** (e.g. `192.168.1.42`)
- Enter port `5000`
- Tap **Save**, then **Ping** to verify

Or hardcode for testing — open `utils/Prefs.java`:
```java
public String getServerIp() { return sp.getString(KEY_IP, "192.168.1.42"); }
```

### 3.3 Build & install

- Connect Android phone via USB with USB debugging enabled, or start an emulator
- Click **▶ Run** in Android Studio

> ⚠️ Your phone and PC must be on the **same Wi-Fi network**

---

## Step 4 — Optional: Local AI with Ollama

For **free, offline AI generation** (no OpenAI key needed):

```bash
# Download from https://ollama.com
ollama pull mistral          # ~4GB, one-time download
ollama serve                 # starts on port 11434
```

The backend auto-detects Ollama and uses it as a fallback when OpenAI is unavailable.

---

## Common Errors & Fixes

| Error | Cause | Fix |
|-------|-------|-----|
| `🔴 Cannot reach server` | Wrong IP or server not running | Check `python app.py` is running; verify IP in Settings |
| `ModuleNotFoundError: flask_cors` | Deps not installed | Run `pip install -r requirements.txt` |
| `playwright._impl._errors.Error` | Playwright browsers missing | Run `playwright install chromium` |
| `openai.AuthenticationError` | Bad API key | Check `.env` file has correct `OPENAI_API_KEY` |
| `CLEARTEXT communication not permitted` | Android blocks HTTP | `android:usesCleartextTraffic="true"` is already set in Manifest |
| `Connection refused` on emulator | Emulator uses different localhost | Use `10.0.2.2` as server IP when using Android emulator |
| `gTTS connection error` | No internet for TTS | TTS requires internet; video frames still generated |
| `TinyDB locked` | Concurrent writes | Restart server; TinyDB is single-process only |
| `videopy/ffmpeg error` | FFmpeg not found | Run: `pip install imageio[ffmpeg]` or install FFmpeg system-wide |

---

## Viva Questions — Expected Answers

**Q: What is the trend scoring algorithm?**
A: Multi-signal weighted scoring: engagement signals (40%), title virality NLP (30%), recency half-life (10%), source authority (10%), TF-IDF cosine similarity with topic (10%).

**Q: How does it work without API keys?**
A: YouTube falls back to Playwright scraping; Reddit uses public JSON API; News uses Google News RSS; AI generation uses template patterns — all features remain functional.

**Q: How is offline caching implemented?**
A: Two-layer: fast in-memory DiskCache (TTL-based) + persistent TinyDB JSON snapshots for network-off fallback.

**Q: What makes this production-grade?**
A: Modular architecture, background scheduler for cache refresh, error-boundary fallbacks at every layer, structured JSON API, async video generation with job polling, ColourLog + rotating file logs, CORS-enabled.

---

## Architecture Diagram

```
Android App
    │
    │  Retrofit (HTTP/JSON)
    ▼
Flask REST API (app.py)
    │
    ├── /trends      → Scraper (YouTube + Reddit + News) → Scorer → JSON
    ├── /ideas       → Scraper (topic-filtered)          → Scorer → JSON
    ├── /generate-*  → Scraper context → GPT-4o-mini/Ollama/Template → JSON
    └── /video-*     → Script → PIL frames → gTTS audio → MoviePy MP4
         │
         ├── DiskCache (TTL: 30min trends, 60min ideas)
         ├── TinyDB (persistent history + offline snapshots)
         └── APScheduler (background 30-min trend refresh)
```

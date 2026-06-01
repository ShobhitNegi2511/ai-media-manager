# 🎬 AI Media Manager

An AI-powered tool that finds trending content, generates viral scripts, and produces animated short-form videos — fully automated.

Built for **YouTube Shorts**, **Instagram Reels**, and **TikTok**.

---

## ✨ What it does

1. **Scrapes trending content** from Reddit, YouTube, and News in real time
2. **Scores and ranks trends** using engagement, virality signals, and cross-source clustering (if the same topic trends on 2+ platforms it gets boosted)
3. **Generates a full content package** using AI — hook, script, hashtags, taglines, CTA, and a scene-by-scene video plan
4. **Renders an animated stickman video** — each scene has a different pose (walk, jump, celebrate, explain...) and emotion (happy, surprised, serious...) that acts out the content
5. **Serves the video to your phone** over local WiFi with streaming support

---

## 🖥️ Preview

```
Trending on Reddit + YouTube + News
         ↓
   AI generates script + scene plan  (Gemini 2.0 Flash — free)
         ↓
   Stickman animation rendered per scene
         ↓
   gTTS narration audio per scene
         ↓
   MoviePy stitches → portrait MP4 (720×1280)
         ↓
   Streamed to your phone over WiFi
```

---

## 🆓 API Keys (mostly free)

| Service | Free Tier | Used For |
|---|---|---|
| [Google Gemini](https://aistudio.google.com/app/apikey) | 1,500 req/day | Primary AI (scripts + scene plans) |
| [OpenAI](https://platform.openai.com) | Paid (optional) | Fallback AI only |
| [Reddit](https://www.reddit.com/prefs/apps) | Free | Trending posts |
| [NewsAPI](https://newsapi.org) | 100 req/day free | Trending headlines |
| [YouTube Data v3](https://console.cloud.google.com) | 10,000 units/day | Trending videos |

> You can run the entire project for free using only Gemini + Reddit + NewsAPI + YouTube.

---

## 🚀 Setup

### 1. Clone the repo
```bash
git clone https://github.com/YOUR_USERNAME/ai-media-manager.git
cd ai-media-manager/backend
```

### 2. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 3. Install ffmpeg (required for mobile video streaming)
```bash
# Windows — run the included installer:
python install_ffmpeg.py

# macOS:
brew install ffmpeg

# Linux:
sudo apt install ffmpeg
```

### 4. Configure your API keys
```bash
cp .env.example .env
# Open .env and fill in your keys
```

### 5. Run the backend
```bash
python app.py
```

The server starts at `http://localhost:5000`. On your local network it's accessible at `http://YOUR_PC_IP:5000`.

---

## 📁 Project Structure

```
backend/
├── app.py                    # Flask app entry point
├── config.py                 # Settings loaded from .env
├── install_ffmpeg.py         # One-click ffmpeg installer (Windows)
│
├── scraper/
│   ├── reddit_scraper.py     # Reddit trending (PRAW + JSON fallback)
│   ├── youtube_scraper.py    # YouTube trending via Data API
│   └── news_scraper.py       # News headlines via NewsAPI
│
├── ai/
│   ├── trend_scorer.py       # Multi-signal scoring + cross-source clustering
│   ├── content_generator.py  # Gemini → OpenAI → Ollama → template chain
│   └── video_planner.py      # Stickman renderer + audio + video stitcher
│
├── routes/
│   ├── trends.py             # GET /trends
│   ├── ideas.py              # GET /ideas
│   ├── generate.py           # POST /generate-script  POST /generate-video
│   └── history.py            # GET /history
│
├── models/trend.py           # Typed data models
├── utils/                    # Logger, cache, database, helpers
│
├── .env.example              # Template — copy to .env and fill in keys
└── requirements.txt
```

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/trends` | Live trending items scored and ranked |
| `GET` | `/ideas` | Content ideas generated from trends |
| `POST` | `/generate-script` | Full AI content package for a topic |
| `POST` | `/generate-video` | Start async video generation job |
| `GET` | `/video-status/<id>` | Poll job status + progress % |
| `GET` | `/video/<id>.mp4` | Stream video (Range request support) |
| `GET` | `/video-download/<id>` | Download video to device |
| `GET` | `/history` | Previously generated content |

---

## 🎭 Stickman Poses

The video renderer draws 10 distinct poses based on the AI's scene plan:

| Pose | When used |
|---|---|
| `walk` | Journey, introduction, transition |
| `talk` | Explaining a point |
| `point` | Revealing a tip or secret |
| `jump` | Excitement, big reveal |
| `think` | Problem, confusion, question |
| `celebrate` | Success, result, win |
| `run` | Urgency, before/after |
| `fall` | Mistake, failure, warning |
| `present` | Showing a product or result |
| `explain` | Whiteboard-style breakdown |

---

## ⚙️ Tech Stack

- **Backend:** Python, Flask
- **AI:** Google Gemini 2.0 Flash, OpenAI GPT-4o-mini (fallback)
- **Video:** Pillow (frames), gTTS (audio), MoviePy (stitching), ffmpeg (faststart)
- **Scraping:** PRAW, YouTube Data API, NewsAPI
- **ML:** scikit-learn TF-IDF for trend clustering
- **Storage:** TinyDB, diskcache

---

## 🔒 Security Notes

- **Never commit your `.env` file** — it's in `.gitignore`
- The `.env.example` file shows which keys are needed without exposing real values
- The backend is designed for local network use — add authentication before exposing it to the public internet

---

## 📄 License

MIT License — use it, modify it, build on it.

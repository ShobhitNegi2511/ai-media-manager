
import json
import re
import random
import requests as _req
from openai import OpenAI
from utils.logger import get_logger
from utils.cache import cache_result
from models.trend import GeneratedContent
from config import config

log = get_logger("generator")

GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-2.0-flash:generateContent"
)

_openai_client: OpenAI | None = None

# ── AI callers ────────────────────────────────────────────────────────────────

def _ask_gemini(system: str, user: str) -> str | None:
    key = config.GEMINI_API_KEY
    if not key or key.startswith("your-"):
        return None
    try:
        resp = _req.post(
            f"{GEMINI_URL}?key={key}",
            json={
                "system_instruction": {"parts": [{"text": system}]},
                "contents": [{"parts": [{"text": user}]}],
                "generationConfig": {
                    "temperature": 0.9,
                    "maxOutputTokens": 2000,
                    "responseMimeType": "application/json",
                },
            },
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception as e:
        log.warning("Gemini call failed: %s", e)
        return None


def _get_openai() -> OpenAI | None:
    global _openai_client
    if _openai_client:
        return _openai_client
    if not config.OPENAI_API_KEY or config.OPENAI_API_KEY.startswith("sk-your"):
        return None
    try:
        _openai_client = OpenAI(api_key=config.OPENAI_API_KEY)
        return _openai_client
    except Exception as e:
        log.error("OpenAI init failed: %s", e)
        return None


def _ask_openai(system: str, user: str) -> str | None:
    client = _get_openai()
    if not client:
        return None
    try:
        resp = client.chat.completions.create(
            model       = "gpt-4o-mini",
            messages    = [{"role": "system", "content": system},
                           {"role": "user",   "content": user}],
            max_tokens  = 2000,
            temperature = 0.9,
            response_format={"type": "json_object"},
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        log.error("OpenAI call failed: %s", e)
        return None


def _ask_ollama(prompt: str) -> str | None:
    try:
        resp = _req.post(
            "http://localhost:11434/api/generate",
            json={"model": "mistral", "prompt": prompt, "stream": False},
            timeout=30,
        )
        if resp.status_code == 200:
            return resp.json().get("response", "").strip()
    except Exception as e:
        log.warning("Ollama unavailable: %s", e)
    return None


# ── Prompt ────────────────────────────────────────────────────────────────────

def _make_prompt(topic: str, idea: str, top_titles: list[str]) -> tuple[str, str]:
    titles_ctx = "\n".join(f"- {t}" for t in top_titles[:15])
    system = (
        "You are a viral content strategist AND animated video director for "
        "YouTube Shorts, Instagram Reels, and TikTok. You write punchy scripts "
        "AND plan stickman animation scenes that visually act out each idea. "
        "Stickman animations work best when the character does clear physical actions "
        "that mirror the narration (e.g., walking = journey, jumping = excitement, "
        "thinking = confusion, pointing = revealing a secret, celebrating = success)."
    )
    user = f"""
Topic: {topic}
Content idea: {idea}

Trending titles in this niche right now:
{titles_ctx}

Create a complete viral content + animated video script package.
Respond ONLY with a single valid JSON object — no markdown, no extra text.

{{
  "hook": "<opening line, max 12 words, spoken aloud>",
  "script": "<full ~75 word narration script for the whole video>",
  "hashtags": {{
    "broad": ["<3 broad tags with #>"],
    "mid":   ["<4 mid-tier tags with #>"],
    "niche": ["<3 niche tags with #>"]
  }},
  "taglines": [
    {{"text": "<tagline>", "hook_type": "curiosity_gap"}},
    {{"text": "<tagline>", "hook_type": "fear_of_loss"}},
    {{"text": "<tagline>", "hook_type": "social_proof"}},
    {{"text": "<tagline>", "hook_type": "value_promise"}}
  ],
  "cta": "<call to action>",
  "format": "<Reel|Short|TikTok>",
  "duration": "<30s|60s>",
  "outline": [
    {{
      "second": "0-4",
      "action": "<narration spoken here — the hook>",
      "action_type": "walk",
      "caption": "<3-5 word bold overlay>",
      "emotion": "excited"
    }},
    {{
      "second": "4-12",
      "action": "<narration — introduce the problem or pain point>",
      "action_type": "think",
      "caption": "<bold overlay>",
      "emotion": "serious"
    }},
    {{
      "second": "12-20",
      "action": "<narration — reveal the tip or solution>",
      "action_type": "point",
      "caption": "<bold overlay>",
      "emotion": "surprised"
    }},
    {{
      "second": "20-27",
      "action": "<narration — proof or result>",
      "action_type": "celebrate",
      "caption": "<bold overlay>",
      "emotion": "happy"
    }},
    {{
      "second": "27-30",
      "action": "<narration — CTA>",
      "action_type": "present",
      "caption": "Follow For More",
      "emotion": "happy"
    }}
  ]
}}

action_type must be one of: walk, talk, point, jump, think, celebrate, run, fall, present, explain
emotion must be one of: happy, surprised, serious, excited, sad
"""
    return system, user



@cache_result(ttl=config.CACHE_TTL_IDEAS, key_prefix="gen_v3")
def generate_full_content(topic: str, idea: str, top_titles: list[str]) -> GeneratedContent:
    system, user = _make_prompt(topic, idea, top_titles)
    raw, ai_used = None, "template"

    raw = _ask_gemini(system, user)
    if raw:
        ai_used = "gemini-2.0-flash"
        log.info("generator: Gemini 2.0 Flash ✓")
    else:
        log.info("generator: Gemini unavailable → trying OpenAI")
        raw = _ask_openai(system, user)
        if raw:
            ai_used = "gpt-4o-mini"
            log.info("generator: OpenAI GPT-4o-mini ✓")
        else:
            log.info("generator: OpenAI unavailable → trying Ollama")
            raw = _ask_ollama(f"{system}\n\n{user}")
            if raw:
                ai_used = "ollama"
                log.info("generator: Ollama ✓")

    if raw is None:
        log.info("generator: All AI unavailable → template fallback")
        return _template_fallback(topic, idea)

    content = _parse(raw, topic, idea)
    log.info("generator: Content ready via %s", ai_used)
    return content



VALID_ACTIONS  = {"walk","talk","point","jump","think","celebrate","run","fall","present","explain"}
VALID_EMOTIONS = {"happy","surprised","serious","excited","sad"}


def _parse(raw: str, topic: str, idea: str) -> GeneratedContent:
    try:
        raw = re.sub(r"```json|```", "", raw).strip()
        data = json.loads(raw)
        ht   = data.get("hashtags", {})
        tags = ht.get("broad", []) + ht.get("mid", []) + ht.get("niche", [])

        outline = data.get("outline", [])
        for seg in outline:
            if seg.get("action_type") not in VALID_ACTIONS:
                seg["action_type"] = "talk"
            if seg.get("emotion") not in VALID_EMOTIONS:
                seg["emotion"] = "happy"

        return GeneratedContent(
            topic    = topic,
            idea     = idea,
            hook     = data.get("hook", ""),
            script   = data.get("script", ""),
            hashtags = tags,
            taglines = [t.get("text", "") for t in data.get("taglines", [])],
            cta      = data.get("cta", ""),
            format   = data.get("format", "Reel"),
            duration = data.get("duration", "30s"),
            outline  = outline,
        )
    except Exception as e:
        log.error("Parse failed: %s  raw[:200]=%s", e, raw[:200])
        return _template_fallback(topic, idea)


# ── Template fallback ─────────────────────────────────────────────────────────

_HOOKS = [
    "Nobody talks about {topic} like this.",
    "If you're into {topic}, you NEED this.",
    "This {topic} secret changed everything.",
    "3 things about {topic} — pay attention.",
    "Stop scrolling — this {topic} tip is for you.",
]
_SCRIPTS = [
    ("Here's what most people get wrong about {topic}. They focus on the wrong things. "
     "{idea}. Try this for 7 days. Drop a comment if you want part 2."),
    ("Real talk about {topic}. I spent months on this so you don't have to. "
     "The secret is {idea}. Simple, fast, works. Follow for more."),
]
_SCENE_PLANS = [
    [("walk","excited"), ("think","serious"), ("point","surprised"),
     ("celebrate","happy"), ("present","happy")],
    [("run","excited"), ("fall","sad"), ("explain","serious"),
     ("jump","happy"), ("present","happy")],
]


def _template_fallback(topic: str, idea: str) -> GeneratedContent:
    hook   = random.choice(_HOOKS).format(topic=topic)
    script = random.choice(_SCRIPTS).format(topic=topic, idea=idea)
    tags   = ["#viral","#trending","#foryou","#fyp","#reels","#shorts",
              "#tips","#howto","#motivation","#contentcreator",
              f"#{topic.replace(' ','')}",
              f"#{(idea.split()[0] if idea.split() else 'content').lower()}"]
    plan   = random.choice(_SCENE_PLANS)
    seconds = ["0-4","4-12","12-20","20-27","27-30"]
    actions = [hook, f"The problem with {topic}...", f"Here's the fix: {idea}",
               "Results speak for themselves.", "Follow for daily tips!"]
    captions = ["Watch This!", "The Problem", "The Fix", "It Works!", "Follow Now"]
    outline = [
        {"second": seconds[i], "action": actions[i],
         "action_type": plan[i][0], "emotion": plan[i][1],
         "caption": captions[i]}
        for i in range(5)
    ]
    return GeneratedContent(
        topic=topic, idea=idea, hook=hook, script=script,
        hashtags=tags[:12], taglines=[
            f"The {topic} truth nobody tells you",
            f"How {idea[:40]} changed everything",
            f"Stop making this {topic} mistake",
            f"The ultimate {topic} strategy",
        ],
        cta="Follow for daily content tips 🚀",
        format="Reel / Short", duration="30s", outline=outline,
    )

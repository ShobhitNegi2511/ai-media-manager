"""
ai/video_planner.py — Stickman animated video generator
Pipeline:
  1. AI outline → list of scenes with action_type + caption + emotion
  2. Each scene: draw animated stickman frame(s) with PIL
     - 8 distinct stickman poses: walk/talk/point/jump/think/celebrate/run/present
     - Emotion face: happy / surprised / serious / excited / sad
     - Clean white background, thick black lines
     - Bold caption overlay (bottom third)
     - Topic header (top)
     - Progress dots
  3. gTTS narration per scene
  4. MoviePy stitch → portrait MP4 (720×1280, 30fps)
"""
import os
import re
import math
import threading
import textwrap
from PIL import Image, ImageDraw, ImageFont
from gtts import gTTS

try:
    from moviepy import ImageClip, AudioFileClip, concatenate_videoclips
except ImportError:
    from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

from models.trend import VideoFrame, VideoJob
from utils.logger import get_logger
from config import config

log = get_logger("video")

os.makedirs(config.VIDEO_OUTPUT_DIR, exist_ok=True)
_FRAMES_DIR = os.path.join(config.VIDEO_OUTPUT_DIR, "frames")
_AUDIO_DIR  = os.path.join(config.VIDEO_OUTPUT_DIR, "audio")
for _d in [_FRAMES_DIR, _AUDIO_DIR]:
    os.makedirs(_d, exist_ok=True)

W, H = config.VIDEO_FRAME_SIZE   # 720 × 1280 portrait

# ── Colour palette ────────────────────────────────────────────────────────────
BG          = (255, 255, 255)
STICK_COLOR = (20,  20,  20)
ACCENT      = (220, 50,  50)
CAPTION_BG  = (20,  20,  20)
CAPTION_FG  = (255, 255, 255)
HEADER_BG   = (30,  30,  30)
HEADER_FG   = (255, 255, 255)
DOT_ACTIVE  = (220, 50,  50)
DOT_IDLE    = (200, 200, 200)

LINE_W      = 7    # stickman line thickness
HEAD_R      = 48   # head radius

_jobs: dict[str, VideoJob] = {}
_jobs_lock = threading.Lock()


# ── Public API ────────────────────────────────────────────────────────────────

def start_video_job(job_id: str, topic: str, idea: str,
                    script: str, outline: list[dict]) -> VideoJob:
    job = VideoJob(job_id=job_id, topic=topic, idea=idea, status="queued")
    with _jobs_lock:
        _jobs[job_id] = job
    threading.Thread(
        target=_run_pipeline,
        args=(job_id, topic, script, outline),
        daemon=True,
    ).start()
    return job


def get_job(job_id: str) -> VideoJob | None:
    with _jobs_lock:
        return _jobs.get(job_id)


def list_jobs() -> list[dict]:
    with _jobs_lock:
        return [j.to_dict() for j in _jobs.values()]


# ── Pipeline ──────────────────────────────────────────────────────────────────

def _update_job(job_id: str, **kw):
    with _jobs_lock:
        job = _jobs.get(job_id)
        if job:
            for k, v in kw.items():
                setattr(job, k, v)


def _run_pipeline(job_id: str, topic: str, script: str, outline: list[dict]):
    try:
        _update_job(job_id, status="generating_frames", progress=5)
        frames = _outline_to_frames(topic, script, outline)
        _update_job(job_id, progress=15)

        img_paths, aud_paths = [], []
        total = len(frames)

        for i, frame in enumerate(frames):
            img_paths.append(_render_scene(frame, i, total, topic))
            aud_paths.append(_make_audio(frame.body, i))
            _update_job(job_id, progress=15 + int(65 * (i + 1) / total))

        _update_job(job_id, status="building_video", progress=82)
        out = _stitch(job_id, img_paths, aud_paths)
        _update_job(job_id, status="done", progress=100, video_path=out)
        log.info("Video job %s complete: %s", job_id, out)

    except Exception as e:
        log.error("Video job %s failed: %s", job_id, e, exc_info=True)
        _update_job(job_id, status="error", error=str(e))


# ── Outline → frames ──────────────────────────────────────────────────────────

def _outline_to_frames(topic: str, script: str, outline: list[dict]) -> list[VideoFrame]:
    frames = []

    # Intro frame
    frames.append(VideoFrame(
        index=0, title=topic.upper(), body="Watch till the end ⬇️",
        duration_s=2.5,
        extra={"action_type": "walk", "caption": topic[:30].upper(), "emotion": "excited"},
    ))

    if outline:
        for i, seg in enumerate(outline):
            body      = seg.get("action", "")
            dur       = max(3.5, len(body) / 13)
            frames.append(VideoFrame(
                index=i + 1, title=seg.get("caption", ""), body=body,
                duration_s=dur,
                extra={
                    "action_type": seg.get("action_type", "talk"),
                    "caption":     seg.get("caption", ""),
                    "emotion":     seg.get("emotion", "happy"),
                },
            ))
    else:
        sents = [s.strip() for s in re.split(r'(?<=[.!?])\s+', script) if s.strip()]
        actions = ["talk","think","point","celebrate","present"]
        for i, s in enumerate(sents):
            frames.append(VideoFrame(
                index=i + 1, title=f"Tip {i+1}" if i else "Hook", body=s,
                duration_s=max(3.5, len(s) / 13),
                extra={"action_type": actions[i % len(actions)],
                       "caption": s[:30], "emotion": "happy"},
            ))

    # Outro
    frames.append(VideoFrame(
        index=999, title="Follow for more!", body="Like • Share • Subscribe",
        duration_s=2.5,
        extra={"action_type": "celebrate", "caption": "Follow Now 🔥", "emotion": "happy"},
    ))
    return frames


# ── Scene renderer ────────────────────────────────────────────────────────────

def _render_scene(frame: VideoFrame, seq: int, total: int, topic: str) -> str:
    img  = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # ── Header bar ───────────────────────────────────────────────────────────
    draw.rectangle([(0, 0), (W, 90)], fill=HEADER_BG)
    _draw_text_centered(draw, topic[:40].upper(), 45, _font(30), HEADER_FG, W)

    # ── Progress dots ────────────────────────────────────────────────────────
    _draw_progress(draw, seq, total)

    # ── Stickman scene (centre of frame) ─────────────────────────────────────
    extra       = frame.extra or {}
    action_type = extra.get("action_type", "talk")
    emotion     = extra.get("emotion", "happy")
    _draw_stickman(draw, action_type, emotion)

    # ── Caption band (lower third) ────────────────────────────────────────────
    caption = extra.get("caption", frame.title or "")
    _draw_caption_band(draw, caption)

    # ── Narration subtitle (above caption) ────────────────────────────────────
    _draw_subtitle(draw, frame.body)

    path = os.path.join(_FRAMES_DIR, f"frame_{seq:03d}.png")
    img.save(path)
    return path


# ── Stickman drawings ─────────────────────────────────────────────────────────
# Each pose function receives (draw, cx, cy) — the stickman centre top.

def _draw_stickman(draw: ImageDraw.Draw, action: str, emotion: str):
    """Dispatch to pose-specific drawer."""
    # Stickman occupies roughly the middle 60% of the frame height
    cx = W // 2
    cy = int(H * 0.28)   # head centre Y

    poses = {
        "walk":      _pose_walk,
        "talk":      _pose_talk,
        "point":     _pose_point,
        "jump":      _pose_jump,
        "think":     _pose_think,
        "celebrate": _pose_celebrate,
        "run":       _pose_run,
        "fall":      _pose_fall,
        "present":   _pose_present,
        "explain":   _pose_explain,
    }
    draw_fn = poses.get(action, _pose_talk)
    draw_fn(draw, cx, cy)
    _draw_face(draw, cx, cy, emotion)


def _head(draw, cx, cy):
    draw.ellipse([cx-HEAD_R, cy-HEAD_R, cx+HEAD_R, cy+HEAD_R],
                 outline=STICK_COLOR, width=LINE_W)

def _draw_face(draw, cx, cy, emotion):
    """Draw simple face expression inside head circle."""
    ey = cy - 12   # eye y
    ew = 10        # eye half-width
    # eyes
    for ex in [cx - 18, cx + 18]:
        if emotion == "surprised":
            draw.ellipse([ex-6, ey-6, ex+6, ey+6], outline=STICK_COLOR, width=3)
        else:
            draw.line([ex-ew//2, ey, ex+ew//2, ey], fill=STICK_COLOR, width=4)

    # mouth
    my = cy + 18
    if emotion in ("happy", "excited"):
        draw.arc([cx-16, my-10, cx+16, my+10], start=0, end=180, fill=STICK_COLOR, width=4)
    elif emotion == "sad":
        draw.arc([cx-16, my-10, cx+16, my+10], start=180, end=360, fill=STICK_COLOR, width=4)
    elif emotion == "surprised":
        draw.ellipse([cx-10, my-10, cx+10, my+10], outline=STICK_COLOR, width=3)
    elif emotion == "serious":
        draw.line([cx-14, my, cx+14, my], fill=STICK_COLOR, width=4)
    else:  # neutral
        draw.arc([cx-12, my-6, cx+12, my+6], start=0, end=180, fill=STICK_COLOR, width=3)


def _pose_talk(draw, cx, cy):
    _head(draw, cx, cy)
    neck_y = cy + HEAD_R
    hip_y  = neck_y + 190
    # body
    draw.line([cx, neck_y, cx, hip_y], fill=STICK_COLOR, width=LINE_W)
    # arms — one raised slightly
    arm_y = neck_y + 70
    draw.line([cx, arm_y, cx - 90, arm_y + 30], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx, arm_y, cx + 90, arm_y - 20], fill=STICK_COLOR, width=LINE_W)
    # legs straight
    draw.line([cx, hip_y, cx - 70, hip_y + 160], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx, hip_y, cx + 70, hip_y + 160], fill=STICK_COLOR, width=LINE_W)


def _pose_walk(draw, cx, cy):
    _head(draw, cx, cy)
    neck_y = cy + HEAD_R
    hip_y  = neck_y + 190
    draw.line([cx, neck_y, cx, hip_y], fill=STICK_COLOR, width=LINE_W)
    # arms swinging
    arm_y = neck_y + 70
    draw.line([cx, arm_y, cx - 100, arm_y - 40], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx, arm_y, cx + 100, arm_y + 40], fill=STICK_COLOR, width=LINE_W)
    # legs striding
    draw.line([cx, hip_y, cx - 80, hip_y + 130], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx - 80, hip_y + 130, cx - 60, hip_y + 200], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx, hip_y, cx + 80, hip_y + 150], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx + 80, hip_y + 150, cx + 100, hip_y + 80], fill=STICK_COLOR, width=LINE_W)


def _pose_point(draw, cx, cy):
    _head(draw, cx, cy)
    neck_y = cy + HEAD_R
    hip_y  = neck_y + 190
    draw.line([cx, neck_y, cx, hip_y], fill=STICK_COLOR, width=LINE_W)
    arm_y = neck_y + 60
    # one arm pointing right and slightly up
    draw.line([cx, arm_y, cx + 150, arm_y - 60], fill=STICK_COLOR, width=LINE_W)
    # finger dot
    draw.ellipse([cx + 145, arm_y - 65, cx + 165, arm_y - 45], fill=ACCENT)
    # other arm down
    draw.line([cx, arm_y, cx - 80, arm_y + 60], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx, hip_y, cx - 60, hip_y + 160], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx, hip_y, cx + 60, hip_y + 160], fill=STICK_COLOR, width=LINE_W)


def _pose_jump(draw, cx, cy):
    # body raised higher, legs spread mid-air
    cy2 = cy - 60
    _head(draw, cx, cy2)
    neck_y = cy2 + HEAD_R
    hip_y  = neck_y + 190
    draw.line([cx, neck_y, cx, hip_y], fill=STICK_COLOR, width=LINE_W)
    arm_y = neck_y + 60
    # arms up
    draw.line([cx, arm_y, cx - 110, arm_y - 90], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx, arm_y, cx + 110, arm_y - 90], fill=STICK_COLOR, width=LINE_W)
    # legs bent and spread
    draw.line([cx, hip_y, cx - 100, hip_y + 90], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx - 100, hip_y + 90, cx - 80, hip_y + 190], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx, hip_y, cx + 100, hip_y + 90], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx + 100, hip_y + 90, cx + 80, hip_y + 190], fill=STICK_COLOR, width=LINE_W)
    # motion lines
    for yoff in [40, 80, 120]:
        draw.line([cx - 30, hip_y + yoff + 80, cx + 30, hip_y + yoff + 80],
                  fill=(180, 180, 180), width=2)


def _pose_think(draw, cx, cy):
    _head(draw, cx, cy)
    neck_y = cy + HEAD_R
    hip_y  = neck_y + 190
    draw.line([cx, neck_y, cx, hip_y], fill=STICK_COLOR, width=LINE_W)
    arm_y = neck_y + 70
    # one arm raised to chin
    draw.line([cx, arm_y, cx + 70, arm_y - 50], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx + 70, arm_y - 50, cx + 50, cy + 10], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx, arm_y, cx - 80, arm_y + 40], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx, hip_y, cx - 60, hip_y + 160], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx, hip_y, cx + 60, hip_y + 160], fill=STICK_COLOR, width=LINE_W)
    # thought bubbles
    for r, ox, oy in [(10,60,-90),(16,90,-130),(22,115,-175)]:
        draw.ellipse([cx+ox-r, cy+oy-r, cx+ox+r, cy+oy+r],
                     outline=STICK_COLOR, width=3)


def _pose_celebrate(draw, cx, cy):
    cy2 = cy - 30
    _head(draw, cx, cy2)
    neck_y = cy2 + HEAD_R
    hip_y  = neck_y + 190
    draw.line([cx, neck_y, cx, hip_y], fill=STICK_COLOR, width=LINE_W)
    arm_y = neck_y + 50
    # both arms raised in V
    draw.line([cx, arm_y, cx - 130, arm_y - 110], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx, arm_y, cx + 130, arm_y - 110], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx, hip_y, cx - 70, hip_y + 150], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx, hip_y, cx + 70, hip_y + 150], fill=STICK_COLOR, width=LINE_W)
    # confetti dots
    import random as _r
    _r.seed(42)
    for _ in range(18):
        rx = cx + _r.randint(-200, 200)
        ry = cy2 - _r.randint(30, 220)
        col = _r.choice([(255,80,80),(80,180,80),(80,80,255),(255,200,0)])
        rr  = _r.randint(6, 14)
        draw.ellipse([rx-rr, ry-rr, rx+rr, ry+rr], fill=col)


def _pose_run(draw, cx, cy):
    _head(draw, cx, cy)
    neck_y = cy + HEAD_R
    hip_y  = neck_y + 190
    # body leaning forward
    lean = 30
    draw.line([cx, neck_y, cx + lean, hip_y], fill=STICK_COLOR, width=LINE_W)
    arm_y = neck_y + 70
    # arms pumping
    draw.line([cx, arm_y, cx - 110, arm_y - 50], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx + lean//2, arm_y + 40, cx + 110, arm_y + 10], fill=STICK_COLOR, width=LINE_W)
    # legs
    draw.line([cx+lean, hip_y, cx+lean-90, hip_y+110], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx+lean-90,hip_y+110,cx+lean-70,hip_y+200], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx+lean, hip_y, cx+lean+90, hip_y+100], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx+lean+90,hip_y+100,cx+lean+110,hip_y+30], fill=STICK_COLOR, width=LINE_W)
    # speed lines
    for yoff in [0, 60, 120]:
        draw.line([cx - 200, neck_y + yoff, cx - 120, neck_y + yoff],
                  fill=(200, 200, 200), width=3)


def _pose_fall(draw, cx, cy):
    # stickman tilted 45°, falling
    cy2 = cy + 100
    draw.ellipse([cx-HEAD_R, cy2-HEAD_R, cx+HEAD_R, cy2+HEAD_R],
                 outline=STICK_COLOR, width=LINE_W)
    _draw_face(draw, cx, cy2, "sad")
    # tilted body
    bx2, by2 = cx + 160, cy2 + 100
    draw.line([cx, cy2+HEAD_R, bx2, by2], fill=STICK_COLOR, width=LINE_W)
    arm_y = cy2 + HEAD_R + 60
    draw.line([cx+40, arm_y, cx+40 - 80, arm_y - 80], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx+40, arm_y, cx+40 + 80, arm_y + 80], fill=STICK_COLOR, width=LINE_W)
    draw.line([bx2, by2, bx2 - 80, by2 + 90], fill=STICK_COLOR, width=LINE_W)
    draw.line([bx2, by2, bx2 + 80, by2 - 60], fill=STICK_COLOR, width=LINE_W)
    # impact stars
    for angle in range(0, 360, 60):
        rad = math.radians(angle)
        ex  = int(cx + 250 + 40 * math.cos(rad))
        ey  = int(cy2 + 200 + 40 * math.sin(rad))
        draw.line([cx+250, cy2+200, ex, ey], fill=ACCENT, width=4)


def _pose_present(draw, cx, cy):
    """Stickman holding up a big display board."""
    _head(draw, cx, cy)
    neck_y = cy + HEAD_R
    hip_y  = neck_y + 190
    draw.line([cx, neck_y, cx, hip_y], fill=STICK_COLOR, width=LINE_W)
    arm_y = neck_y + 55
    # arms holding board
    bw, bh = 220, 150
    bx, by = cx - bw//2, arm_y - 30
    # board
    draw.rectangle([bx-5, by-5, bx+bw+5, by+bh+5], fill=(240,240,240), outline=STICK_COLOR, width=4)
    # star on board
    _draw_star(draw, bx + bw//2, by + bh//2, 50, ACCENT)
    # arms
    draw.line([cx, arm_y, bx, by + bh], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx, arm_y, bx+bw, by + bh], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx, hip_y, cx - 60, hip_y + 160], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx, hip_y, cx + 60, hip_y + 160], fill=STICK_COLOR, width=LINE_W)


def _pose_explain(draw, cx, cy):
    """Stickman beside a whiteboard with arrow."""
    # whiteboard
    wb_x, wb_y, wb_w, wb_h = cx + 80, cy - 80, 230, 200
    draw.rectangle([wb_x, wb_y, wb_x+wb_w, wb_y+wb_h], fill=(245,245,255), outline=STICK_COLOR, width=4)
    # arrow on board
    ax, ay = wb_x + 40, wb_y + 60
    draw.line([ax, ay+80, ax+150, ay+80], fill=ACCENT, width=5)
    draw.polygon([ax+140, ay+60, ax+170, ay+80, ax+140, ay+100], fill=ACCENT)
    draw.line([ax, ay, ax, ay+80], fill=(80,80,200), width=4)
    # stickman to the left
    _head(draw, cx - 100, cy)
    neck_y = cy + HEAD_R
    hip_y  = neck_y + 190
    draw.line([cx-100, neck_y, cx-100, hip_y], fill=STICK_COLOR, width=LINE_W)
    arm_y = neck_y + 70
    # one arm pointing at board
    draw.line([cx-100, arm_y, wb_x, arm_y - 20], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx-100, arm_y, cx-190, arm_y + 50], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx-100, hip_y, cx-160, hip_y+160], fill=STICK_COLOR, width=LINE_W)
    draw.line([cx-100, hip_y, cx-40,  hip_y+160], fill=STICK_COLOR, width=LINE_W)
    _draw_face(draw, cx-100, cy, "serious")


def _draw_star(draw, cx, cy, r, color):
    pts = []
    for i in range(5):
        a_out = math.radians(i * 72 - 90)
        a_in  = math.radians(i * 72 - 90 + 36)
        pts.append((cx + r * math.cos(a_out),       cy + r * math.sin(a_out)))
        pts.append((cx + r/2.5 * math.cos(a_in),    cy + r/2.5 * math.sin(a_in)))
    draw.polygon(pts, fill=color)


# ── UI elements ───────────────────────────────────────────────────────────────

def _draw_progress(draw, seq, total):
    """Row of dots near the top showing current scene."""
    dot_r   = 10
    spacing = 30
    n       = total
    start_x = W // 2 - (n * spacing) // 2
    y       = 108
    for i in range(n):
        col = DOT_ACTIVE if i == seq else DOT_IDLE
        x   = start_x + i * spacing
        draw.ellipse([x-dot_r, y-dot_r, x+dot_r, y+dot_r], fill=col)


def _draw_caption_band(draw, text: str):
    """Bold caption in the lower third on dark background."""
    if not text:
        return
    band_h = 120
    band_y = H - 300
    draw.rectangle([(0, band_y), (W, band_y + band_h)], fill=CAPTION_BG)
    _draw_text_centered(draw, text[:40].upper(), band_y + band_h // 2, _font(46), CAPTION_FG, W)


def _draw_subtitle(draw, text: str):
    """Smaller narration text above the caption band."""
    if not text:
        return
    y_start = H - 480
    font    = _font(30)
    lines   = textwrap.wrap(text[:160], width=38)[:3]
    for li, line in enumerate(lines):
        bbox = draw.textbbox((0, 0), line, font=font)
        tw   = bbox[2] - bbox[0]
        x    = (W - tw) // 2
        # shadow
        draw.text((x + 2, y_start + li * 44 + 2), line, font=font, fill=(0, 0, 0, 120))
        draw.text((x, y_start + li * 44), line, font=font, fill=(30, 30, 30))


def _draw_text_centered(draw, text, cy, font, color, width):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw   = bbox[2] - bbox[0]
    th   = bbox[3] - bbox[1]
    draw.text(((width - tw) // 2, cy - th // 2), text, font=font, fill=color)


# ── Audio ─────────────────────────────────────────────────────────────────────

def _make_audio(text: str, idx: int) -> str:
    path = os.path.join(_AUDIO_DIR, f"audio_{idx:03d}.mp3")
    try:
        gTTS(text=text[:500], lang="en", slow=False).save(path)
    except Exception as e:
        log.warning("gTTS failed segment %d: %s — silence", idx, e)
        _silent_mp3(path)
    return path


def _silent_mp3(path: str):
    with open(path, "wb") as f:
        f.write(bytes([0xFF, 0xFB, 0x90, 0x00] * 400))


# ── Video stitch ──────────────────────────────────────────────────────────────

def _stitch(job_id: str, images: list[str], audios: list[str]) -> str:
    clips = []
    for img_path, aud_path in zip(images, audios):
        audio, dur = None, 5.0
        try:
            audio = AudioFileClip(aud_path)
            dur   = audio.duration + 0.4
        except Exception:
            pass

        try:
            clip = ImageClip(img_path).with_duration(dur)
            if audio:
                clip = clip.with_audio(audio)
        except AttributeError:
            clip = ImageClip(img_path).set_duration(dur)
            if audio:
                clip = clip.set_audio(audio)
        except Exception as e:
            log.warning("Clip build failed for %s: %s", img_path, e)
            try:
                clip = ImageClip(img_path).with_duration(dur)
            except AttributeError:
                clip = ImageClip(img_path).set_duration(dur)

        clips.append(clip)

    raw_out = os.path.join(config.VIDEO_OUTPUT_DIR, f"{job_id}_raw.mp4")
    out     = os.path.join(config.VIDEO_OUTPUT_DIR, f"{job_id}.mp4")

    concatenate_videoclips(clips, method="compose").write_videofile(
        raw_out, fps=30, logger=None, audio_codec="aac"
    )

    # Move moov atom to front so Android can stream without full download
    import subprocess, shutil
    # shutil.which misses ffmpeg on Windows if it was installed via winget/choco
    # without restarting the shell — check common locations as fallback
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        _win_paths = [
            r"C:fmpeginfmpeg.exe",
            r"C:\Program Filesfmpeginfmpeg.exe",
            r"C:\ProgramData\chocolateyinfmpeg.exe",
            os.path.expanduser(r"~\scoopppsfmpeg\currentinfmpeg.exe"),
        ]
        for _p in _win_paths:
            if os.path.exists(_p):
                ffmpeg = _p
                break
    if ffmpeg:
        result = subprocess.run(
            [ffmpeg, "-y", "-i", raw_out, "-c", "copy",
             "-movflags", "+faststart", out],
            capture_output=True,
        )
        if result.returncode == 0:
            os.remove(raw_out)
            log.info("faststart applied to %s", out)
        else:
            os.rename(raw_out, out)
            log.warning("ffmpeg faststart failed: %s", result.stderr.decode()[:200])
    else:
        os.rename(raw_out, out)
        log.warning("ffmpeg not found — video may buffer slowly on mobile.")

    return out


# ── Font helper ───────────────────────────────────────────────────────────────

def _font(size: int) -> ImageFont.FreeTypeFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()

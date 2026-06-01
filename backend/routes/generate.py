
import os
import re
import uuid
from flask import Blueprint, jsonify, request, send_file, Response, abort
from scraper import get_topic_content
from ai.trend_scorer import score_items
from ai.content_generator import generate_full_content
from ai.video_planner import start_video_job, get_job
from utils import database
from utils.helpers import utc_now_iso
from utils.logger import get_logger
from models.trend import APIResponse

log = get_logger("route.generate")
bp  = Blueprint("generate", __name__)



@bp.route("/generate-script", methods=["POST"])
def generate_script():
    body  = request.get_json(silent=True) or {}
    topic = body.get("topic", "").strip()
    idea  = body.get("idea", "").strip()

    if not topic or not idea:
        return jsonify(APIResponse(
            success=False, error="Both 'topic' and 'idea' are required"
        ).to_dict()), 400

    try:
        items      = get_topic_content(topic, limit_per_source=10)
        items      = score_items(items, topic=topic)
        top_titles = [i.title for i in items[:20]]
        content    = generate_full_content(topic, idea, top_titles)
        database.save_generated(topic, idea, content.to_dict())

        resp = APIResponse(
            success=True,
            data=content.to_dict(),
            meta={"generated_at": utc_now_iso(), "model": "gemini-2.0-flash"},
        )
        log.info("POST /generate-script topic='%s'", topic)
        return jsonify(resp.to_dict()), 200

    except Exception as e:
        log.error("/generate-script error: %s", e, exc_info=True)
        return jsonify(APIResponse(success=False, error=str(e)).to_dict()), 500



@bp.route("/generate-video", methods=["POST"])
def generate_video():
    body    = request.get_json(silent=True) or {}
    topic   = body.get("topic", "").strip()
    idea    = body.get("idea", topic).strip()
    script  = body.get("script", "").strip()
    outline = body.get("outline", [])

    if not topic or not script:
        return jsonify(APIResponse(
            success=False, error="Both 'topic' and 'script' are required"
        ).to_dict()), 400

    job_id = str(uuid.uuid4())[:8]
    job    = start_video_job(job_id, topic, idea, script, outline)
    log.info("POST /generate-video → job_id=%s topic='%s'", job_id, topic)
    return jsonify(APIResponse(
        success=True,
        data={"job_id": job_id, "status": "queued"},
        meta={"started_at": utc_now_iso()},
    ).to_dict()), 202



@bp.route("/video-status/<job_id>", methods=["GET"])
def video_status(job_id: str):
    job = get_job(job_id)
    if not job:
        return jsonify(APIResponse(success=False, error="Job not found").to_dict()), 404
    return jsonify(APIResponse(success=True, data=job.to_dict()).to_dict()), 200


# ── GET /video-stream/<job_id>  ── inline playback with Range support ─────────

@bp.route("/video-stream/<job_id>", methods=["GET"])
def video_stream(job_id: str):
    """
    Serves the MP4 with HTTP Range support so Android players can
    seek and buffer without downloading the whole file first.
    """
    job = _ready_job_or_abort(job_id)
    path = job.video_path

    file_size = os.path.getsize(path)
    range_header = request.headers.get("Range")

    if range_header:
        # Parse "bytes=start-end"
        match = re.search(r"bytes=(\d+)-(\d*)", range_header)
        if not match:
            abort(416)
        start = int(match.group(1))
        end   = int(match.group(2)) if match.group(2) else file_size - 1
        end   = min(end, file_size - 1)
        length = end - start + 1

        def generate_chunk():
            with open(path, "rb") as f:
                f.seek(start)
                remaining = length
                chunk_size = 64 * 1024  # 64 KB
                while remaining > 0:
                    data = f.read(min(chunk_size, remaining))
                    if not data:
                        break
                    remaining -= len(data)
                    yield data

        resp = Response(
            generate_chunk(),
            206,
            mimetype="video/mp4",
            direct_passthrough=True,
        )
        resp.headers["Content-Range"]  = f"bytes {start}-{end}/{file_size}"
        resp.headers["Accept-Ranges"]  = "bytes"
        resp.headers["Content-Length"] = str(length)
        resp.headers["Cache-Control"]  = "no-cache"
        return resp

  
    resp = send_file(
        path,
        mimetype      = "video/mp4",
        as_attachment = False,      # inline, not download
        conditional   = True,       # enables ETags + 304
    )
    resp.headers["Accept-Ranges"]  = "bytes"
    resp.headers["Content-Length"] = str(file_size)
    return resp



@bp.route("/video-download/<job_id>", methods=["GET"])
def video_download(job_id: str):
    """
    Forces the browser/app to save the file instead of playing it inline.
    """
    job = _ready_job_or_abort(job_id)
    return send_file(
        job.video_path,
        mimetype      = "video/mp4",
        as_attachment = True,
        download_name = f"{job_id}.mp4",
    )




def _ready_job_or_abort(job_id: str):
    job = get_job(job_id)
    if not job:
        abort(404, description="Job not found")
    if job.status != "done":
        abort(202, description=f"Video not ready — status: {job.status}")
    if not os.path.exists(job.video_path):
        abort(404, description="Video file missing on disk")
    return job



@bp.route("/video/<path:filename>", methods=["GET"])
def video_alias(filename: str):
    """
    Accepts /video/<job_id>.mp4  (or just /video/<job_id>)
    and serves it with full Range-request support for mobile playback.
    """
    job_id = filename.replace(".mp4", "").strip()
    return video_stream(job_id)

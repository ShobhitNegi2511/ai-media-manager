
from flask import Blueprint, jsonify, request
from utils import database
from utils.cache import cache_stats, invalidate_all
from utils.helpers import utc_now_iso
from utils.logger import get_logger
from models.trend import APIResponse

log = get_logger("route.history")
bp  = Blueprint("history", __name__)


@bp.route("/history/searches", methods=["GET"])
def search_history():
    limit = int(request.args.get("limit", 20))
    rows  = database.get_recent_searches(limit)
    return jsonify(APIResponse(
        success=True,
        data={"searches": rows},
        meta={"count": len(rows), "fetched_at": utc_now_iso()}
    ).to_dict()), 200


@bp.route("/history/generated", methods=["GET"])
def generated_history():
    topic = request.args.get("topic", "").strip()
    limit = int(request.args.get("limit", 50))
    if topic:
        rows = database.get_generated_for_topic(topic)
    else:
        rows = database.get_generated_history(limit)
    return jsonify(APIResponse(
        success=True,
        data={"history": rows},
        meta={"count": len(rows), "topic": topic or "all"}
    ).to_dict()), 200


@bp.route("/history/clear", methods=["DELETE"])
def clear_history():
    """Clears all in-memory cache (not TinyDB history)."""
    invalidate_all()
    return jsonify(APIResponse(
        success=True,
        data={"message": "Cache cleared"},
        meta={"cleared_at": utc_now_iso()}
    ).to_dict()), 200


@bp.route("/cache/stats", methods=["GET"])
def get_cache_stats():
    db_stats    = database.get_db_stats()
    disk_cache  = cache_stats()
    return jsonify(APIResponse(
        success=True,
        data={"database": db_stats, "disk_cache": disk_cache}
    ).to_dict()), 200

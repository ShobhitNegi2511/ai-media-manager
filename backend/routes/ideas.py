
from flask import Blueprint, jsonify, request
from scraper import get_topic_content
from ai.trend_scorer import score_items
from utils import database
from utils.helpers import utc_now_iso
from utils.logger import get_logger
from models.trend import APIResponse, ContentIdea

log = get_logger("route.ideas")
bp  = Blueprint("ideas", __name__)


@bp.route("/ideas", methods=["GET"])
def get_ideas():
    """
    GET /ideas?topic=fitness&limit=25
    """
    topic = request.args.get("topic", "").strip()
    limit = min(int(request.args.get("limit", 25)), 100)

    if not topic:
        return jsonify(APIResponse(success=False, error="topic parameter is required").to_dict()), 400

    try:
        items = get_topic_content(topic, limit_per_source=limit)
        items = score_items(items, topic=topic)

        database.add_search(topic, result_count=len(items))

        ideas = [
            ContentIdea(
                topic       = topic,
                title       = i.title,
                platform    = i.platform,
                trend_score = i.trend_score,
                source      = i.source,
            ).to_dict()
            for i in items[:limit]
        ]

        resp = APIResponse(
            success = True,
            data    = {"topic": topic, "ideas": ideas},
            meta    = {
                "count":      len(ideas),
                "sources":    list(set(i["source"] for i in ideas)),
                "fetched_at": utc_now_iso(),
            }
        )
        log.info("GET /ideas topic='%s' → %d ideas", topic, len(ideas))
        return jsonify(resp.to_dict()), 200

    except Exception as e:
        log.error("/ideas error: %s", e, exc_info=True)
        return jsonify(APIResponse(success=False, error=str(e)).to_dict()), 500

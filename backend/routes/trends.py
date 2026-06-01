
from flask import Blueprint, jsonify, request
from scraper import get_all_trends
from ai.trend_scorer import score_items
from utils import database
from utils.helpers import utc_now_iso
from utils.logger import get_logger
from models.trend import APIResponse

log = get_logger("route.trends")
bp  = Blueprint("trends", __name__)


@bp.route("/trends", methods=["GET"])
def get_trends():
    """
    GET /trends?limit=20&source=all
    Optional query params:
      limit  (int, default 20)
      source (youtube|reddit|news|all, default all)
    """
    limit  = min(int(request.args.get("limit", 20)), 100)
    source = request.args.get("source", "all").lower()

    try:
        items = get_all_trends(limit_per_source=limit)
        if source != "all":
            items = [i for i in items if i.source == source]
        items = score_items(items)

        # Save offline snapshot
        for src in set(i.source for i in items):
            src_items = [i.to_dict() for i in items if i.source == src]
            database.save_trends_snapshot(src, src_items)

        resp = APIResponse(
            success = True,
            data    = {"trends": [i.to_dict() for i in items[:limit]]},
            meta    = {
                "count":      len(items[:limit]),
                "sources":    list(set(i.source for i in items)),
                "fetched_at": utc_now_iso(),
            }
        )
        log.info("GET /trends → %d items (source=%s)", len(items[:limit]), source)
        return jsonify(resp.to_dict()), 200

    except Exception as e:
        log.error("/trends error: %s", e, exc_info=True)
        return jsonify(APIResponse(success=False, error=str(e)).to_dict()), 500

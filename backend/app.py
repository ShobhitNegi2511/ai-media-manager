
import os
import socket
import threading
from flask import Flask, jsonify
from flask_cors import CORS
from apscheduler.schedulers.background import BackgroundScheduler

from config import config
from utils.logger import get_logger
from routes.trends  import bp as trends_bp
from routes.ideas   import bp as ideas_bp
from routes.generate import bp as generate_bp
from routes.history  import bp as history_bp

log = get_logger("app")

for pkg in ["scraper", "ai", "utils", "models", "routes"]:
    init = os.path.join(os.path.dirname(__file__), pkg, "__init__.py")
    if not os.path.exists(init):
        open(init, "a").close()


def create_app() -> Flask:
    app = Flask(__name__)
    app.secret_key = config.SECRET_KEY


    CORS(app, resources={r"/*": {"origins": "*"}})

  
    app.register_blueprint(trends_bp)
    app.register_blueprint(ideas_bp)
    app.register_blueprint(generate_bp)
    app.register_blueprint(history_bp)


    @app.route("/health", methods=["GET"])
    def health():
        return jsonify({
            "status":  "ok",
            "version": "2.0.0",
            "name":    "AI Media Manager",
            "endpoints": [
                "GET  /health",
                "GET  /trends",
                "GET  /ideas?topic=",
                "POST /generate-script",
                "POST /generate-video",
                "GET  /video-status/<job_id>",
                "GET  /video-download/<job_id>",
                "GET  /history/searches",
                "GET  /history/generated",
                "DELETE /history/clear",
                "GET  /cache/stats",
            ]
        }), 200

    # ── Global error handlers ─────────────────────────────────────────────────
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"success": False, "error": "Endpoint not found"}), 404

    @app.errorhandler(405)
    def method_not_allowed(e):
        return jsonify({"success": False, "error": "Method not allowed"}), 405

    @app.errorhandler(500)
    def internal_error(e):
        return jsonify({"success": False, "error": "Internal server error"}), 500

    log.info("Flask app created — routes registered")
    return app


def _start_scheduler(app: Flask):
    """Refresh trend cache every 30 minutes in background."""
    scheduler = BackgroundScheduler()

    def _refresh():
        with app.app_context():
            try:
                from scraper import get_all_trends
                from ai.trend_scorer import score_items
                from utils.database import save_trends_snapshot
                items = get_all_trends(limit_per_source=20)
                score_items(items)
                for src in set(i.source for i in items):
                    save_trends_snapshot(src, [i.to_dict() for i in items if i.source == src])
                log.info("[Scheduler] Trend cache refreshed (%d items)", len(items))
            except Exception as e:
                log.error("[Scheduler] Refresh failed: %s", e)

    scheduler.add_job(_refresh, "interval", minutes=30, id="trend_refresh")
    scheduler.start()
    log.info("Background scheduler started — refresh every 30 min")


def _get_lan_ip() -> str:
    try:
        return socket.gethostbyname(socket.gethostname())
    except Exception:
        return "127.0.0.1"


if __name__ == "__main__":
    ip  = _get_lan_ip()
    app = create_app()

    print("\n" + "═"*60)
    print("   🚀  AI MEDIA MANAGER — BACKEND SERVER  v2.0")
    print("═"*60)
    print(f"   Local  → http://127.0.0.1:{config.PORT}")
    print(f"   LAN    → http://{ip}:{config.PORT}  ← use in Android app")
    print("═"*60)
    print("   Endpoints:")
    print("     GET  /health")
    print("     GET  /trends")
    print("     GET  /ideas?topic=YOUR_TOPIC")
    print("     POST /generate-script")
    print("     POST /generate-video")
    print("     GET  /video-status/<job_id>")
    print("     GET  /history/searches")
    print("═"*60 + "\n")

    _start_scheduler(app)

    # Pre-warm trend cache in background
    def _prewarm():
        with app.app_context():
            try:
                from scraper import get_all_trends
                get_all_trends(limit_per_source=15)
                log.info("Trend cache pre-warmed")
            except Exception as e:
                log.warning("Pre-warm failed: %s", e)
    threading.Thread(target=_prewarm, daemon=True).start()

    app.run(host="0.0.0.0", port=config.PORT, debug=config.DEBUG, use_reloader=False)


from scraper.youtube_scraper import fetch_trending as yt_trending, fetch_by_topic as yt_topic
from scraper.reddit_scraper  import fetch_trending as rd_trending, fetch_by_topic as rd_topic
from scraper.news_scraper    import fetch_trending as news_trending, fetch_by_topic as news_topic
from models.trend import TrendItem
from utils.logger import get_logger
from utils import database

log = get_logger("scraper")


def get_all_trends(limit_per_source: int = 20) -> list[TrendItem]:
    """Fetch trending content from all sources and merge."""
    results: list[TrendItem] = []

    for fetcher, source_name in [
        (lambda: yt_trending(max_results=limit_per_source),  "YouTube"),
        (lambda: rd_trending(limit=limit_per_source),         "Reddit"),
        (lambda: news_trending(limit=limit_per_source),       "News"),
    ]:
        try:
            items = fetcher()
            results.extend(items)
            database.save_trends_snapshot(source_name.lower(), [i.to_dict() for i in items])
        except Exception as e:
            log.error("Fetcher %s failed: %s", source_name, e)
            # Fall back to offline snapshot
            cached = database.get_trends_snapshot(source_name.lower())
            if cached:
                log.info("Using offline snapshot for %s (%d items)", source_name, len(cached))
                results.extend([TrendItem(**d) for d in cached])

    return _deduplicate(results)


def get_topic_content(topic: str, limit_per_source: int = 15) -> list[TrendItem]:
    """Fetch topic-specific content from all sources."""
    results: list[TrendItem] = []
    for fetcher, name in [
        (lambda: yt_topic(topic, limit_per_source),   "YouTube"),
        (lambda: rd_topic(topic, limit_per_source),   "Reddit"),
        (lambda: news_topic(topic, limit_per_source), "News"),
    ]:
        try:
            results.extend(fetcher())
        except Exception as e:
            log.error("Topic scrape error (%s): %s", name, e)
    return _deduplicate(results)


def _deduplicate(items: list[TrendItem]) -> list[TrendItem]:
    """Remove items with identical titles (case-insensitive)."""
    seen, unique = set(), []
    for item in items:
        key = item.title.lower().strip()[:80]
        if key not in seen and len(key) > 5:
            seen.add(key)
            unique.append(item)
    return unique

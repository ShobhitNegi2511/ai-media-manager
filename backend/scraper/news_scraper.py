
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from utils.logger import get_logger
from utils.helpers import clean_text, utc_now_iso
from utils.cache import cache_result
from models.trend import TrendItem
from config import config

log = get_logger("news")

NEWSAPI_URL = "https://newsapi.org/v2/top-headlines"
NEWSAPI_EVERYTHING_URL = "https://newsapi.org/v2/everything"


@cache_result(ttl=config.CACHE_TTL_TRENDS, key_prefix="news_trending")
def fetch_trending(country: str = "in", limit: int = 30) -> list[TrendItem]:
    if config.NEWS_API_KEY:
        return _via_newsapi_headlines(country, limit)
    log.warning("No NEWS_API_KEY — using Google News RSS fallback")
    return _via_google_rss(limit=limit)


def fetch_by_topic(topic: str, limit: int = 20) -> list[TrendItem]:
    if config.NEWS_API_KEY:
        return _via_newsapi_search(topic, limit)
    return _via_google_rss(topic=topic, limit=limit)


def _via_newsapi_headlines(country: str, limit: int) -> list[TrendItem]:
    items = []
    try:
        resp = requests.get(NEWSAPI_URL, params={
            "country":  country,
            "pageSize": min(limit, 100),
            "apiKey":   config.NEWS_API_KEY,
        }, timeout=10)
        resp.raise_for_status()
        for article in resp.json().get("articles", []):
            items.append(_article_to_item(article))
        log.info("NewsAPI headlines → %d articles", len(items))
    except Exception as e:
        log.error("NewsAPI error: %s", e)
    return items


def _via_newsapi_search(topic: str, limit: int) -> list[TrendItem]:
    items = []
    try:
        resp = requests.get(NEWSAPI_EVERYTHING_URL, params={
            "q":        topic,
            "sortBy":   "popularity",
            "pageSize": min(limit, 100),
            "language": "en",
            "apiKey":   config.NEWS_API_KEY,
        }, timeout=10)
        resp.raise_for_status()
        for article in resp.json().get("articles", []):
            items.append(_article_to_item(article, niche=topic))
        log.info("NewsAPI search '%s' → %d articles", topic, len(items))
    except Exception as e:
        log.error("NewsAPI search error: %s", e)
    return items


def _via_google_rss(topic: str = "", limit: int = 30) -> list[TrendItem]:
    """Google News RSS — works without any API key."""
    items = []
    if topic:
        url = f"https://news.google.com/rss/search?q={requests.utils.quote(topic)}&hl=en-IN&gl=IN&ceid=IN:en"
    else:
        url = "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en"

    try:
        resp = requests.get(url, timeout=10)
        try:
            soup = BeautifulSoup(resp.content, "lxml-xml")
        except Exception:
            soup = BeautifulSoup(resp.content, "html.parser")

        for item_tag in soup.find_all("item")[:limit]:
            title_tag  = item_tag.find("title")
            link_tag   = item_tag.find("link")
            source_tag = item_tag.find("source")
            date_tag   = item_tag.find("pubDate")
            if not title_tag:
                continue
            items.append(TrendItem(
                title        = clean_text(title_tag.get_text()),
                source       = "news",
                platform     = "Google News",
                url          = link_tag.get_text() if link_tag else "",
                niche        = topic or "General",
                published_at = date_tag.get_text() if date_tag else utc_now_iso(),
            ))
        log.info("Google News RSS '%s' → %d articles", topic or "trending", len(items))
    except Exception as e:
        log.error("Google News RSS error: %s", e)
    return items


def _article_to_item(article: dict, niche: str = "") -> TrendItem:
    return TrendItem(
        title        = clean_text(article.get("title") or ""),
        source       = "news",
        platform     = article.get("source", {}).get("name", "News"),
        url          = article.get("url", ""),
        niche        = niche or article.get("source", {}).get("name", ""),
        published_at = article.get("publishedAt", utc_now_iso()),
    )

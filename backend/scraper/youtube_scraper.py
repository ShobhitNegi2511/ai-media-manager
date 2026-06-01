

import requests
from utils.logger import get_logger
from utils.helpers import parse_count, utc_now_iso, clean_text
from utils.cache import cache_result
from models.trend import TrendItem
from config import config

log = get_logger("youtube")

YT_API_URL = "https://www.googleapis.com/youtube/v3/videos"
YT_SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"


@cache_result(ttl=config.CACHE_TTL_TRENDS, key_prefix="yt_trending")
def fetch_trending(region: str = "IN", max_results: int = 30) -> list[TrendItem]:
    if config.YOUTUBE_API_KEY:
        return _via_api(region, max_results)
    log.warning("No YOUTUBE_API_KEY — using scrape fallback")
    return _via_scrape(max_results)


def _via_api(region: str, max_results: int) -> list[TrendItem]:
    """YouTube Data API v3 — videos.list with chart=mostPopular"""
    items = []
    params = {
        "part":       "snippet,statistics",
        "chart":      "mostPopular",
        "regionCode": region,
        "maxResults": min(max_results, 50),
        "key":        config.YOUTUBE_API_KEY,
    }
    try:
        resp = requests.get(YT_API_URL, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        for v in data.get("items", []):
            snip  = v.get("snippet", {})
            stats = v.get("statistics", {})
            vid_id = v.get("id", "")
            items.append(TrendItem(
                title        = clean_text(snip.get("title", "")),
                source       = "youtube",
                platform     = "YouTube",
                url          = f"https://youtube.com/watch?v={vid_id}",
                views        = int(stats.get("viewCount", 0)),
                comments     = int(stats.get("commentCount", 0)),
                published_at = snip.get("publishedAt", ""),
                niche        = snip.get("categoryId", ""),
            ))
        log.info("YouTube API → %d trending videos", len(items))
    except Exception as e:
        log.error("YouTube API error: %s", e)
    return items


def fetch_by_topic(topic: str, max_results: int = 20) -> list[TrendItem]:
    """Search YouTube for a specific topic — returns recent high-engagement videos."""
    items = []
    if not config.YOUTUBE_API_KEY:
        log.warning("No YOUTUBE_API_KEY for topic search")
        return []
    params = {
        "part":       "snippet",
        "q":          topic,
        "type":       "video",
        "order":      "viewCount",
        "maxResults": min(max_results, 50),
        "key":        config.YOUTUBE_API_KEY,
    }
    try:
        resp = requests.get(YT_SEARCH_URL, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        video_ids = [i["id"]["videoId"] for i in data.get("items", [])
                     if i.get("id", {}).get("videoId")]
        if not video_ids:
            return []

        # Fetch stats for these video IDs
        stats_resp = requests.get(YT_API_URL, params={
            "part": "statistics,snippet",
            "id":   ",".join(video_ids),
            "key":  config.YOUTUBE_API_KEY,
        }, timeout=10)
        stats_resp.raise_for_status()
        for v in stats_resp.json().get("items", []):
            snip  = v.get("snippet", {})
            stats = v.get("statistics", {})
            vid_id = v.get("id", "")
            items.append(TrendItem(
                title        = clean_text(snip.get("title", "")),
                source       = "youtube",
                platform     = "YouTube",
                url          = f"https://youtube.com/watch?v={vid_id}",
                views        = int(stats.get("viewCount", 0)),
                comments     = int(stats.get("commentCount", 0)),
                published_at = snip.get("publishedAt", ""),
                niche        = topic,
            ))
        log.info("YouTube search '%s' → %d videos", topic, len(items))
    except Exception as e:
        log.error("YouTube topic search error: %s", e)
    return items


def _via_scrape(max_results: int) -> list[TrendItem]:
    """Playwright fallback — scrapes youtube.com/feed/trending"""
    items = []
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto("https://www.youtube.com/feed/trending", timeout=20000)
            page.wait_for_selector("ytd-video-renderer", timeout=10000)
            cards = page.query_selector_all("ytd-video-renderer")
            for card in cards[:max_results]:
                title_el = card.query_selector("#video-title")
                meta_el   = card.query_selector("#metadata-line span")
                if title_el:
                    title = clean_text(title_el.inner_text())
                    href  = title_el.get_attribute("href") or ""
                    views_text = meta_el.inner_text() if meta_el else "0"
                    items.append(TrendItem(
                        title    = title,
                        source   = "youtube",
                        platform = "YouTube",
                        url      = f"https://youtube.com{href}",
                        views    = parse_count(views_text.split()[0]),
                    ))
            browser.close()
        log.info("YouTube scrape fallback → %d items", len(items))
    except Exception as e:
        log.error("YouTube scrape error: %s", e)
    return items

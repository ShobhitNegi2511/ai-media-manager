
import requests
import praw
from utils.logger import get_logger
from utils.helpers import clean_text, utc_now_iso
from utils.cache import cache_result
from models.trend import TrendItem
from config import config

log = get_logger("reddit")

# Niche → subreddit mapping
NICHE_SUBREDDITS: dict[str, list[str]] = {
    "technology":    ["technology", "programming", "MachineLearning"],
    "finance":       ["personalfinance", "investing", "CryptoCurrency"],
    "fitness":       ["fitness", "bodybuilding", "running"],
    "food":          ["food", "recipes", "Cooking"],
    "travel":        ["travel", "solotravel", "backpacking"],
    "gaming":        ["gaming", "pcgaming", "indiegaming"],
    "beauty":        ["beauty", "MakeupAddiction", "SkincareAddiction"],
    "business":      ["Entrepreneur", "startups", "smallbusiness"],
    "education":     ["learnprogramming", "AskAcademia", "college"],
    "entertainment": ["movies", "television", "Music"],
    "news":          ["worldnews", "news", "india"],
    "ai":            ["artificial", "ChatGPT", "singularity"],
    "motivation":    ["GetMotivated", "selfimprovement", "productivity"],
    "health":        ["health", "medicine", "nutrition"],
    "fashion":       ["femalefashionadvice", "malefashionadvice", "streetwear"],
}

HEADERS = {
    "User-Agent": config.REDDIT_USER_AGENT,
}


def _get_praw_client():
    if not (config.REDDIT_CLIENT_ID and config.REDDIT_CLIENT_SECRET):
        return None
    # Skip PRAW if credentials are clearly placeholder values
    if config.REDDIT_CLIENT_ID.startswith("your-") or config.REDDIT_CLIENT_SECRET.startswith("your-"):
        return None
    return praw.Reddit(
        client_id     = config.REDDIT_CLIENT_ID,
        client_secret = config.REDDIT_CLIENT_SECRET,
        user_agent    = config.REDDIT_USER_AGENT,
    )


def _is_auth_error(e: Exception) -> bool:
    """Return True if the error is a Reddit 401 / credentials problem."""
    msg = str(e).lower()
    return "401" in msg or "unauthorized" in msg or "invalid_grant" in msg


@cache_result(ttl=config.CACHE_TTL_TRENDS, key_prefix="reddit_trending")
def fetch_trending(limit: int = 30) -> list[TrendItem]:
    """Fetch hot posts from a curated list of popular subreddits."""
    subreddits = ["popular", "all"]
    results = []
    reddit = _get_praw_client()

    if reddit:
        for sub_name in subreddits:
            try:
                sub = reddit.subreddit(sub_name)
                for post in sub.hot(limit=limit // len(subreddits) + 1):
                    if post.stickied:
                        continue
                    results.append(TrendItem(
                        title        = clean_text(post.title),
                        source       = "reddit",
                        platform     = f"r/{post.subreddit.display_name}",
                        url          = f"https://reddit.com{post.permalink}",
                        upvotes      = post.score,
                        comments     = post.num_comments,
                        published_at = utc_now_iso(),
                        niche        = post.subreddit.display_name,
                    ))
                log.info("Reddit PRAW r/%s → %d posts", sub_name, len(results))
            except Exception as e:
                log.error("Reddit PRAW error (r/%s): %s", sub_name, e)
                if _is_auth_error(e):
                    log.info("Reddit auth failed — switching to JSON API fallback")
                    results.extend(_via_json_api(sub_name, limit // len(subreddits) + 1))
    else:
        results = _via_json_api("popular", limit)

    return results[:limit]


def fetch_by_topic(topic: str, limit: int = 20) -> list[TrendItem]:
    """Fetch posts from topic-mapped subreddits."""
    topic_lower = topic.lower()
    matched = []
    for key, subs in NICHE_SUBREDDITS.items():
        if key in topic_lower or topic_lower in key:
            matched.extend(subs)
    if not matched:
        matched = ["popular"]

    results = []
    reddit = _get_praw_client()

    for sub_name in matched[:3]:
        if reddit:
            results.extend(_praw_subreddit(reddit, sub_name, limit // 3 + 1, topic))
        else:
            results.extend(_via_json_api(sub_name, limit // 3 + 1))

    return results[:limit]


def _praw_subreddit(reddit, sub_name: str, limit: int, niche: str = "") -> list[TrendItem]:
    items = []
    try:
        for post in reddit.subreddit(sub_name).hot(limit=limit):
            if post.stickied:
                continue
            items.append(TrendItem(
                title        = clean_text(post.title),
                source       = "reddit",
                platform     = f"r/{sub_name}",
                url          = f"https://reddit.com{post.permalink}",
                upvotes      = post.score,
                comments     = post.num_comments,
                published_at = utc_now_iso(),
                niche        = niche or sub_name,
            ))
    except Exception as e:
        log.error("PRAW subreddit error (r/%s): %s", sub_name, e)
        if _is_auth_error(e):
            log.info("Reddit auth failed for r/%s — using JSON API fallback", sub_name)
            items = _via_json_api(sub_name, limit)
    return items


def _via_json_api(subreddit: str, limit: int) -> list[TrendItem]:
    """Public Reddit JSON API — no credentials needed."""
    items = []
    url = f"https://www.reddit.com/r/{subreddit}/hot.json?limit={limit}"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        posts = resp.json().get("data", {}).get("children", [])
        for p in posts:
            d = p.get("data", {})
            if d.get("stickied"):
                continue
            items.append(TrendItem(
                title        = clean_text(d.get("title", "")),
                source       = "reddit",
                platform     = f"r/{d.get('subreddit', subreddit)}",
                url          = f"https://reddit.com{d.get('permalink', '')}",
                upvotes      = d.get("score", 0),
                comments     = d.get("num_comments", 0),
                published_at = utc_now_iso(),
                niche        = subreddit,
            ))
        log.info("Reddit JSON API r/%s → %d posts", subreddit, len(items))
    except Exception as e:
        log.error("Reddit JSON API error (r/%s): %s", subreddit, e)
    return items

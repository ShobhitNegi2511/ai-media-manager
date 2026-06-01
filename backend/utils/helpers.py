
import re
import math
from datetime import datetime, timezone


def clean_text(text: str) -> str:
    """Strip HTML tags, extra spaces, and non-printable chars."""
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def normalize_score(value: float, min_val: float = 0, max_val: float = 1e7) -> float:
    """Map raw engagement number to 0–100 score (log-normalized)."""
    if value <= 0:
        return 0.0
    log_val = math.log1p(value)
    log_max = math.log1p(max_val)
    return round(min(log_val / log_max * 100, 100), 2)


def parse_count(text: str) -> int:
    """Convert '1.2M', '345K', '1,234' → int."""
    if not text:
        return 0
    text = str(text).strip().upper().replace(",", "")
    try:
        if text.endswith("K"):
            return int(float(text[:-1]) * 1_000)
        if text.endswith("M"):
            return int(float(text[:-1]) * 1_000_000)
        if text.endswith("B"):
            return int(float(text[:-1]) * 1_000_000_000)
        return int(float(text))
    except (ValueError, TypeError):
        return 0


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def truncate(text: str, max_len: int = 200) -> str:
    return text if len(text) <= max_len else text[:max_len - 3] + "..."


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9\s-]", "", text)
    return re.sub(r"[\s-]+", "_", text)

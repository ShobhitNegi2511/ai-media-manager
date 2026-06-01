"""
ai/trend_scorer.py — Multi-signal trend scoring + cross-source analysis

Score (0-100) per item:
  40% Engagement   (views, upvotes, comments — log-normalised)
  25% Title virality (power words, numbers, questions, emojis)
  15% Cross-source  BONUS: same topic trending on 2+ sources = stronger signal
  10% Recency       (half-life 48h)
  10% Topic relevance (TF-IDF cosine sim when topic given)

Cross-source clustering:
  Items from YouTube + Reddit + News that share similar topic fingerprints
  are grouped. Items whose cluster has 2+ sources get a +15 pt bonus.
  The cluster label is attached as `cross_source_signal` for the frontend.
"""
import re
import math
import numpy as np
from datetime import datetime, timezone
from collections import defaultdict
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from models.trend import TrendItem
from utils.logger import get_logger
from utils.helpers import normalize_score

log = get_logger("scorer")

# ── Viral word banks ──────────────────────────────────────────────────────────
CURIOSITY = {"secret","truth","hidden","leaked","nobody","shocking","real reason"}
URGENCY   = {"stop","quit","mistake","warning","avoid","wrong","now","urgent","before"}
PROOF     = {"results","blueprint","formula","proof","verified","strategy","study"}
SPEED     = {"fast","easy","simple","instantly","lazy","free","hack","trick","cheat"}
STORY     = {"how i","i tried","pov","story","imagine","what if","my experience"}
SHOCK     = {"crazy","shocking","unbelievable","insane","wild","viral","epic","mindblown"}

SOURCE_W = {"youtube": 1.00, "reddit": 0.85, "news": 0.75}

# Cosine similarity threshold to consider two titles "same topic"
CLUSTER_SIM_THRESHOLD = 0.18


# ── Public API ────────────────────────────────────────────────────────────────

def score_items(items: list[TrendItem], topic: str = "") -> list[TrendItem]:
    """Score, cross-source cluster, sort descending."""
    if not items:
        return []

    # Build TF-IDF matrix over all titles
    vectorizer, tfidf_matrix, topic_vec = None, None, None
    try:
        vectorizer   = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        tfidf_matrix = vectorizer.fit_transform([i.title for i in items])
        if topic:
            topic_vec = vectorizer.transform([topic])
    except Exception as e:
        log.warning("TF-IDF init failed: %s", e)

    # Cross-source clustering
    cluster_bonus = _cross_source_bonus(items, tfidf_matrix)

    for i, item in enumerate(items):
        raw   = _base_score(item, i, topic_vec, tfidf_matrix)
        bonus = cluster_bonus.get(i, 0.0)
        item.trend_score = round(min(raw + bonus, 100.0), 2)
        # Tag items that appear across multiple sources
        if bonus > 0:
            item.niche = item.niche + " 🔥multi-source" if item.niche else "🔥multi-source"

    items.sort(key=lambda x: x.trend_score, reverse=True)
    return items


# ── Cross-source clustering ───────────────────────────────────────────────────

def _cross_source_bonus(items: list[TrendItem], tfidf_matrix) -> dict[int, float]:
    """
    Find clusters of similar-topic items. If a cluster has items from 2+
    different sources, every item in that cluster earns +15 pts.
    """
    bonus: dict[int, float] = {}
    if tfidf_matrix is None or len(items) < 3:
        return bonus

    try:
        sim_matrix = cosine_similarity(tfidf_matrix)
        n = len(items)
        # Union-Find clustering
        parent = list(range(n))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a, b):
            parent[find(a)] = find(b)

        for i in range(n):
            for j in range(i + 1, n):
                if sim_matrix[i, j] >= CLUSTER_SIM_THRESHOLD:
                    union(i, j)

        # Group by cluster root
        clusters: dict[int, list[int]] = defaultdict(list)
        for idx in range(n):
            clusters[find(idx)].append(idx)

        for members in clusters.values():
            sources = {items[m].source for m in members}
            if len(sources) >= 2:
                for m in members:
                    bonus[m] = 15.0
                log.debug(
                    "Cross-source cluster: %d items across %s",
                    len(members), sources
                )
    except Exception as e:
        log.warning("Cross-source clustering failed: %s", e)

    return bonus


# ── Per-item base score ───────────────────────────────────────────────────────

def _base_score(item: TrendItem, idx: int, topic_vec, tfidf_matrix) -> float:
    # 1. Engagement (40 pts)
    eng_raw    = item.views * 1.0 + item.upvotes * 3.0 + item.comments * 5.0
    engagement = normalize_score(eng_raw, max_val=5e7) * 0.40

    # 2. Title virality (25 pts)
    virality = _virality(item.title) * 0.25

    # 3. Recency (10 pts)
    recency  = _recency(item.published_at) * 0.10

    # 4. Source weight (10 pts)
    src_pts  = SOURCE_W.get(item.source, 0.70) * 10.0 * 0.10

    # 5. Topic relevance (10 pts)
    relevance = 0.0
    if topic_vec is not None and tfidf_matrix is not None:
        try:
            sim = float(cosine_similarity(topic_vec, tfidf_matrix[idx])[0][0])
            relevance = sim * 100 * 0.10
        except Exception:
            pass

    return engagement + virality + recency + src_pts + relevance


def _virality(title: str) -> float:
    t     = title.lower()
    score = 0.0
    for ws in [CURIOSITY, URGENCY, PROOF, SPEED, STORY, SHOCK]:
        if any(w in t for w in ws):
            score += 10.0
    if re.search(r'\b\d+\b', title):   score += 8.0
    if "?" in title:                   score += 6.0
    if re.search(r'[^\x00-\x7F]', title): score += 5.0
    cl = len(title)
    if 40 <= cl <= 70: score += 8.0
    elif cl < 25:      score -= 5.0
    caps = sum(1 for c in title if c.isupper()) / max(len(title), 1)
    if 0.1 < caps < 0.4: score += 5.0
    return min(max(score, 0), 100)


def _recency(published_at: str) -> float:
    if not published_at:
        return 30.0
    fmts = ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%SZ",
            "%a, %d %b %Y %H:%M:%S %z", "%a, %d %b %Y %H:%M:%S GMT")
    for fmt in fmts:
        try:
            dt = datetime.strptime(published_at[:25], fmt[:25])
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            age_h = (datetime.now(timezone.utc) - dt).total_seconds() / 3600
            return max(0.0, 100.0 * math.exp(-age_h / 48))
        except ValueError:
            continue
    return 30.0

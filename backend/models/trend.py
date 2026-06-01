"""
models/trend.py — Typed data models for the entire pipeline
"""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class TrendItem:
    title:        str
    source:       str          # "youtube" | "reddit" | "news"
    platform:     str
    url:          str   = ""
    views:        int   = 0
    upvotes:      int   = 0
    comments:     int   = 0
    published_at: str   = ""
    niche:        str   = ""
    trend_score:  float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class ContentIdea:
    topic:       str
    title:       str
    platform:    str
    trend_score: float = 0.0
    source:      str   = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class GeneratedContent:
    topic:    str
    idea:     str
    hook:     str        = ""
    script:   str        = ""
    hashtags: list[str]  = field(default_factory=list)
    taglines: list[str]  = field(default_factory=list)
    cta:      str        = ""
    format:   str        = ""
    duration: str        = ""
    outline:  list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class VideoFrame:
    index:      int
    title:      str
    body:       str
    image_path: str   = ""
    audio_path: str   = ""
    duration_s: float = 5.0
    # extra carries AI scene metadata: action_type, caption, emotion
    extra:      dict  = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class VideoJob:
    job_id:     str
    topic:      str
    idea:       str
    status:     str  = "queued"   # queued|generating_frames|building_video|done|error
    progress:   int  = 0
    video_path: str  = ""
    error:      str  = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class APIResponse:
    success: bool
    data:    dict = field(default_factory=dict)
    error:   str  = ""
    meta:    dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "success": self.success,
            "data":    self.data,
            "error":   self.error,
            "meta":    self.meta,
        }

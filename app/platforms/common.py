"""海外五平台共享的数据模型、平台常量与通用辅助函数。"""
from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import List, Optional

OVERSEAS_PLATFORMS: tuple[str, ...] = (
    "tiktok",
    "instagram",
    "twitter",
    "facebook",
    "youtube",
)

OVERSEAS_PLATFORM_SET: frozenset[str] = frozenset(OVERSEAS_PLATFORMS)

PLATFORM_NAMES: dict[str, str] = {
    "tiktok": "TikTok",
    "instagram": "Instagram",
    "twitter": "Twitter",
    "facebook": "Facebook",
    "youtube": "YouTube",
}


def is_supported_platform(platform: str | None) -> bool:
    return str(platform or "").strip().lower() in OVERSEAS_PLATFORM_SET


@dataclass
class MediaItem:
    url: str
    kind: str          # "video" | "image"
    ext: str           # "mp4" | "jpeg" ...
    index: int = 0
    decode_key: str = ""
    audio_url: str = ""
    backup_urls: List[str] = field(default_factory=list)


@dataclass
class Aweme:
    aweme_id: str
    desc: str
    create_time: int
    author_name: str
    media_type: str             # "video" | "images"
    medias: List[MediaItem] = field(default_factory=list)
    cover: Optional[str] = None
    quality_label: str = ""
    like_count: int = 0
    comment_count: int = 0
    duration: int = 0
    avatar: str = ""
    platform: str = "tiktok"
    source_url: str = ""
    author_unique_id: str = ""
    object_nonce_id: str = ""


def safe_title(text: str, limit: int = 60) -> str:
    cleaned = re.sub(r"[\\/:*?\"<>|\r\n\t#]+", "_", str(text or "")).strip("_ ")
    return (cleaned or "untitled")[:limit]


def weighted_truncate(text: str, max_weight: float) -> str:
    """按 ASCII=0.5、非 ASCII=1.0 权重截断文本。"""
    if not text or max_weight <= 0:
        return ""
    total = 0.0
    out: list[str] = []
    for ch in str(text):
        w = 0.5 if ord(ch) <= 0xFF else 1.0
        if total + w > max_weight:
            break
        out.append(ch)
        total += w
    return "".join(out)

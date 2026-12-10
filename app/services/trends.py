"""海外社媒热榜趋势聚合服务（TikTok 发现热榜 / Instagram 热门话题 / Google 全球实时热搜）。"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import re
import time
from typing import Any
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

import httpx
from sqlmodel import select

from app import runtime as app_runtime
from app.db import get_session
from app.models import DouyinAccount
from app.platforms.instagram import InstagramClient
from app.platforms.tiktok.client import TikTokNativeClient

_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}
_CACHE_TTL_SECONDS = 180.0

_DEFAULT_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
)

TIKTOK_CATEGORIES: list[dict[str, Any]] = [
    {"id": 120, "label": "全部热门", "en": "All"},
    {"id": 102, "label": "美妆护肤", "en": "Beauty Care"},
    {"id": 109, "label": "穿搭时尚", "en": "Outfit"},
    {"id": 118, "label": "科技数码", "en": "Technology"},
    {"id": 115, "label": "汽车出行", "en": "Cars"},
    {"id": 111, "label": "美食烹饪", "en": "Food"},
    {"id": 117, "label": "健身健康", "en": "Fitness & Health"},
    {"id": 105, "label": "日常生活", "en": "Daily Life"},
    {"id": 104, "label": "搞笑喜剧", "en": "Comedy"},
    {"id": 103, "label": "游戏电竞", "en": "Games"},
    {"id": 113, "label": "萌宠动物", "en": "Animals"},
    {"id": 119, "label": "歌舞音乐", "en": "Singing & Dancing"},
    {"id": 112, "label": "体育运动", "en": "Sports"},
    {"id": 116, "label": "教育知识", "en": "Education"},
    {"id": 100, "label": "动漫二次元", "en": "Anime & Comics"},
    {"id": 106, "label": "亲子家庭", "en": "Family"},
    {"id": 107, "label": "情感关系", "en": "Relationship"},
    {"id": 108, "label": "短剧剧情", "en": "Drama"},
    {"id": 101, "label": "综艺演出", "en": "Shows"},
    {"id": 114, "label": "社会热点", "en": "Society"},
    {"id": 110, "label": "对口型", "en": "Lipsync"},
]

TREND_REGIONS: list[dict[str, str]] = [
    {"code": "US", "label": "美国 (US)"},
    {"code": "GB", "label": "英国 (UK)"},
    {"code": "CA", "label": "加拿大 (CA)"},
    {"code": "AU", "label": "澳大利亚 (AU)"},
    {"code": "JP", "label": "日本 (JP)"},
    {"code": "KR", "label": "韩国 (KR)"},
    {"code": "DE", "label": "德国 (DE)"},
    {"code": "FR", "label": "法国 (FR)"},
    {"code": "SG", "label": "新加坡 (SG)"},
    {"code": "MY", "label": "马来西亚 (MY)"},
    {"code": "TH", "label": "泰国 (TH)"},
    {"code": "VN", "label": "越南 (VN)"},
    {"code": "ID", "label": "印尼 (ID)"},
    {"code": "BR", "label": "巴西 (BR)"},
]

INSTAGRAM_PRESET_TAGS: list[dict[str, str]] = [
    {"tag": "reels", "label": "Reels 热门"},
    {"tag": "viral", "label": "全站爆款"},
    {"tag": "beauty", "label": "美妆护肤"},
    {"tag": "fashion", "label": "时尚穿搭"},
    {"tag": "fitness", "label": "运动健身"},
    {"tag": "tech", "label": "科技数码"},
    {"tag": "food", "label": "美食探店"},
    {"tag": "cars", "label": "汽车改装"},
    {"tag": "ugc", "label": "UGC 种草"},
    {"tag": "travel", "label": "旅行探索"},
]

_ALLOWED_THUMB_SUFFIXES = (
    "tiktokcdn.com",
    "tiktokcdn-us.com",
    "tiktokcdn-eu.com",
    "tiktokv.com",
    "ibytedtos.com",
    "cdninstagram.com",
    "fbcdn.net",
    "gstatic.com",
    "googleusercontent.com",
    "ytimg.com",
)


def is_allowed_thumb_url(url: str) -> bool:
    try:
        parsed = urlsplit(str(url or "").strip())
    except ValueError:
        return False
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return False
    host = parsed.hostname.lower()
    return any(host == s or host.endswith("." + s) for s in _ALLOWED_THUMB_SUFFIXES)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _cache_get(key: str) -> dict[str, Any] | None:
    entry = _CACHE.get(key)
    if not entry:
        return None
    ts, payload = entry
    if time.monotonic() - ts > _CACHE_TTL_SECONDS:
        _CACHE.pop(key, None)
        return None
    return payload


def _cache_set(key: str, payload: dict[str, Any]) -> None:
    if len(_CACHE) > 64:
        oldest = min(_CACHE.items(), key=lambda kv: kv[1][0])[0]
        _CACHE.pop(oldest, None)
    _CACHE[key] = (time.monotonic(), payload)


def _pick_account(platform: str, account_id: int | None = None) -> DouyinAccount | None:
    with get_session() as s:
        if account_id:
            acc = s.get(DouyinAccount, account_id)
            if acc and acc.platform == platform and acc.storage_state:
                return acc
        rows = s.exec(
            select(DouyinAccount)
            .where(DouyinAccount.platform == platform)
            .order_by(DouyinAccount.pinned.desc(), DouyinAccount.id.asc())
        ).all()
        for r in rows:
            if r.status == "active" and r.storage_state:
                return r
        for r in rows:
            if r.storage_state:
                return r
        return None


def list_trend_accounts() -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {"tiktok": [], "instagram": []}
    with get_session() as s:
        rows = s.exec(
            select(DouyinAccount)
            .where(DouyinAccount.platform.in_(("tiktok", "instagram")))
            .order_by(DouyinAccount.pinned.desc(), DouyinAccount.id.asc())
        ).all()
    for r in rows:
        out.setdefault(r.platform, []).append({
            "id": r.id,
            "nickname": r.alias or r.nickname or f"账号 #{r.id}",
            "status": r.status,
            "has_login": bool(r.storage_state),
        })
    return out


def _extract_tiktok_hashtags(item: dict[str, Any]) -> list[str]:
    tags: list[str] = []
    seen: set[str] = set()
    for ch in (item.get("challenges") or []):
        title = str((ch or {}).get("title") or "").strip().lstrip("#")
        if title and title.lower() not in seen:
            seen.add(title.lower())
            tags.append(title)
    for te in (item.get("textExtra") or []):
        title = str((te or {}).get("hashtagName") or "").strip().lstrip("#")
        if title and title.lower() not in seen:
            seen.add(title.lower())
            tags.append(title)
    if not tags:
        for m in re.findall(r"#([A-Za-z0-9_\u00C0-\u024F\u4e00-\u9fff]{2,40})", str(item.get("desc") or "")):
            if m.lower() not in seen:
                seen.add(m.lower())
                tags.append(m)
    return tags[:8]


def _normalize_tiktok_item(raw: dict[str, Any]) -> dict[str, Any] | None:
    vid = str(raw.get("id") or "").strip()
    if not vid:
        return None
    author = raw.get("author") or {}
    author_stats = raw.get("authorStats") or {}
    stats = raw.get("stats") or {}
    video = raw.get("video") or {}
    music = raw.get("music") or {}

    unique_id = str(author.get("uniqueId") or "").strip()
    nickname = str(author.get("nickname") or unique_id or "Unknown").strip()
    plays = int(stats.get("playCount") or 0)
    likes = int(stats.get("diggCount") or 0)
    comments = int(stats.get("commentCount") or 0)
    shares = int(stats.get("shareCount") or 0)
    collects = int(stats.get("collectCount") or 0)
    engagement = round(((likes + comments + shares) / plays) * 100, 2) if plays > 0 else 0.0

    cover = str(
        video.get("cover")
        or video.get("originCover")
        or video.get("dynamicCover")
        or ""
    ).strip()
    avatar = str(author.get("avatarThumb") or author.get("avatarMedium") or "").strip()
    hashtags = _extract_tiktok_hashtags(raw)

    return {
        "id": vid,
        "platform": "tiktok",
        "desc": str(raw.get("desc") or "").strip(),
        "cover_url": cover,
        "video_url": f"https://www.tiktok.com/@{unique_id}/video/{vid}" if unique_id else f"https://www.tiktok.com/video/{vid}",
        "duration": int(video.get("duration") or 0),
        "create_time": int(raw.get("createTime") or 0),
        "author": {
            "unique_id": unique_id,
            "nickname": nickname,
            "avatar": avatar,
            "follower_count": int(author_stats.get("followerCount") or 0),
            "verified": bool(author.get("verified")),
            "profile_url": f"https://www.tiktok.com/@{unique_id}" if unique_id else "",
        },
        "stats": {
            "play_count": plays,
            "like_count": likes,
            "comment_count": comments,
            "share_count": shares,
            "collect_count": collects,
            "engagement_rate": engagement,
        },
        "hashtags": hashtags,
        "music": {
            "title": str(music.get("title") or "").strip(),
            "author": str(music.get("authorName") or "").strip(),
            "duration": int(music.get("duration") or 0),
            "is_commerce": bool(music.get("is_commerce_music")),
        },
    }


async def fetch_tiktok_trends(
    *,
    category_type: int = 120,
    region: str = "US",
    count: int = 24,
    sort_by: str = "play",
    account_id: int | None = None,
    force: bool = False,
) -> dict[str, Any]:
    region_code = (region or "US").strip().upper()[:4] or "US"
    cat_id = int(category_type or 120)
    limit = max(8, min(int(count or 24), 40))
    sort_key = sort_by if sort_by in {"play", "like", "comment", "share", "engagement"} else "play"
    cache_key = f"tk:{cat_id}:{region_code}:{limit}:{account_id or 0}"

    cached = None if force else _cache_get(cache_key)
    if cached is not None:
        items = list(cached["items"])
        _sort_trend_items(items, sort_key)
        return {**cached, "items": items, "sort_by": sort_key, "from_cache": True}

    acc = _pick_account("tiktok", account_id=account_id)
    ua = (
        (app_runtime.cfg.engine.user_agent if app_runtime.cfg else "")
        or _DEFAULT_UA
    )
    client = TikTokNativeClient(
        storage_state=(acc.storage_state if acc else ""),
        proxy=(acc.proxy if acc and acc.proxy else ""),
        user_agent=ua,
    )

    raw_items: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    last_err = ""
    async with client.session_scope():
        rounds = 2 if limit > 16 else 1
        for _ in range(rounds):
            pairs = [
                ("WebIdLastTime", str(int(time.time()) - 86400)),
                ("aid", "1988"),
                ("app_language", "en"),
                ("app_name", "tiktok_web"),
                ("browser_language", "en-US"),
                ("browser_name", "Mozilla"),
                ("browser_online", "true"),
                ("browser_platform", "MacIntel"),
                ("categoryType", str(cat_id)),
                ("channel", "tiktok_web"),
                ("count", str(min(16, limit))),
                ("device_platform", "web_pc"),
                ("region", region_code),
            ]
            res, payload = await client._get_json(
                "/api/explore/item_list/",
                pairs,
                referer="https://www.tiktok.com/explore",
            )
            batch = (payload or {}).get("itemList") or []
            if not batch:
                last_err = getattr(res, "detail", "") or getattr(res, "status", "") or "未返回热门列表"
                break
            for row in batch:
                rid = str((row or {}).get("id") or "")
                if rid and rid not in seen_ids:
                    seen_ids.add(rid)
                    raw_items.append(row)
            if len(raw_items) >= limit:
                break

    items: list[dict[str, Any]] = []
    for raw in raw_items[:limit]:
        norm = _normalize_tiktok_item(raw)
        if norm:
            items.append(norm)

    if not items:
        return {
            "ok": False,
            "platform": "tiktok",
            "category_type": cat_id,
            "region": region_code,
            "sort_by": sort_key,
            "items": [],
            "hot_hashtags": [],
            "hot_music": [],
            "fetched_at": _utc_now_iso(),
            "needs_account": acc is None,
            "message": (
                "暂未拉取到 TikTok 热门视频"
                + (f"（{last_err}）" if last_err else "")
                + ("；建议先在「账号矩阵」登录 TikTok 账号或检查海外代理。" if acc is None else "；请检查代理或稍后重试。")
            ),
        }

    # Aggregate hot hashtags & hot BGM across fetched videos
    tag_plays: Counter[str] = Counter()
    tag_counts: Counter[str] = Counter()
    tag_case: dict[str, str] = {}
    music_plays: Counter[str] = Counter()
    music_counts: Counter[str] = Counter()
    music_meta: dict[str, dict[str, Any]] = {}

    for it in items:
        plays = int(it["stats"]["play_count"] or 0)
        for t in it["hashtags"]:
            low = t.lower()
            tag_case.setdefault(low, t)
            tag_counts[low] += 1
            tag_plays[low] += plays
        m_title = it["music"]["title"]
        if m_title and m_title.lower() != "original sound":
            m_key = f"{m_title}||{it['music']['author']}"
            music_counts[m_key] += 1
            music_plays[m_key] += plays
            music_meta.setdefault(m_key, it["music"])

    hot_hashtags = [
        {
            "tag": tag_case[k],
            "count": tag_counts[k],
            "total_plays": tag_plays[k],
        }
        for k, _ in tag_plays.most_common(14)
    ]
    hot_music = [
        {
            "title": music_meta[k]["title"],
            "author": music_meta[k]["author"],
            "count": music_counts[k],
            "total_plays": music_plays[k],
            "is_commerce": music_meta[k]["is_commerce"],
        }
        for k, _ in music_plays.most_common(8)
    ]

    _sort_trend_items(items, sort_key)
    result = {
        "ok": True,
        "platform": "tiktok",
        "category_type": cat_id,
        "region": region_code,
        "sort_by": sort_key,
        "account_used": (acc.alias or acc.nickname) if acc else "匿名通道",
        "items": items,
        "hot_hashtags": hot_hashtags,
        "hot_music": hot_music,
        "fetched_at": _utc_now_iso(),
        "from_cache": False,
    }
    _cache_set(cache_key, result)
    return result


def _sort_trend_items(items: list[dict[str, Any]], sort_key: str) -> None:
    field_map = {
        "play": lambda x: x["stats"].get("play_count", 0),
        "like": lambda x: x["stats"].get("like_count", 0),
        "comment": lambda x: x["stats"].get("comment_count", 0),
        "share": lambda x: x["stats"].get("share_count", 0),
        "engagement": lambda x: x["stats"].get("engagement_rate", 0),
    }
    key_fn = field_map.get(sort_key, field_map["play"])
    items.sort(key=key_fn, reverse=True)
    for idx, it in enumerate(items, 1):
        it["rank"] = idx


async def fetch_instagram_trends(
    *,
    hashtag: str = "reels",
    tab: str = "top",
    limit: int = 24,
    sort_by: str = "like",
    account_id: int | None = None,
    force: bool = False,
) -> dict[str, Any]:
    clean_tag = re.sub(r"[^A-Za-z0-9_\u00C0-\u024F\u4e00-\u9fff]", "", str(hashtag or "reels").lstrip("#")).strip() or "reels"
    tab_mode = "recent" if str(tab or "top").lower() == "recent" else "top"
    cap = max(8, min(int(limit or 24), 36))
    sort_key = sort_by if sort_by in {"like", "comment", "play"} else "like"

    acc = _pick_account("instagram", account_id=account_id)
    if acc is None:
        return {
            "ok": False,
            "platform": "instagram",
            "hashtag": clean_tag,
            "tab": tab_mode,
            "items": [],
            "hot_hashtags": [],
            "needs_account": True,
            "fetched_at": _utc_now_iso(),
            "message": "请先在「账号矩阵」登录至少 1 个 Instagram 账号，即可实时拉取 Instagram 热门话题与 Reels 榜单。",
        }

    cache_key = f"ig:{clean_tag.lower()}:{tab_mode}:{cap}:{acc.id}"
    cached = None if force else _cache_get(cache_key)
    if cached is not None:
        items = list(cached["items"])
        _sort_trend_items(items, sort_key)
        return {**cached, "items": items, "sort_by": sort_key, "from_cache": True}

    ua = (
        (app_runtime.cfg.engine.user_agent if app_runtime.cfg else "")
        or _DEFAULT_UA
    )
    client = InstagramClient(
        storage_state=acc.storage_state or "",
        cookie_str=acc.cookie or "",
        proxy=acc.proxy or "",
        user_agent=ua,
    )
    try:
        async with client.session_scope():
            awemes, _cursor, err = await client.search_hashtag_sections(
                clean_tag,
                tab=tab_mode,
                limit=cap,
            )
    except Exception as exc:
        return {
            "ok": False,
            "platform": "instagram",
            "hashtag": clean_tag,
            "tab": tab_mode,
            "items": [],
            "hot_hashtags": [],
            "needs_account": False,
            "fetched_at": _utc_now_iso(),
            "message": f"Instagram 热门话题拉取失败：{exc}",
        }

    if not awemes:
        return {
            "ok": False,
            "platform": "instagram",
            "hashtag": clean_tag,
            "tab": tab_mode,
            "items": [],
            "hot_hashtags": [],
            "needs_account": False,
            "fetched_at": _utc_now_iso(),
            "message": f"未拉取到 #{clean_tag} 热门内容" + (f"（{err}）" if err else "；请确认 IG 账号登录态与海外代理正常。"),
        }

    items: list[dict[str, Any]] = []
    tag_counts: Counter[str] = Counter()
    tag_likes: Counter[str] = Counter()
    tag_case: dict[str, str] = {}

    for aw in awemes[:cap]:
        desc = str(aw.desc or "").strip()
        tags = []
        seen_t: set[str] = set()
        for m in re.findall(r"#([A-Za-z0-9_\u00C0-\u024F\u4e00-\u9fff]{2,40})", desc):
            low = m.lower()
            if low not in seen_t:
                seen_t.add(low)
                tags.append(m)
                tag_case.setdefault(low, m)
                tag_counts[low] += 1
                tag_likes[low] += int(aw.like_count or 0)
        uname = str(aw.author_unique_id or aw.author_name or "").strip().lstrip("@")
        url = str(aw.source_url or "").strip() or f"https://www.instagram.com/p/{aw.aweme_id}/"
        items.append({
            "id": str(aw.aweme_id),
            "platform": "instagram",
            "media_type": aw.media_type,
            "desc": desc,
            "cover_url": str(aw.cover or "").strip(),
            "video_url": url,
            "duration": int(aw.duration or 0),
            "create_time": int(aw.create_time or 0),
            "author": {
                "unique_id": uname,
                "nickname": str(aw.author_name or uname or "Instagram Creator"),
                "avatar": str(aw.avatar or "").strip(),
                "follower_count": 0,
                "verified": False,
                "profile_url": f"https://www.instagram.com/{uname}/" if uname else "",
            },
            "stats": {
                "play_count": 0,
                "like_count": int(aw.like_count or 0),
                "comment_count": int(aw.comment_count or 0),
                "share_count": 0,
                "collect_count": 0,
                "engagement_rate": 0.0,
            },
            "hashtags": tags[:8],
            "music": {"title": "", "author": "", "duration": 0, "is_commerce": False},
        })

    hot_hashtags = [
        {"tag": tag_case[k], "count": tag_counts[k], "total_plays": tag_likes[k]}
        for k, _ in tag_likes.most_common(12)
    ]
    _sort_trend_items(items, sort_key)
    result = {
        "ok": True,
        "platform": "instagram",
        "hashtag": clean_tag,
        "tab": tab_mode,
        "sort_by": sort_key,
        "account_used": acc.alias or acc.nickname or f"账号 #{acc.id}",
        "items": items,
        "hot_hashtags": hot_hashtags,
        "fetched_at": _utc_now_iso(),
        "from_cache": False,
    }
    _cache_set(cache_key, result)
    return result


async def fetch_google_trends(*, geo: str = "US", force: bool = False) -> dict[str, Any]:
    geo_code = (geo or "US").strip().upper()[:4] or "US"
    cache_key = f"gt:{geo_code}"
    cached = None if force else _cache_get(cache_key)
    if cached is not None:
        return {**cached, "from_cache": True}

    url = f"https://trends.google.com/trending/rss?geo={geo_code}"
    try:
        async with httpx.AsyncClient(
            timeout=15,
            follow_redirects=True,
            headers={"User-Agent": _DEFAULT_UA, "Accept-Language": "en-US,en;q=0.9"},
        ) as c:
            r = await c.get(url)
            r.raise_for_status()
            xml_text = r.text
    except Exception as exc:
        return {
            "ok": False,
            "platform": "google",
            "geo": geo_code,
            "items": [],
            "fetched_at": _utc_now_iso(),
            "message": f"Google Trends 实时热搜获取失败：{exc}",
        }

    ns = {"ht": "https://trends.google.com/trending/rss"}
    items: list[dict[str, Any]] = []
    try:
        root = ET.fromstring(xml_text)
        for idx, node in enumerate(root.findall(".//item"), 1):
            title = str(node.findtext("title") or "").strip()
            if not title:
                continue
            traffic = str(node.findtext("ht:approx_traffic", default="", namespaces=ns) or "").strip()
            picture = str(node.findtext("ht:picture", default="", namespaces=ns) or "").strip()
            pub_date = str(node.findtext("pubDate") or "").strip()
            news: list[dict[str, str]] = []
            for n in node.findall("ht:news_item", namespaces=ns)[:3]:
                nt = str(n.findtext("ht:news_item_title", default="", namespaces=ns) or "").strip()
                nu = str(n.findtext("ht:news_item_url", default="", namespaces=ns) or "").strip()
                nsrc = str(n.findtext("ht:news_item_source", default="", namespaces=ns) or "").strip()
                if nt:
                    news.append({"title": nt, "url": nu, "source": nsrc})
            items.append({
                "rank": idx,
                "title": title,
                "approx_traffic": traffic,
                "picture": picture,
                "pub_date": pub_date,
                "news": news,
            })
    except Exception as exc:
        return {
            "ok": False,
            "platform": "google",
            "geo": geo_code,
            "items": [],
            "fetched_at": _utc_now_iso(),
            "message": f"Google Trends RSS 解析失败：{exc}",
        }

    result = {
        "ok": True,
        "platform": "google",
        "geo": geo_code,
        "items": items,
        "fetched_at": _utc_now_iso(),
        "from_cache": False,
    }
    _cache_set(cache_key, result)
    return result

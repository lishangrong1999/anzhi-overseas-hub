"""海外社媒热榜趋势路由（TikTok 发现热榜 / Instagram 热门话题 / Google 全球热搜 + 安全缩略图代理）。"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response
import httpx

from app.services import trends as trends_service

router = APIRouter()


@router.get("/api/trends/meta")
async def trends_meta():
    return {
        "tiktok_categories": trends_service.TIKTOK_CATEGORIES,
        "regions": trends_service.TREND_REGIONS,
        "instagram_presets": trends_service.INSTAGRAM_PRESET_TAGS,
        "accounts": trends_service.list_trend_accounts(),
    }


@router.get("/api/trends/tiktok")
async def trends_tiktok(
    category_type: int = Query(default=120),
    region: str = Query(default="US"),
    count: int = Query(default=24, ge=8, le=40),
    sort_by: str = Query(default="play"),
    account_id: int | None = Query(default=None),
    force: bool = Query(default=False),
):
    return await trends_service.fetch_tiktok_trends(
        category_type=category_type,
        region=region,
        count=count,
        sort_by=sort_by,
        account_id=account_id,
        force=force,
    )


@router.get("/api/trends/instagram")
async def trends_instagram(
    hashtag: str = Query(default="reels"),
    tab: str = Query(default="top"),
    limit: int = Query(default=24, ge=8, le=36),
    sort_by: str = Query(default="like"),
    account_id: int | None = Query(default=None),
    force: bool = Query(default=False),
):
    return await trends_service.fetch_instagram_trends(
        hashtag=hashtag,
        tab=tab,
        limit=limit,
        sort_by=sort_by,
        account_id=account_id,
        force=force,
    )


@router.get("/api/trends/google")
async def trends_google(
    geo: str = Query(default="US"),
    force: bool = Query(default=False),
):
    return await trends_service.fetch_google_trends(geo=geo, force=force)


@router.get("/api/trends/thumb")
async def trends_thumb(url: str = Query(...)):
    if not trends_service.is_allowed_thumb_url(url):
        raise HTTPException(400, "不允许的图片域名")
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
        ),
        "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
    }
    if "tiktok" in url.lower():
        headers["Referer"] = "https://www.tiktok.com/"
    elif "instagram" in url.lower() or "fbcdn" in url.lower():
        headers["Referer"] = "https://www.instagram.com/"
    try:
        async with httpx.AsyncClient(timeout=12, follow_redirects=True, headers=headers) as client:
            resp = await client.get(url)
            if resp.status_code != 200 or not resp.content:
                raise HTTPException(502, "缩略图加载失败")
            ctype = resp.headers.get("content-type", "image/jpeg").split(";")[0].strip()
            if not ctype.startswith("image/"):
                raise HTTPException(502, "非图片响应")
            return Response(
                content=resp.content,
                media_type=ctype,
                headers={"Cache-Control": "public, max-age=1800"},
            )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(502, f"缩略图代理失败: {exc}") from exc

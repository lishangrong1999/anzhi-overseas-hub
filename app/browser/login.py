"""海外五平台交互式浏览器登录统一门面。"""
from __future__ import annotations

from app.browser.login_platforms import (
    interactive_tiktok_login,
    interactive_instagram_creator_login,
    interactive_instagram_login,
    interactive_twitter_creator_login,
    interactive_twitter_login,
    interactive_facebook_creator_login,
    interactive_facebook_login,
    interactive_youtube_creator_login,
    interactive_youtube_login,
)

__all__ = [
    "interactive_tiktok_login",
    "interactive_instagram_creator_login",
    "interactive_instagram_login",
    "interactive_twitter_creator_login",
    "interactive_twitter_login",
    "interactive_facebook_creator_login",
    "interactive_facebook_login",
    "interactive_youtube_creator_login",
    "interactive_youtube_login",
]

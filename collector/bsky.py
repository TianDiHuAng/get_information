"""Bluesky 社媒源：走 FxEmbed 的 FxBluesky 公开 API（api.fxbsky.app）。

为什么加这个：原来的 X 源走 api.fxtwitter.com 的「用户时间线」，现在上游
普遍返回 500/404（x 的 user statuses 端点坏了），关键词搜索也被官方标记为
unavailable。而同一家 FxEmbed 的 **Bluesky API 是好的**——profile / statuses /
trends 都能稳定拿到。所以把社媒这条线补到 Bluesky 上。

接口（https://docs.fxembed.com/api/bluesky/）：
    GET https://api.fxbsky.app/2/profile/{handle}/statuses?count=N
    -> {code, results:[{id,url,text,created_at,likes,reposts,replies,author{...}}]}

只读公开数据，无需 token。配置在 config/bsky.yaml（账号名单等）。
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

from .model import Item
from .net import get_json

ROOT = Path(__file__).parent.parent
CONF_PATH = ROOT / "config" / "bsky.yaml"
SEEN_PATH = ROOT / "data" / "bsky_seen.json"
API = "https://api.fxbsky.app/2"

# 默认账号：都实测能取到近期帖子（2026-12 验证）。
DEFAULTS = {
    "enabled": True,
    "users": [
        "simonwillison.net",
        "karpathy.bsky.social",
        "andrewng.bsky.social",
        "emollick.bsky.social",
        "natolambert.bsky.social",
    ],
    "per_user": 8,
    "min_likes": 5,
    "min_chars": 20,
    "window_hours": 72,
    "use_proxy": False,
}


def conf() -> dict:
    data = dict(DEFAULTS)
    if CONF_PATH.exists():
        try:
            data.update(yaml.safe_load(CONF_PATH.read_text(encoding="utf-8")) or {})
        except Exception:
            pass
    data["users"] = [str(u).lstrip("@").strip() for u in (data.get("users") or []) if str(u).strip()]
    return data


def is_enabled() -> bool:
    c = conf()
    return bool(c["enabled"] and c["users"])


def _load_seen() -> dict:
    if not SEEN_PATH.exists():
        return {}
    try:
        return json.loads(SEEN_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_seen(seen: dict) -> None:
    cutoff = (datetime.now(timezone.utc) - timedelta(days=45)).strftime("%Y-%m-%d")
    trimmed = {k: v for k, v in seen.items() if v >= cutoff}
    SEEN_PATH.parent.mkdir(exist_ok=True)
    SEEN_PATH.write_text(json.dumps(trimmed, ensure_ascii=False), encoding="utf-8")


def _parse_time(raw: str | None) -> datetime | None:
    if not raw:
        return None
    try:
        dt = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except (TypeError, ValueError):
        return None


def _headline(text: str) -> str:
    """取第一行非链接文字作标题，去掉 URL，截断 90 字。"""
    for ln in (text or "").splitlines():
        ln = re.sub(r"https?://\S+", "", ln).strip()
        if ln:
            return ln[:90]
    return "（无正文）"


def fetch() -> list[Item]:
    c = conf()
    if not c["enabled"] or not c["users"]:
        return []

    seen = _load_seen()
    cutoff = datetime.now(timezone.utc) - timedelta(hours=int(c["window_hours"]))
    items: list[Item] = []
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    for user in c["users"]:
        try:
            data = get_json(
                f"{API}/profile/{user}/statuses?count={int(c['per_user']) * 2}",
                use_proxy=bool(c["use_proxy"]),
                timeout=30,
            )
        except Exception as e:
            print(f"  [bsky] @{user} 抓取失败: {type(e).__name__}: {str(e)[:60]}")
            continue

        kept = 0
        for t in (data.get("results") or []):
            tid = str(t.get("id") or "")
            if not tid or tid in seen:
                continue
            created = _parse_time(t.get("created_at"))
            if created and created < cutoff:
                continue
            if int(t.get("likes") or 0) < int(c["min_likes"]):
                continue
            if t.get("replying_to"):  # 跳过回复
                continue

            text = str(t.get("text") or "")
            if len(re.sub(r"https?://\S+", "", text).strip()) < int(c.get("min_chars", 0)):
                continue

            author = (t.get("author") or {})
            screen = str(author.get("screen_name") or user)
            items.append(
                Item(
                    source="bsky",
                    layer="social",
                    region="overseas",
                    title=_headline(text),
                    url=t.get("url") or f"https://bsky.app/profile/{screen}",
                    published=created.astimezone(timezone.utc).isoformat(timespec="seconds") if created else "",
                    summary=text[:280],
                    heat=float(t.get("likes") or 0),
                    lang=str(t.get("lang") or "en"),
                    author=screen,
                    extra={
                        "bsky_id": tid,
                        "likes": t.get("likes"),
                        "reposts": t.get("reposts"),
                        "replies": t.get("replies"),
                    },
                )
            )
            seen[tid] = today
            kept += 1
            if kept >= int(c["per_user"]):
                break

    _save_seen(seen)
    return items

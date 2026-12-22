"""InBrief（长话短说）精选源：从 inbrief.info 的公开 Feed API 拉取 AI 资讯。

为什么单独写而不是走 feeds.yaml：它不是 RSS，是 JSON API，且返回的是
「已经过 LLM 筛选 / 双语摘要 / 重要性打分 / 跨源去重」的成品条目——
价值不在原文，而在它的精选与摘要。

接口（见 github.com/frankzch/ai-news-skill 的 references/API.md）：
    GET https://inbrief.info/api/feed/
    ?hours=24&lang=zh&limit=50
    -> {status, tier, count, articles:[{title,summary,long_summary,
        category,source,url,published_at,importance_score}]}

分层（guest 无 key，每类 top2；免费登录 top4；会员全部）：
不给 api_key 也能用，只是每类只回 2 条。要更多就填 api_key（这里从环境变量读）。

限流：429 = IP 层面的防刷/日配额。返回空列表并打印，不阻断整轮采集。
"""

from __future__ import annotations

import os
from datetime import datetime, timezone

from .model import Item
from .net import get_json

API = "https://inbrief.info/api/feed/"
SOURCE_ID = "inbrief"

# 分类 → 中文标签，用于 extra 里保留原始分类
CATEGORY_LABEL = {
    "news": "资讯",
    "opensource": "开源",
    "discussion": "讨论",
    "video": "视频",
    "kol": "KOL",
}


def _iso(value: str) -> str:
    """把 API 的 published_at 归一成项目用的 ISO8601（带时区）。"""
    if not value:
        return ""
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except (TypeError, ValueError):
        return ""


def fetch(hours: int = 24, lang: str = "zh", limit: int = 50,
          use_proxy: bool = False) -> list[Item]:
    """拉一版精选。返回 Item 列表；失败/限流时返回空列表。"""
    params = f"?hours={int(hours)}&lang={lang}&limit={int(limit)}"
    api_key = os.environ.get("INBRIEF_API_KEY", "").strip()
    if api_key:
        params += f"&api_key={api_key}"
    url = API + params
    # inbrief.info 直连偶发 SSL 断（Cloudflare），失败时自动改用本机代理重试一次
    payload = None
    try:
        payload = get_json(url, use_proxy=use_proxy, timeout=25)
    except Exception as e1:
        if not use_proxy:
            try:
                payload = get_json(url, use_proxy=True, timeout=25)
            except Exception as e2:
                print(f"      [inbrief] 拉取失败(直连+代理): "
                      f"{type(e1).__name__} / {type(e2).__name__}")
                return []
        else:
            print(f"      [inbrief] 拉取失败: {type(e1).__name__}: {str(e1)[:60]}")
            return []

    if not isinstance(payload, dict) or payload.get("status") != "success":
        print(f"      [inbrief] 返回异常: {str(payload)[:120]}")
        return []

    tier = payload.get("tier") or "guest"
    articles = payload.get("articles") or []
    items: list[Item] = []
    for a in articles:
        title = str(a.get("title") or "").strip()
        link = str(a.get("url") or "").strip()
        if not title or not link:
            continue
        summary = str(a.get("summary") or "").strip()
        category = str(a.get("category") or "").strip()
        platform = str(a.get("source") or "").strip()
        try:
            importance = float(a.get("importance_score") or 0)
        except (TypeError, ValueError):
            importance = 0.0
        items.append(
            Item(
                source=SOURCE_ID,
                layer="rank",   # 它是「榜单/精选」性质，不是一手源头
                region="overseas",
                title=title,
                url=link,
                published=_iso(str(a.get("published_at") or "")),
                summary=summary[:400],
                lang=lang,
                extra={
                    "inbrief_category": category,
                    "inbrief_category_label": CATEGORY_LABEL.get(category, category),
                    "inbrief_platform": platform,
                    "inbrief_importance": importance,
                    "inbrief_tier": tier,
                },
            )
        )
    print(f"      [inbrief] {len(items)} 条（tier={tier}，分类 "
          f"{sorted({i.extra.get('inbrief_category') for i in items})}）")
    return items

"""agentusecases.ai：每天自动收集"别人怎么用 AI Agent"的实战案例。

2026-12 起站点直连 RSS 已可用（https://agentusecases.ai/feed.xml，60 条），
优先直连解析真 RSS；拿不到时再退回 r.jina.ai 的 markdown 中转（旧方案）。
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from .model import Item
from .net import get_text

FEED = "https://agentusecases.ai/feed.xml"
JINA = "https://r.jina.ai/https://agentusecases.ai/feed.xml"
SEEN = Path(__file__).parent.parent / "data" / "agentcases_seen.json"


def _seen() -> dict:
    try:
        return json.loads(SEEN.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_seen(d: dict) -> None:
    SEEN.parent.mkdir(exist_ok=True)
    SEEN.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")


def _from_jina(text: str) -> list[dict]:
    """旧路径：把 jina 返回的 markdown 化 RSS 解析成条目。"""
    out = []
    for part in re.split(r"^### \[", text, flags=re.M)[1:]:
        m = re.match(r"(.+?)\]\((https://agentusecases\.ai/use-case/[^)]+)\)\s*\n(.*)", part, re.S)
        if not m:
            continue
        lines = [ln.strip() for ln in m.group(3).splitlines() if ln.strip()]
        published = ""
        for ln in lines[:6]:
            dm = re.search(r"(\w{3}, \d{2} \w{3} \d{4} \d{2}:\d{2}:\d{2} GMT)", ln)
            if dm:
                try:
                    published = datetime.strptime(
                        dm.group(1), "%a, %d %b %Y %H:%M:%S %Z"
                    ).replace(tzinfo=timezone.utc).isoformat(timespec="seconds")
                except Exception:
                    pass
                break
        out.append({"title": m.group(1).strip(), "link": m.group(2).strip(),
                    "summary": lines[0] if lines else "", "published": published})
    return out


def fetch(limit: int = 10) -> list[Item]:
    rows: list[dict] = []
    try:
        from .sources import parse_feed  # 延迟导入，避免循环依赖

        rows = parse_feed(get_text(FEED, timeout=30))
    except Exception as e:
        print(f"  [agentcases] 直连失败转 jina: {type(e).__name__}: {str(e)[:40]}")
        try:
            rows = _from_jina(get_text(JINA, use_proxy=True, timeout=90))
        except Exception as e2:
            print(f"  [agentcases] jina 也失败: {type(e2).__name__}: {str(e2)[:40]}")
            return []

    seen = _seen()
    items: list[Item] = []
    for d in rows:
        url = (d.get("link") or "").strip()
        title = (d.get("title") or "").strip()
        if not url or not title or url in seen:
            continue
        items.append(
            Item(
                source="agentcases",
                layer="broad",
                region="overseas",
                title=title[:120],
                url=url,
                published=d.get("published") or "",
                summary=(d.get("summary") or "")[:240],
                lang="en",
            )
        )
        if len(items) >= limit:
            break

    for it in items:
        seen[it.url] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    _save_seen(seen)
    return items


if __name__ == "__main__":
    import sys

    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    for it in fetch():
        print(f"{it.published[:16]} | {it.title[:70]}")

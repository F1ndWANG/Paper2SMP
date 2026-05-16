from __future__ import annotations

import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from ..models import PaperMeta


class HFPapersCollector:
    endpoint = "https://huggingface.co/papers"

    def search_daily(self, query: str = "", max_results: int = 50) -> list[PaperMeta]:
        url = self.endpoint
        if query:
            url = f"{self.endpoint}?{urllib.parse.urlencode({'q': query})}"
        request = urllib.request.Request(url, headers={"User-Agent": "Paper2Wechat/0.1"})
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                html = response.read().decode("utf-8", errors="replace")
        except Exception:
            return []
        papers: list[PaperMeta] = []
        seen: set[str] = set()
        for href, title in re.findall(r'<a[^>]+href="(/papers/[^"]+)"[^>]*>(.*?)</a>', html, flags=re.IGNORECASE | re.DOTALL):
            clean_title = re.sub(r"<[^>]+>", " ", title)
            clean_title = " ".join(clean_title.split())
            if not clean_title or href in seen:
                continue
            seen.add(href)
            paper_id = href.rstrip("/").split("/")[-1]
            papers.append(
                PaperMeta(
                    paper_id=f"hf:{paper_id}",
                    title=clean_title,
                    authors=[],
                    abstract="",
                    source="hf_papers",
                    url=f"https://huggingface.co{href}",
                    pdf_url=None,
                    published_at=datetime.now(timezone.utc).isoformat(),
                    updated_at=None,
                    categories=[],
                    keywords=[query] if query else [],
                )
            )
            if len(papers) >= max_results:
                break
        return papers

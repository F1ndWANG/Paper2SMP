from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from ..models import PaperMeta


class OpenReviewCollector:
    endpoint = "https://api2.openreview.net/notes/search"

    def search(
        self,
        venue: str | None = None,
        year: int | None = None,
        query: str = "",
        max_results: int = 50,
    ) -> list[PaperMeta]:
        if not query:
            return []
        params = {"term": query, "limit": str(max_results)}
        url = f"{self.endpoint}?{urllib.parse.urlencode(params)}"
        try:
            with urllib.request.urlopen(url, timeout=20) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except Exception:
            return []
        notes = payload.get("notes") or payload.get("results") or []
        papers: list[PaperMeta] = []
        for note in notes[:max_results]:
            content = note.get("content") or {}
            title = self._content_value(content, "title")
            abstract = self._content_value(content, "abstract")
            authors = self._content_value(content, "authors") or []
            if isinstance(authors, str):
                authors = [authors]
            paper_id = f"openreview:{note.get('id') or note.get('forum')}"
            if not title or paper_id == "openreview:None":
                continue
            forum = note.get("forum") or note.get("id")
            papers.append(
                PaperMeta(
                    paper_id=paper_id,
                    title=title,
                    authors=authors,
                    abstract=abstract,
                    source="openreview",
                    url=f"https://openreview.net/forum?id={forum}",
                    pdf_url=f"https://openreview.net/pdf?id={forum}" if forum else None,
                    published_at=self._date_from_note(note),
                    updated_at=None,
                    categories=[],
                    keywords=[query],
                    venue=venue,
                )
            )
        return papers

    def _content_value(self, content: dict, key: str):
        value = content.get(key)
        if isinstance(value, dict) and "value" in value:
            return value["value"]
        return value

    def _date_from_note(self, note: dict) -> str:
        millis = note.get("pdate") or note.get("cdate") or note.get("mdate")
        if not millis:
            return ""
        return datetime.fromtimestamp(int(millis) / 1000, tz=timezone.utc).isoformat()

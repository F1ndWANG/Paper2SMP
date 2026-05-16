from __future__ import annotations

import os
import urllib.parse
import urllib.request
import json

from ..models import PaperMeta


class SemanticScholarCollector:
    endpoint = "https://api.semanticscholar.org/graph/v1/paper/search"

    def enrich(self, papers: list[PaperMeta]) -> list[PaperMeta]:
        enriched: list[PaperMeta] = []
        for paper in papers:
            try:
                citation_count = self._lookup_citations(paper.title)
                if citation_count is not None:
                    paper.citation_count = citation_count
            except Exception:
                pass
            enriched.append(paper)
        return enriched

    def _lookup_citations(self, title: str) -> int | None:
        params = {
            "query": title,
            "limit": "1",
            "fields": "citationCount,title",
        }
        url = f"{self.endpoint}?{urllib.parse.urlencode(params)}"
        request = urllib.request.Request(url)
        api_key = os.getenv("SEMANTIC_SCHOLAR_API_KEY")
        if api_key:
            request.add_header("x-api-key", api_key)
        with urllib.request.urlopen(request, timeout=10) as response:
            payload = json.loads(response.read().decode("utf-8"))
        rows = payload.get("data") or []
        if not rows:
            return None
        return rows[0].get("citationCount")


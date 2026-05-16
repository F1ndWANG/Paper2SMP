from __future__ import annotations

import re
from pathlib import Path

from ..config import DATA_DIR
from ..models import PaperMeta
from ..storage import read_json


class Deduplicator:
    def __init__(self, published_index_path: Path | None = None) -> None:
        self.published_index_path = published_index_path or DATA_DIR / "published_index.json"

    def dedupe(self, papers: list[PaperMeta]) -> list[PaperMeta]:
        seen: set[str] = set()
        result: list[PaperMeta] = []
        for paper in papers:
            keys = {paper.paper_id, self._norm_title(paper.title)}
            if paper.pdf_url:
                keys.add(paper.pdf_url)
            if seen.intersection(keys):
                continue
            seen.update(keys)
            result.append(paper)
        return result

    def is_published(self, paper: PaperMeta) -> bool:
        index = read_json(self.published_index_path, {})
        if paper.paper_id in index:
            return True
        normalized = self._norm_title(paper.title)
        return any(self._norm_title(item.get("title", "")) == normalized for item in index.values())

    def _norm_title(self, title: str) -> str:
        return re.sub(r"\W+", "", title.casefold())


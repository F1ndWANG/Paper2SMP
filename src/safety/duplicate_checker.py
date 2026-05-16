from __future__ import annotations

from ..models import PaperMeta
from ..ranking.deduplicator import Deduplicator


class DuplicateChecker:
    def __init__(self) -> None:
        self.deduplicator = Deduplicator()

    def is_duplicate(self, paper_id: str, title: str) -> bool:
        paper = PaperMeta(
            paper_id=paper_id,
            title=title,
            authors=[],
            abstract="",
            source="local",
            url="",
            pdf_url=None,
            published_at="",
            updated_at=None,
            categories=[],
            keywords=[],
        )
        return self.deduplicator.is_published(paper)


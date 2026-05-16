from __future__ import annotations

from pathlib import Path

from ..config import DATA_DIR
from ..models import ArticleDraft, PublishReport
from ..storage import read_json, utc_now_iso, write_json


class PublishedIndex:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or DATA_DIR / "published_index.json"

    def mark(self, article: ArticleDraft, report: PublishReport) -> None:
        index = read_json(self.path, {})
        index[article.paper_id] = {
            "title": article.title,
            "published_at": report.published_at or utc_now_iso(),
            "wechat_publish_id": report.publish_id,
            "draft_media_id": report.draft_media_id,
            "article_url": report.article_url,
            "source_url": article.source_url,
        }
        write_json(self.path, index)


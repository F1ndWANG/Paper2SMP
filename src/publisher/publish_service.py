from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from ..config import DATA_DIR
from ..config import CONFIG_DIR, load_yaml
from ..models import ArticleDraft, PublishReport
from ..storage import write_json
from .published_index import PublishedIndex
from .status_monitor import StatusMonitor
from .wechat_client import WechatClient


class PublishService:
    def __init__(self, client: WechatClient) -> None:
        self.client = client
        publish_config = load_yaml(CONFIG_DIR / "publish.yaml").get("wechat", {})
        self.monitor = StatusMonitor(
            client,
            max_poll_times=int(publish_config.get("max_poll_times", 10)),
            poll_interval_seconds=int(publish_config.get("poll_interval_seconds", 30)),
        )
        self.index = PublishedIndex()

    def publish(self, article: ArticleDraft, draft_media_id: str, do_publish: bool) -> PublishReport:
        publish_id = None
        article_url = None
        status = "draft_created"
        error = None
        if do_publish:
            try:
                publish_id = self.client.publish_draft(draft_media_id)
                status_payload = self.monitor.wait(publish_id)
                status = status_payload.get("status", "submitted")
                article_url = self._extract_article_url(status_payload)
            except Exception as exc:
                status = "failed"
                error = str(exc)
        path = DATA_DIR / "publish_logs" / f"{article.paper_id.replace(':', '-')}.json"
        report = PublishReport(
            paper_id=article.paper_id,
            article_title=article.title,
            status=status,
            draft_media_id=draft_media_id,
            publish_id=publish_id,
            article_url=article_url,
            published_at=datetime.now(timezone.utc).isoformat() if status == "success" else None,
            log_path=str(path),
            error=error,
        )
        write_json(Path(path), report.to_dict())
        if report.status == "success" and not self.client.dry_run:
            self.index.mark(article, report)
        return report

    def _extract_article_url(self, payload: dict) -> str | None:
        if payload.get("article_url"):
            return payload["article_url"]
        article_detail = payload.get("article_detail") or {}
        item = article_detail.get("item")
        if isinstance(item, list) and item:
            return item[0].get("article_url")
        return None

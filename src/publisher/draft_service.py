from __future__ import annotations

from ..models import ArticleDraft
from .asset_uploader import AssetUploader
from .wechat_client import WechatClient


class DraftService:
    def __init__(self, client: WechatClient) -> None:
        self.client = client

    def create(self, article: ArticleDraft, html: str, cover_media_id: str) -> str:
        html = AssetUploader(self.client).replace_local_images(html)
        payload = {
            "articles": [
                {
                    "title": article.title[:64],
                    "author": article.author,
                    "digest": article.digest[:120],
                    "content": html,
                    "content_source_url": article.source_url,
                    "thumb_media_id": cover_media_id,
                    "show_cover_pic": 1,
                    "need_open_comment": 1,
                    "only_fans_can_comment": 0,
                }
            ]
        }
        return self.client.create_draft(payload)

    def update(self, article: ArticleDraft, html: str, cover_media_id: str, media_id: str, index: int = 0) -> dict:
        html = AssetUploader(self.client).replace_local_images(html)
        payload = {
            "media_id": media_id,
            "index": index,
            "articles": {
                "title": article.title[:64],
                "author": article.author,
                "digest": article.digest[:120],
                "content": html,
                "content_source_url": article.source_url,
                "thumb_media_id": cover_media_id,
                "show_cover_pic": 1,
                "need_open_comment": 1,
                "only_fans_can_comment": 0,
            },
        }
        return self.client.update_draft(payload)

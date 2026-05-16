from src.models import ArticleDraft
from src.publisher.draft_service import DraftService


class FakeWechatClient:
    def __init__(self):
        self.payload = None

    def upload_inline_image(self, image_path: str) -> str:
        return image_path

    def update_draft(self, payload: dict) -> dict:
        self.payload = payload
        return {"errcode": 0, "errmsg": "ok"}


def test_update_payload_replaces_single_article():
    client = FakeWechatClient()
    article = ArticleDraft(
        paper_id="paper-1",
        title="Title",
        digest="Digest",
        author="Author",
        markdown="",
        html=None,
        cover_path=None,
        source_url="https://example.com",
        word_count=100,
    )

    response = DraftService(client).update(article, "<p>Body</p>", "cover-id", "draft-id")

    assert response["errcode"] == 0
    assert client.payload["media_id"] == "draft-id"
    assert client.payload["index"] == 0
    assert client.payload["articles"]["thumb_media_id"] == "cover-id"
    assert client.payload["articles"]["content"] == "<p>Body</p>"

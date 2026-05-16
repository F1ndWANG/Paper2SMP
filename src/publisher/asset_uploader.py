from __future__ import annotations

import re
from pathlib import Path

from .wechat_client import WechatClient


class AssetUploader:
    def __init__(self, client: WechatClient) -> None:
        self.client = client

    def replace_local_images(self, html: str) -> str:
        def replace(match: re.Match[str]) -> str:
            prefix, src, suffix = match.group(1), match.group(2), match.group(3)
            if src.startswith(("http://", "https://", "data:")):
                return match.group(0)
            path = Path(src)
            if not path.exists():
                return match.group(0)
            uploaded_url = self.client.upload_inline_image(str(path))
            return f'{prefix}{uploaded_url}{suffix}'

        return re.sub(r'(<img\b[^>]*\bsrc=["\'])([^"\']+)(["\'][^>]*>)', replace, html, flags=re.IGNORECASE)

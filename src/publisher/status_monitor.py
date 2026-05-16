from __future__ import annotations

import time

from .wechat_client import WechatClient


class StatusMonitor:
    def __init__(self, client: WechatClient, max_poll_times: int = 10, poll_interval_seconds: int = 30) -> None:
        self.client = client
        self.max_poll_times = max_poll_times
        self.poll_interval_seconds = poll_interval_seconds

    def wait(self, publish_id: str) -> dict:
        latest = {"publish_id": publish_id, "status": "submitted"}
        for index in range(self.max_poll_times):
            latest = self.client.get_publish_status(publish_id)
            if latest.get("status") in {"success", "failed"}:
                return latest
            if index < self.max_poll_times - 1:
                time.sleep(self.poll_interval_seconds)
        return latest

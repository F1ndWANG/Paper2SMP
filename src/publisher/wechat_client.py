from __future__ import annotations

import json
import mimetypes
import os
import time
import urllib.parse
import urllib.request
from urllib.error import HTTPError, URLError
from pathlib import Path
from uuid import uuid4


class WechatClient:
    token_endpoint = "https://api.weixin.qq.com/cgi-bin/token"
    api_root = "https://api.weixin.qq.com/cgi-bin"

    def __init__(self, appid: str | None = None, appsecret: str | None = None, dry_run: bool | None = None) -> None:
        self.appid = appid or os.getenv("WECHAT_APPID")
        self.appsecret = appsecret or os.getenv("WECHAT_APPSECRET")
        env_dry_run = os.getenv("PAPER2WECHAT_DRY_RUN", "true").lower() in {"1", "true", "yes"}
        self.dry_run = env_dry_run if dry_run is None else dry_run
        self._token: str | None = None
        self._token_expires_at = 0.0
        self.max_retries = 2

    @property
    def configured(self) -> bool:
        return bool(self.appid and self.appsecret)

    def get_access_token(self) -> str:
        if self.dry_run:
            return "dry-run-token"
        if not self.configured:
            raise RuntimeError("WECHAT_APPID and WECHAT_APPSECRET are required.")
        if self._token and time.time() < self._token_expires_at - 120:
            return self._token
        params = {
            "grant_type": "client_credential",
            "appid": self.appid,
            "secret": self.appsecret,
        }
        url = f"{self.token_endpoint}?{urllib.parse.urlencode(params)}"
        payload = self._get_json(url)
        token = payload.get("access_token")
        if not token:
            raise RuntimeError(f"WeChat token error: {payload}")
        self._token = token
        self._token_expires_at = time.time() + int(payload.get("expires_in", 7200))
        return token

    def upload_cover_image(self, image_path: str) -> str:
        if self.dry_run:
            return "dry_run_thumb_media_id"
        token = self.get_access_token()
        url = f"{self.api_root}/material/add_material?access_token={urllib.parse.quote(token)}&type=thumb"
        payload = self._multipart_upload(url, "media", Path(image_path))
        self._raise_for_wechat_error(payload, "cover upload")
        media_id = payload.get("media_id") or payload.get("thumb_media_id")
        if not media_id:
            raise RuntimeError(f"WeChat cover upload error: {payload}")
        return media_id

    def upload_inline_image(self, image_path: str) -> str:
        if self.dry_run:
            return image_path
        token = self.get_access_token()
        url = f"{self.api_root}/media/uploadimg?access_token={urllib.parse.quote(token)}"
        payload = self._multipart_upload(url, "media", Path(image_path))
        self._raise_for_wechat_error(payload, "inline image upload")
        uploaded_url = payload.get("url")
        if not uploaded_url:
            raise RuntimeError(f"WeChat inline image upload error: {payload}")
        return uploaded_url

    def create_draft(self, article: dict) -> str:
        if self.dry_run:
            return "dry_run_draft_media_id"
        token = self.get_access_token()
        payload = self._post_json(f"{self.api_root}/draft/add?access_token={urllib.parse.quote(token)}", article)
        self._raise_for_wechat_error(payload, "create draft")
        media_id = payload.get("media_id")
        if not media_id:
            raise RuntimeError(f"WeChat create draft error: {payload}")
        return media_id

    def update_draft(self, payload: dict) -> dict:
        if self.dry_run:
            return {"errcode": 0, "errmsg": "ok"}
        token = self.get_access_token()
        response = self._post_json(
            f"{self.api_root}/draft/update?access_token={urllib.parse.quote(token)}",
            payload,
        )
        self._raise_for_wechat_error(response, "update draft")
        return response

    def delete_draft(self, media_id: str) -> dict:
        if self.dry_run:
            return {"errcode": 0, "errmsg": "ok"}
        token = self.get_access_token()
        response = self._post_json(
            f"{self.api_root}/draft/delete?access_token={urllib.parse.quote(token)}",
            {"media_id": media_id},
        )
        self._raise_for_wechat_error(response, "delete draft")
        return response

    def publish_draft(self, media_id: str) -> str:
        if self.dry_run:
            return "dry_run_publish_id"
        token = self.get_access_token()
        payload = self._post_json(
            f"{self.api_root}/freepublish/submit?access_token={urllib.parse.quote(token)}",
            {"media_id": media_id},
        )
        self._raise_for_wechat_error(payload, "publish")
        publish_id = payload.get("publish_id")
        if not publish_id:
            raise RuntimeError(f"WeChat publish error: {payload}")
        return publish_id

    def get_publish_status(self, publish_id: str) -> dict:
        if self.dry_run:
            return {"publish_id": publish_id, "status": "success"}
        token = self.get_access_token()
        payload = self._post_json(
            f"{self.api_root}/freepublish/get?access_token={urllib.parse.quote(token)}",
            {"publish_id": publish_id},
        )
        self._raise_for_wechat_error(payload, "publish status")
        publish_status = payload.get("publish_status")
        normalized = {
            0: "submitted",
            1: "publishing",
            2: "success",
            3: "failed",
        }.get(publish_status, payload.get("status", "unknown"))
        payload["status"] = normalized
        return payload

    def _get_json(self, url: str) -> dict:
        return self._request_json(urllib.request.Request(url, method="GET"), timeout=20)

    def _post_json(self, url: str, payload: dict) -> dict:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json; charset=utf-8"},
            method="POST",
        )
        return self._request_json(request, timeout=30)

    def _multipart_upload(self, url: str, field_name: str, file_path: Path) -> dict:
        if not file_path.exists():
            raise FileNotFoundError(file_path)
        boundary = f"----Paper2Wechat{uuid4().hex}"
        mime_type = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
        header = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{field_name}"; filename="{file_path.name}"\r\n'
            f"Content-Type: {mime_type}\r\n\r\n"
        ).encode("utf-8")
        footer = f"\r\n--{boundary}--\r\n".encode("utf-8")
        body = header + file_path.read_bytes() + footer
        request = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
            method="POST",
        )
        return self._request_json(request, timeout=60)

    def _request_json(self, request: urllib.request.Request, timeout: int) -> dict:
        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                with urllib.request.urlopen(request, timeout=timeout) as response:
                    return json.loads(response.read().decode("utf-8"))
            except HTTPError as exc:
                body = exc.read().decode("utf-8", errors="replace")
                try:
                    payload = json.loads(body)
                except json.JSONDecodeError:
                    payload = {"http_status": exc.code, "body": body}
                self._raise_for_wechat_error(payload, "http")
                raise RuntimeError(payload) from exc
            except (URLError, TimeoutError) as exc:
                last_error = exc
                if attempt < self.max_retries:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                break
        raise RuntimeError(f"WeChat request failed after retries: {last_error}")

    def _raise_for_wechat_error(self, payload: dict, action: str) -> None:
        errcode = payload.get("errcode")
        if errcode in (None, 0):
            return
        errmsg = payload.get("errmsg", "")
        hints = {
            40001: "AppSecret 错误或 access_token 无效",
            40013: "AppID 无效",
            40164: "调用接口的 IP 未加入公众号后台白名单",
            41001: "缺少 access_token",
            45009: "接口调用频率超过限制",
            48001: "公众号未获得该接口权限",
            88000: "草稿或发布能力受限，请检查公众号类型和权限",
        }
        hint = hints.get(errcode, "请查看微信公众平台接口返回码说明")
        raise RuntimeError(f"WeChat {action} error {errcode}: {errmsg}. {hint}.")

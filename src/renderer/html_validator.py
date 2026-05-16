from __future__ import annotations

import re
from pathlib import Path


class HtmlValidator:
    def validate(self, html: str) -> dict:
        issues = []
        if not html.strip():
            issues.append({"level": "error", "message": "HTML is empty"})
        for match in re.finditer(r"(?:src|href)=[\"']([^\"']+)[\"']", html):
            value = match.group(1)
            if self._is_local_path(value):
                path = Path(value)
                level = "warning" if path.exists() else "error"
                issues.append(
                    {
                        "level": level,
                        "message": "HTML contains local asset path; it must be uploaded before final WeChat content is submitted",
                        "path": value,
                    }
                )
        if re.search(r"(^|\n)#{1,6}\s+", html):
            issues.append({"level": "warning", "message": "Possible Markdown heading remains"})
        return {"passed": not any(issue["level"] == "error" for issue in issues), "issues": issues}

    def _is_local_path(self, value: str) -> bool:
        if value.startswith(("http://", "https://", "data:", "weixin://")):
            return False
        return value.startswith((".", "/", "\\")) or bool(re.match(r"^[A-Za-z]:[\\/]", value))

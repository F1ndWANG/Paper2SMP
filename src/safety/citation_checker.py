from __future__ import annotations

import re


class CitationChecker:
    def check(self, text: str, source_url: str = "") -> dict:
        issues = []
        links = re.findall(r"https?://[^\s)>\"]+", text)
        if source_url and source_url not in text:
            issues.append({"level": "warning", "message": "文章未包含论文原始链接。"})
        if not links:
            issues.append({"level": "error", "message": "文章缺少任何外部引用链接。"})
        return {"passed": not any(issue["level"] == "error" for issue in issues), "issues": issues, "links": links}

from __future__ import annotations

import re


class CopyrightChecker:
    def check(self, text: str) -> dict:
        issues = []
        quote_blocks = re.findall(r"(?m)^>\s+(.+)$", text)
        long_quotes = [quote for quote in quote_blocks if len(quote.split()) > 45 or len(quote) > 260]
        if long_quotes:
            issues.append({"level": "error", "message": "文章存在过长引用块，可能触发版权风险。"})
        english_paragraphs = [
            paragraph
            for paragraph in re.split(r"\n{2,}", text)
            if len(paragraph) > 500
            and not paragraph.lstrip().startswith("- ")
            and len(re.findall(r"[A-Za-z]", paragraph)) > len(paragraph) * 0.65
        ]
        if english_paragraphs:
            issues.append({"level": "warning", "message": "文章存在较长英文段落，建议确认不是原文大段复制。"})
        return {"passed": not any(issue["level"] == "error" for issue in issues), "issues": issues}

from __future__ import annotations

import re

from ..models import ArticleDraft, ParsedPaper


class FactChecker:
    def check(self, article: ArticleDraft, paper: ParsedPaper) -> dict:
        issues = []
        source_text = " ".join(
            [
                paper.title,
                paper.abstract,
                paper.introduction,
                paper.method,
                paper.experiments,
                paper.ablation,
                paper.limitations,
                paper.conclusion,
            ]
        ).lower()
        numbers = sorted(set(re.findall(r"\b\d+(?:\.\d+)?%?\b", article.markdown)))
        unchecked_numbers = [number for number in numbers if number.lower() not in source_text]
        if len(unchecked_numbers) > 8:
            issues.append(
                {
                    "level": "warning",
                    "message": "文章包含较多未能在解析文本中直接匹配的数字，建议人工复核。",
                    "numbers": unchecked_numbers[:12],
                }
            )
        if self._normalize_title(paper.title) not in self._normalize_title(article.markdown):
            issues.append({"level": "error", "message": "文章未包含论文标题。"})
        return {
            "passed": not any(issue["level"] == "error" for issue in issues),
            "issues": issues,
            "unchecked_numbers": unchecked_numbers[:20],
        }

    def _normalize_title(self, value: str) -> str:
        value = value.casefold()
        value = value.replace("–", "-").replace("—", "-")
        value = re.sub(r"-{2,}", "-", value)
        value = re.sub(r"\s+", " ", value)
        return value.strip()

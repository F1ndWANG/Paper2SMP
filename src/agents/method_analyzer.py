from __future__ import annotations

from textwrap import shorten

from ..models import ParsedPaper


class MethodAnalyzer:
    def analyze(self, paper: ParsedPaper) -> str:
        source = paper.method or paper.introduction or paper.abstract
        text = " ".join(source.split())
        if not text:
            return "未能从 PDF 中解析到完整方法章节，建议人工复核原文。"
        return shorten(text, width=1800, placeholder="...")

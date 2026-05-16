from __future__ import annotations

from textwrap import shorten

from ..models import ParsedPaper


class ExperimentAnalyzer:
    def analyze(self, paper: ParsedPaper) -> str:
        source = paper.experiments or paper.ablation
        if not source:
            return "未能解析到明确的实验章节。发布前建议检查论文中的 benchmark、baseline、消融实验和失败案例。"
        return shorten(" ".join(source.split()), width=1800, placeholder="...")

from __future__ import annotations

import math
import re
from typing import Any

from ..config import CONFIG_DIR, load_yaml
from ..models import PaperMeta, PaperScore
from .deduplicator import Deduplicator


class PaperScorer:
    def __init__(self, config: dict[str, Any] | None = None, deduplicator: Deduplicator | None = None) -> None:
        self.config = config or load_yaml(CONFIG_DIR / "scoring.yaml").get("paper_scoring", {})
        self.deduplicator = deduplicator or Deduplicator()

    def score(self, paper: PaperMeta) -> PaperScore:
        text = f"{paper.title}\n{paper.abstract}".casefold()
        reasons: list[str] = []
        frontier = self._keyword_score(text, self.config.get("boost_keywords", []), 58, 96)
        if frontier >= 80:
            reasons.append("命中前沿方向关键词")
        method = self._signal_score(text, ["method", "framework", "algorithm", "training", "optimization", "architecture"], 55, 92)
        if method >= 78:
            reasons.append("摘要中包含明确的方法或训练信号")
        experiment = self._signal_score(text, ["experiment", "benchmark", "baseline", "evaluation", "ablation", "dataset"], 48, 90)
        if experiment >= 75:
            reasons.append("摘要中出现实验、基准或消融相关信号")
        readability = min(92, max(45, 95 - len(paper.abstract) / 80))
        if 900 <= len(paper.abstract) <= 2200:
            readability += 4
        fit = self._signal_score(text, ["large language model", "llm", "reasoning", "agent", "multimodal", "rag", "diffusion"], 55, 94)
        if fit >= 80:
            reasons.append("适合转化为大模型算法公众号精读")

        penalties = 0.0
        if not paper.pdf_url:
            penalties += abs(self.config.get("penalty_rules", {}).get("no_pdf", -30))
            reasons.append("缺少 PDF 链接，降低自动化解析可信度")
        if self.deduplicator.is_published(paper):
            penalties += 100
            reasons.append("已在发布索引中出现")
        if paper.citation_count:
            citation_boost = min(6, math.log10(max(1, paper.citation_count)) * 2)
            frontier += citation_boost
            reasons.append(f"Semantic Scholar 引用数信号：{paper.citation_count}")

        weights = self.config.get("weights", {})
        total = (
            frontier * weights.get("frontier_score", 0.30)
            + method * weights.get("method_score", 0.25)
            + experiment * weights.get("experiment_score", 0.20)
            + readability * weights.get("readability_score", 0.15)
            + fit * weights.get("account_fit_score", 0.10)
            - penalties
        )
        total = round(max(0, min(100, total)), 2)
        if not reasons:
            reasons.append("基础相关性达标，但缺少强传播信号")
        return PaperScore(
            paper_id=paper.paper_id,
            frontier_score=round(frontier, 2),
            method_score=round(method, 2),
            experiment_score=round(experiment, 2),
            readability_score=round(readability, 2),
            account_fit_score=round(fit, 2),
            total_score=total,
            reasons=reasons,
        )

    def rank(self, papers: list[PaperMeta], top_k: int = 5) -> list[tuple[PaperMeta, PaperScore]]:
        scored = [(paper, self.score(paper)) for paper in papers]
        scored.sort(key=lambda row: row[1].total_score, reverse=True)
        return scored[:top_k]

    def _keyword_score(self, text: str, keywords: list[str], base: float, cap: float) -> float:
        hits = sum(1 for keyword in keywords if keyword.casefold() in text)
        return min(cap, base + hits * 7)

    def _signal_score(self, text: str, signals: list[str], base: float, cap: float) -> float:
        hits = sum(1 for signal in signals if re.search(rf"\b{re.escape(signal.casefold())}\b", text))
        return min(cap, base + hits * 8)


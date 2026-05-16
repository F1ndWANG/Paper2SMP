from __future__ import annotations

from pathlib import Path

from ..config import CONFIG_DIR, load_yaml
from ..models import ArticleDraft, ParsedPaper, QualityReport
from ..agents.fact_checker import FactChecker
from .citation_checker import CitationChecker
from .copyright_checker import CopyrightChecker
from .duplicate_checker import DuplicateChecker
from .sensitive_checker import SensitiveChecker


class QualityGate:
    def __init__(self) -> None:
        config = load_yaml(CONFIG_DIR / "publish.yaml")
        self.config = config.get("quality_gate", {})
        self.duplicate_checker = DuplicateChecker()
        self.sensitive_checker = SensitiveChecker()
        self.fact_checker = FactChecker()
        self.citation_checker = CitationChecker()
        self.copyright_checker = CopyrightChecker()

    def check(self, article: ArticleDraft, paper: ParsedPaper, article_path: Path | str = "") -> QualityReport:
        issues: list[dict] = []
        duplicate = self.duplicate_checker.is_duplicate(article.paper_id, article.title)
        sensitive_terms = self.sensitive_checker.matches(article.markdown)
        sensitive = bool(sensitive_terms)
        fact = self.fact_checker.check(article, paper)
        citation = self.citation_checker.check(article.markdown, article.source_url)
        copyright_report = self.copyright_checker.check(article.markdown)
        fact_score = 90 if fact["passed"] else 65
        citation_score = 90 if citation["passed"] else 60
        format_score = 92 if article.word_count >= 600 else 68
        issues.extend(fact["issues"])
        issues.extend(citation["issues"])
        issues.extend(copyright_report["issues"])
        total_score = round(fact_score * 0.35 + citation_score * 0.25 + format_score * 0.40, 2)
        if duplicate:
            issues.append({"level": "error", "message": "Paper already exists in published index"})
        if sensitive:
            issues.append({"level": "error", "message": "Sensitive or absolute wording risk detected", "terms": sensitive_terms})
        if format_score < self.config.get("min_format_score", 70):
            issues.append({"level": "warning", "message": "Article is shorter than expected"})
        passed = (
            total_score >= self.config.get("min_total_score", 70)
            and fact_score >= self.config.get("min_fact_score", 70)
            and citation_score >= self.config.get("min_citation_score", 70)
            and format_score >= self.config.get("min_format_score", 70)
            and copyright_report["passed"]
            and not (duplicate and self.config.get("reject_if_duplicate", True))
            and not (sensitive and self.config.get("reject_if_sensitive_risk", True))
        )
        return QualityReport(
            paper_id=article.paper_id,
            article_path=str(article_path),
            passed=passed,
            total_score=total_score,
            fact_score=fact_score,
            citation_score=citation_score,
            format_score=format_score,
            duplicate=duplicate,
            sensitive_risk=sensitive,
            issues=issues,
        )

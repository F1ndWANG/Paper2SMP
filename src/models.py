from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Optional


@dataclass
class PaperMeta:
    paper_id: str
    title: str
    authors: list[str]
    abstract: str
    source: str
    url: str
    pdf_url: Optional[str]
    published_at: str
    updated_at: Optional[str]
    categories: list[str]
    keywords: list[str]
    venue: Optional[str] = None
    code_url: Optional[str] = None
    citation_count: Optional[int] = None

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "PaperMeta":
        return cls(**payload)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class PaperScore:
    paper_id: str
    frontier_score: float
    method_score: float
    experiment_score: float
    readability_score: float
    account_fit_score: float
    total_score: float
    reasons: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ParsedPaper:
    paper_id: str
    title: str
    abstract: str
    introduction: str = ""
    related_work: str = ""
    method: str = ""
    experiments: str = ""
    ablation: str = ""
    limitations: str = ""
    conclusion: str = ""
    figures: list[dict[str, Any]] = field(default_factory=list)
    tables: list[dict[str, Any]] = field(default_factory=list)
    references: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class PaperAnalysis:
    paper_id: str
    problem: str
    method: str
    experiments: str
    innovations: list[str]
    limitations: list[str]
    practice_insights: list[str]
    interview_questions: list[str]
    evidence: list[dict[str, str]]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ArticleDraft:
    paper_id: str
    title: str
    digest: str
    author: str
    markdown: str
    html: Optional[str]
    cover_path: Optional[str]
    source_url: str
    word_count: int

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "ArticleDraft":
        return cls(**payload)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class QualityReport:
    paper_id: str
    article_path: str
    passed: bool
    total_score: float
    fact_score: float
    citation_score: float
    format_score: float
    duplicate: bool
    sensitive_risk: bool
    issues: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class PublishReport:
    paper_id: str
    article_title: str
    status: str
    draft_media_id: Optional[str]
    publish_id: Optional[str]
    article_url: Optional[str]
    published_at: Optional[str]
    log_path: str
    error: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

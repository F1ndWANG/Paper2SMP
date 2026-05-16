from src.agents.fact_checker import FactChecker
from src.models import ArticleDraft, ParsedPaper


def test_fact_checker_accepts_normalized_dash_variants_in_title():
    article = ArticleDraft(
        paper_id="paper-1",
        title="Example",
        digest="",
        author="",
        markdown="OpenDeepThink: Parallel Reasoning via Bradley-Terry Aggregation",
        html=None,
        cover_path=None,
        source_url="",
        word_count=10,
    )
    paper = ParsedPaper(
        paper_id="paper-1",
        title="OpenDeepThink: Parallel Reasoning via Bradley--Terry Aggregation",
        abstract="",
    )

    result = FactChecker().check(article, paper)

    assert result["passed"]

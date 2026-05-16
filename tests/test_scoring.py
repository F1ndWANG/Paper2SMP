from src.models import PaperMeta
from src.ranking.scorer import PaperScorer


def test_scorer_prefers_relevant_llm_paper(tmp_path):
    paper = PaperMeta(
        paper_id="arxiv:0000.00001",
        title="Reasoning with Large Language Models via Preference Optimization",
        authors=["A"],
        abstract="We present a training method for LLM reasoning with benchmark evaluation and ablation experiments.",
        source="arxiv",
        url="https://arxiv.org/abs/0000.00001",
        pdf_url="https://arxiv.org/pdf/0000.00001.pdf",
        published_at="2026-01-01T00:00:00Z",
        updated_at=None,
        categories=["cs.CL"],
        keywords=[],
    )
    score = PaperScorer().score(paper)
    assert score.total_score >= 70
    assert score.method_score > 60


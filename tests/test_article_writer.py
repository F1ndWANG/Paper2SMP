from src.agents.article_writer import ArticleWriter
from src.models import PaperMeta, PaperScore, ParsedPaper


class DisabledLLMClient:
    configured = False


def _paper() -> PaperMeta:
    return PaperMeta(
        paper_id="paper-1",
        title="A Useful Paper",
        authors=["Alice", "Bob"],
        abstract="This paper studies a useful method for large language models.",
        source="arXiv",
        url="https://example.com/paper",
        pdf_url="https://example.com/paper.pdf",
        published_at="2026-05-01",
        updated_at=None,
        categories=["cs.LG"],
        keywords=[],
    )


def _score() -> PaperScore:
    return PaperScore(
        paper_id="paper-1",
        frontier_score=80,
        method_score=82,
        experiment_score=78,
        readability_score=76,
        account_fit_score=84,
        total_score=80,
        reasons=["命中前沿方向关键词", "摘要中包含明确的方法或训练信号"],
    )


def _parsed() -> ParsedPaper:
    return ParsedPaper(
        paper_id="paper-1",
        title="A Useful Paper",
        abstract="This paper studies a useful method for large language models.",
        method="The method combines retrieval and optimization.",
        figures=[
            {
                "kind": "model_figure_candidate",
                "caption": "Figure 1: Architecture overview.",
                "page_number": 2,
                "image_path": "data/assets/model.png",
            }
        ],
    )


def test_fallback_article_hides_internal_scoring_fields():
    writer = ArticleWriter(llm_client=DisabledLLMClient())

    article = writer.write(_paper(), _score(), _parsed())
    markdown = article.markdown

    assert article.title == "论文精读｜A Useful Paper"
    assert "自动评分" not in markdown
    assert "评分理由" not in markdown
    assert "命中前沿方向关键词" not in markdown
    assert "研究问题、方法机制、实验依据" in article.digest
    assert "问题定义、方法设计、实验验证" in markdown


def test_model_figure_injection_outputs_image_only():
    writer = ArticleWriter(llm_client=DisabledLLMClient())

    markdown = writer.write(_paper(), _score(), _parsed()).markdown

    assert "![论文模型图](data/assets/model.png)" in markdown
    assert "自动渲染的模型图候选页" not in markdown


def test_publish_text_strips_preface_and_shortens_long_quotes():
    writer = ArticleWriter(llm_client=DisabledLLMClient())
    text = "好的，下面是文章。\n\n## 为什么要读这篇论文\n\n> " + ("这是一段很长的直接引文" * 40)

    sanitized = writer._sanitize_publish_text(text)

    assert sanitized.startswith("## 为什么要读这篇论文")
    assert "好的，下面是文章。" not in sanitized
    quote_line = next(line for line in sanitized.splitlines() if line.startswith("> "))
    assert len(quote_line) < 220


def test_publish_text_removes_empty_bullets_and_normalizes_metadata():
    writer = ArticleWriter(llm_client=DisabledLLMClient())
    text = """## 论文基本信息

-
- 论 文 标 题： A Paper
- 作者： Alice
-
- 分类： cs.CV
"""

    sanitized = writer._sanitize_publish_text(text)

    assert "\n-\n" not in sanitized
    assert "- **论文标题**：A Paper" in sanitized
    assert "- **作者**：Alice" in sanitized
    assert "- **分类**：cs.CV" in sanitized


def test_publish_text_merges_split_metadata_value_lines():
    writer = ArticleWriter(llm_client=DisabledLLMClient())
    text = """## 论文基本信息

- **论文标题**
：A Paper

- 作者
：Alice
"""

    sanitized = writer._sanitize_publish_text(text)

    assert "- **论文标题**：A Paper" in sanitized
    assert "- **作者**：Alice" in sanitized
    assert "\n：A Paper" not in sanitized

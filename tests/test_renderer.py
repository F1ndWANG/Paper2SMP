from src.renderer.markdown_to_wechat import MarkdownToWechatRenderer
from src.renderer.html_validator import HtmlValidator


def test_renderer_outputs_non_empty_html():
    html = MarkdownToWechatRenderer().render("# Title\n\n## Section\n\nBody")
    assert "<section" in html
    assert HtmlValidator().validate(html)["passed"]


def test_renderer_drops_empty_list_items():
    html = MarkdownToWechatRenderer().render("## 论文基本信息\n\n-\n- **论文标题**：A Paper\n-\n- 作者：Alice")

    assert "<li" not in html
    assert "<ul" not in html
    assert "<strong>论文标题</strong>：A Paper" in html
    assert "作者：Alice" in html


def test_renderer_plainifies_latex_for_wechat():
    markdown = r"公式为 \(\text{Attention}(Q,K,V)=\text{softmax}\left(\frac{QK^T}{\sqrt{d_k}}\right)V\)。"

    html = MarkdownToWechatRenderer().render(markdown)

    assert r"\text" not in html
    assert r"\frac" not in html
    assert r"\sqrt" not in html
    assert "Attention(Q,K,V)=softmax((QK^T)/(sqrt(d_k)))V" in html


def test_renderer_separates_lists_after_paragraph_text():
    markdown = "**关键机制**\nTransformer 的核心如下：\n- 缩放点积注意力\n- 多头注意力"

    html = MarkdownToWechatRenderer().render(markdown)

    assert "<ul" not in html
    assert "<li" not in html
    assert "缩放点积注意力" in html


def test_renderer_removes_empty_loose_list_items():
    markdown = "-\n\n- **论文标题**：A Paper\n\n1.\n\n2. **有效问题**：答案"

    html = MarkdownToWechatRenderer().render(markdown)

    assert "<li" not in html
    assert "<ul" not in html
    assert "<ol" not in html
    assert "<strong>论文标题</strong>：A Paper" in html
    assert "<strong>有效问题</strong>：答案" in html


def test_renderer_converts_markdown_tables_to_bullets():
    markdown = """| 方法 | 指标A | 指标B |
| --- | --- | --- |
| PatchCore | 0.45 | 0.30 |
| Ours | 0.66 | 0.50 |
"""

    html = MarkdownToWechatRenderer().render(markdown)

    assert "<table" not in html
    assert "指标A" not in html
    assert "<strong>PatchCore</strong>：0.45；0.30" in html
    assert "<strong>Ours</strong>：0.66；0.50" in html

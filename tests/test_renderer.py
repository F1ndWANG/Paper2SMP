from src.renderer.markdown_to_wechat import MarkdownToWechatRenderer
from src.renderer.html_validator import HtmlValidator


def test_renderer_outputs_non_empty_html():
    html = MarkdownToWechatRenderer().render("# Title\n\n## Section\n\nBody")
    assert "<section" in html
    assert HtmlValidator().validate(html)["passed"]


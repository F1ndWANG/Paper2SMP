from __future__ import annotations

import html
import re


class MarkdownToWechatRenderer:
    def render(self, markdown: str) -> str:
        body = self._markdown(markdown)
        return f"""<section style="font-size:16px;line-height:1.85;color:#1F2937;background:#FFFFFF;">
{body}
</section>"""

    def _markdown(self, markdown: str) -> str:
        try:
            import markdown as md  # type: ignore

            html_text = md.markdown(markdown, extensions=["extra", "tables", "fenced_code"])
        except ImportError:
            html_text = self._fallback(markdown)
        html_text = self._style(html_text)
        return html_text

    def _fallback(self, markdown: str) -> str:
        blocks = re.split(r"\n{2,}", markdown)
        rendered: list[str] = []
        for block in blocks:
            stripped = block.strip()
            if not stripped:
                continue
            if stripped.startswith("# "):
                rendered.append(f"<h1>{html.escape(stripped[2:])}</h1>")
            elif stripped.startswith("## "):
                rendered.append(f"<h2>{html.escape(stripped[3:])}</h2>")
            elif stripped.startswith(">"):
                rendered.append(f"<blockquote>{html.escape(stripped.lstrip('> ').strip())}</blockquote>")
            elif stripped.startswith("- "):
                items = "".join(f"<li>{html.escape(line[2:])}</li>" for line in stripped.splitlines() if line.startswith("- "))
                rendered.append(f"<ul>{items}</ul>")
            else:
                rendered.append(f"<p>{html.escape(stripped)}</p>")
        return "\n".join(rendered)

    def _style(self, html_text: str) -> str:
        replacements = {
            "<h1>": '<h1 style="font-size:22px;line-height:1.45;color:#0F766E;font-weight:700;margin:24px 0 14px;">',
            "<h2>": '<h2 style="font-size:19px;line-height:1.5;border-left:4px solid #0F766E;padding-left:10px;margin:28px 0 12px;color:#111827;">',
            "<p>": '<p style="margin:12px 0;">',
            "<blockquote>": '<blockquote style="margin:16px 0;padding:12px 14px;background:#F0FDFA;border-left:4px solid #14B8A6;color:#374151;">',
            "<code>": '<code style="background:#F3F4F6;border-radius:4px;padding:2px 4px;font-size:90%;">',
            "<pre>": '<pre style="background:#F3F4F6;border-radius:8px;padding:12px;overflow-x:auto;">',
            "<ul>": '<ul style="padding-left:1.2em;margin:12px 0;">',
            "<ol>": '<ol style="padding-left:1.2em;margin:12px 0;">',
            "<li>": '<li style="margin:6px 0;">',
        }
        for src, dst in replacements.items():
            html_text = html_text.replace(src, dst)
        return html_text


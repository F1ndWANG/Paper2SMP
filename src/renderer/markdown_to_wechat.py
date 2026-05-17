from __future__ import annotations

import html
import re


class MarkdownToWechatRenderer:
    def render(self, markdown: str) -> str:
        markdown = self._normalize_formula_text(markdown)
        markdown = self._clean_empty_list_items(markdown)
        markdown = self._convert_markdown_tables(markdown)
        markdown = self._normalize_list_spacing(markdown)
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
        html_text = self._remove_empty_list_items(html_text)
        html_text = self._flatten_lists(html_text)
        html_text = self._style(html_text)
        return html_text

    def _clean_empty_list_items(self, markdown: str) -> str:
        lines = []
        for line in markdown.splitlines():
            if re.match(r"^\s*(?:[-*+]|\d+[.)])\s*$", line):
                continue
            lines.append(line.rstrip())
        return "\n".join(lines)

    def _normalize_list_spacing(self, markdown: str) -> str:
        lines = markdown.splitlines()
        normalized: list[str] = []
        for line in lines:
            stripped = line.lstrip()
            is_list = bool(re.match(r"(?:[-*+]|\d+[.)])\s+\S", stripped))
            if is_list and normalized and normalized[-1].strip():
                previous = normalized[-1].lstrip()
                previous_is_list = bool(re.match(r"(?:[-*+]|\d+[.)])\s+\S", previous))
                previous_is_heading = previous.startswith("#")
                if not previous_is_list and not previous_is_heading:
                    normalized.append("")
            normalized.append(line)
        return "\n".join(normalized)

    def _convert_markdown_tables(self, markdown: str) -> str:
        lines = markdown.splitlines()
        converted: list[str] = []
        index = 0
        while index < len(lines):
            if index + 1 < len(lines) and self._is_table_row(lines[index]) and self._is_table_separator(lines[index + 1]):
                table_lines = [lines[index], lines[index + 1]]
                index += 2
                while index < len(lines) and self._is_table_row(lines[index]):
                    table_lines.append(lines[index])
                    index += 1
                converted.extend(self._table_to_bullets(table_lines))
                continue
            converted.append(lines[index])
            index += 1
        return "\n".join(converted)

    def _is_table_row(self, line: str) -> bool:
        stripped = line.strip()
        return stripped.count("|") >= 2

    def _is_table_separator(self, line: str) -> bool:
        cells = self._split_table_row(line)
        return bool(cells) and all(re.match(r"^:?-{3,}:?$", cell.strip()) for cell in cells)

    def _split_table_row(self, line: str) -> list[str]:
        return [cell.strip() for cell in line.strip().strip("|").split("|")]

    def _table_to_bullets(self, table_lines: list[str]) -> list[str]:
        headers = self._split_table_row(table_lines[0])
        rows = [self._split_table_row(line) for line in table_lines[2:]]
        bullets = ["实验结果："]
        for row in rows:
            if not any(cell.strip() for cell in row):
                continue
            label = row[0].strip() or "结果"
            details: list[str] = []
            for header, cell in zip(headers[1:], row[1:]):
                header = header.strip()
                cell = cell.strip()
                if not cell:
                    continue
                if re.fullmatch(r"指标[A-Za-z0-9一二三四五六七八九十]*", header):
                    details.append(cell)
                else:
                    details.append(f"{header} {cell}")
            bullets.append(f"- **{label}**：{'；'.join(details) if details else '待复核'}")
        return bullets if len(bullets) > 1 else []

    def _normalize_formula_text(self, markdown: str) -> str:
        markdown = re.sub(r"\$\$(.+?)\$\$", lambda match: self._latex_to_plain(match.group(1)), markdown, flags=re.DOTALL)
        markdown = re.sub(r"\\\[(.+?)\\\]", lambda match: self._latex_to_plain(match.group(1)), markdown, flags=re.DOTALL)
        markdown = re.sub(r"\\\((.+?)\\\)", lambda match: self._latex_to_plain(match.group(1)), markdown, flags=re.DOTALL)
        markdown = re.sub(
            r"(?<!\\)\$(?!\s)(.+?)(?<!\s)(?<!\\)\$",
            lambda match: self._latex_to_plain(match.group(1)),
            markdown,
            flags=re.DOTALL,
        )
        return markdown

    def _latex_to_plain(self, value: str) -> str:
        value = value.strip()
        previous = None
        while previous != value:
            previous = value
            value = re.sub(r"\\(?:text|mathrm|mathbf|operatorname)\{([^{}]*)\}", r"\1", value)
            value = re.sub(r"\\sqrt\{([^{}]*)\}", r"sqrt(\1)", value)
            value = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"(\1)/(\2)", value)
        replacements = {
            r"\left": "",
            r"\right": "",
            r"\cdot": "*",
            r"\times": "*",
            r"\ast": "*",
            r"\leq": "<=",
            r"\geq": ">=",
            r"\neq": "!=",
            r"\approx": "~",
            r"\sim": "~",
        }
        for source, target in replacements.items():
            value = value.replace(source, target)
        value = re.sub(r"_\{([^{}]+)\}", r"_\1", value)
        value = re.sub(r"\^\{([^{}]+)\}", r"^\1", value)
        value = re.sub(r"\\([A-Za-z]+)", r"\1", value)
        value = re.sub(r"\s+", " ", value)
        return value.strip()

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
                items = "".join(
                    f"<li>{html.escape(line[2:].strip())}</li>"
                    for line in stripped.splitlines()
                    if line.startswith("- ") and line[2:].strip()
                )
                if items:
                    rendered.append(f"<ul>{items}</ul>")
            else:
                rendered.append(f"<p>{html.escape(stripped)}</p>")
        return "\n".join(rendered)

    def _remove_empty_list_items(self, html_text: str) -> str:
        html_text = re.sub(r"<li>\s*(?:<p>\s*</p>\s*)+</li>", "", html_text, flags=re.DOTALL)
        html_text = re.sub(r"<li>\s*</li>", "", html_text)
        html_text = re.sub(r"<li>\s*(?:&nbsp;|\u00a0)\s*</li>", "", html_text)
        html_text = re.sub(r"<li>\s*<p>(.*?)</p>\s*</li>", r"<li>\1</li>", html_text, flags=re.DOTALL)
        return re.sub(r"<[uo]l>\s*</[uo]l>", "", html_text)

    def _flatten_lists(self, html_text: str) -> str:
        try:
            from bs4 import BeautifulSoup  # type: ignore
        except ImportError:
            return html_text

        soup = BeautifulSoup(html_text, "html.parser")
        for list_node in list(soup.find_all(["ul", "ol"])):
            paragraphs = []
            ordered = list_node.name == "ol"
            start = int(list_node.get("start", 1)) if str(list_node.get("start", "1")).isdigit() else 1
            for offset, item in enumerate(list_node.find_all("li", recursive=False)):
                content = self._li_inner_html(item)
                if not content:
                    continue
                paragraph = soup.new_tag("p")
                if ordered:
                    paragraph.append(f"{start + offset}. ")
                paragraph.append(BeautifulSoup(content, "html.parser"))
                paragraphs.append(paragraph)
            if paragraphs:
                for paragraph in reversed(paragraphs):
                    list_node.insert_after(paragraph)
            list_node.decompose()
        return str(soup)

    def _li_inner_html(self, item) -> str:
        direct_paragraphs = [child for child in item.contents if getattr(child, "name", None) == "p"]
        if not direct_paragraphs:
            inline_parts = []
            for child in item.contents:
                if getattr(child, "name", None) in {"ul", "ol"}:
                    continue
                text = str(child).strip()
                if text:
                    inline_parts.append(text)
            return "".join(inline_parts).strip()

        parts: list[str] = []
        for child in item.contents:
            name = getattr(child, "name", None)
            if name in {"ul", "ol"}:
                continue
            if name == "p":
                text = child.decode_contents().strip()
                if text:
                    parts.append(text)
                continue
            text = str(child).strip()
            if text:
                parts.append(text)
        return "<br/>".join(parts).strip()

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

from __future__ import annotations

from hashlib import sha1
from pathlib import Path
import re

from ..config import DATA_DIR


class CoverGenerator:
    TOPIC_RULES = [
        ("大模型推理", ("reasoning", "test-time", "chain-of-thought", "cot", "verifier", "search")),
        ("大模型后训练", ("post-training", "rlhf", "dpo", "grpo", "reward model", "reinforcement learning")),
        ("多模态理解", ("multimodal", "vision-language", "visual reasoning", "image-text", "vqa")),
        ("智能体系统", ("agent", "tool use", "planning", "memory", "web agent", "gui agent")),
        ("图像与视频生成", ("diffusion", "text-to-image", "video generation", "dit")),
        ("检索增强生成", ("retrieval", "rag", "retrieval-augmented")),
    ]

    def infer_topic(self, paper_title: str, abstract: str = "", categories: list[str] | None = None) -> str:
        haystack = f"{paper_title} {abstract} {' '.join(categories or [])}".lower()
        for label, keywords in self.TOPIC_RULES:
            if any(keyword in haystack for keyword in keywords):
                return label
        return "AI 前沿论文"

    def generate(self, paper_title: str, topic: str = "") -> str:
        topic = topic or "AI 前沿论文"
        stem = self._cover_stem(paper_title)
        png_path = DATA_DIR / "covers" / f"{stem}.png"
        png_path.parent.mkdir(parents=True, exist_ok=True)
        if self._try_generate_png(png_path, paper_title, topic):
            return str(png_path)
        path = DATA_DIR / "covers" / f"{stem}.svg"
        path.parent.mkdir(parents=True, exist_ok=True)
        escaped_title = self._escape_svg(paper_title)
        title_lines = self._wrap_text(escaped_title, max_chars=28, max_lines=3)
        title_svg = "\n".join(
            f'  <text x="80" y="{170 + index * 48}" font-size="32" font-family="Arial, sans-serif" '
            f'font-weight="700" fill="#F9FAFB">{line}</text>'
            for index, line in enumerate(title_lines)
        )
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="383" viewBox="0 0 900 383">
  <rect width="900" height="383" fill="#0B1020"/>
  <rect x="0" y="0" width="900" height="18" fill="#14B8A6"/>
  <text x="80" y="88" font-size="22" font-family="Arial, sans-serif" fill="#5EEAD4">{self._escape_svg(topic)}</text>
  <text x="80" y="122" font-size="20" font-family="Arial, sans-serif" fill="#CBD5E1">论文精读</text>
{title_svg}
  <line x1="80" y1="330" x2="820" y2="330" stroke="#334155" stroke-width="2"/>
  <text x="80" y="360" font-size="18" font-family="Arial, sans-serif" fill="#94A3B8">Research question · Method · Evidence · Limits</text>
</svg>"""
        path.write_text(svg, encoding="utf-8")
        return str(path)

    def _try_generate_png(self, path: Path, paper_title: str, topic: str) -> bool:
        try:
            from PIL import Image, ImageDraw, ImageFont  # type: ignore
        except ImportError:
            return False
        try:
            image = Image.new("RGB", (900, 383), "#0B1020")
            draw = ImageDraw.Draw(image)
            draw.rectangle((0, 0, 900, 18), fill="#14B8A6")
            font_topic = self._font(ImageFont, 24)
            font_meta = self._font(ImageFont, 20)
            font_title = self._font(ImageFont, 34)
            font_footer = self._font(ImageFont, 18)
            draw.text((80, 66), topic, fill="#5EEAD4", font=font_topic)
            draw.text((80, 104), "论文精读", fill="#CBD5E1", font=font_meta)
            for index, line in enumerate(self._wrap_text(paper_title, max_chars=27, max_lines=3)):
                draw.text((80, 154 + index * 48), line, fill="#F9FAFB", font=font_title)
            draw.line((80, 330, 820, 330), fill="#334155", width=2)
            draw.text((80, 344), "Research question · Method · Evidence · Limits", fill="#94A3B8", font=font_footer)
            image.save(path, optimize=True)
            return True
        except Exception:
            return False

    def _wrap_text(self, text: str, max_chars: int, max_lines: int) -> list[str]:
        normalized = re.sub(r"\s+", " ", text).strip()
        if len(normalized) <= max_chars:
            return [normalized]
        words = normalized.split(" ")
        lines: list[str] = []
        current = ""
        for word in words:
            candidate = word if not current else f"{current} {word}"
            if len(candidate) <= max_chars:
                current = candidate
                continue
            if current:
                lines.append(current)
            current = word
            if len(lines) == max_lines:
                break
        if len(lines) < max_lines and current:
            lines.append(current)
        if len(lines) > max_lines:
            lines = lines[:max_lines]
        if len(lines) == max_lines and len(" ".join(lines)) < len(normalized):
            lines[-1] = lines[-1].rstrip(" .") + "..."
        return lines or [normalized[:max_chars]]

    def _escape_svg(self, text: str) -> str:
        return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    def _cover_stem(self, paper_title: str) -> str:
        normalized = re.sub(r"[^a-z0-9]+", "-", paper_title.lower()).strip("-")
        slug = normalized[:48].strip("-") or "paper-cover"
        digest = sha1(paper_title.encode("utf-8")).hexdigest()[:10]
        return f"{slug}-{digest}"

    def _font(self, image_font_module, size: int):
        candidates = [
            "C:/Windows/Fonts/msyh.ttc",
            "C:/Windows/Fonts/simhei.ttf",
            "C:/Windows/Fonts/arial.ttf",
        ]
        for candidate in candidates:
            if Path(candidate).exists():
                try:
                    return image_font_module.truetype(candidate, size=size)
                except Exception:
                    continue
        try:
            return image_font_module.load_default(size=size)
        except TypeError:
            return image_font_module.load_default()

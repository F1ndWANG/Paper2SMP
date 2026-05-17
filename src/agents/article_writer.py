from __future__ import annotations

import re
import os
from textwrap import shorten

from ..config import CONFIG_DIR, load_yaml
from ..llm_client import LLMClient
from ..models import ArticleDraft, PaperMeta, PaperScore, ParsedPaper
from .experiment_analyzer import ExperimentAnalyzer
from .limitation_analyzer import LimitationAnalyzer
from .method_analyzer import MethodAnalyzer
from .paper_reader import PaperReader


class ArticleWriter:
    def __init__(self, author: str | None = None, llm_client: LLMClient | None = None) -> None:
        publish_config = load_yaml(CONFIG_DIR / "publish.yaml")
        self.author = author or os.getenv("WECHAT_AUTHOR") or publish_config.get("wechat", {}).get("author", "Paper2Wechat")
        self.llm = llm_client or LLMClient()
        self.reader = PaperReader()
        self.method_analyzer = MethodAnalyzer()
        self.experiment_analyzer = ExperimentAnalyzer()
        self.limitation_analyzer = LimitationAnalyzer()

    def write(self, paper: PaperMeta, score: PaperScore, parsed: ParsedPaper) -> ArticleDraft:
        title = f"论文精读｜{paper.title}"
        digest = f"本文围绕论文《{paper.title}》的研究问题、方法机制、实验依据、贡献边界与实践启示展开精读。"
        markdown = self._build_llm_markdown(paper, score, parsed) or self._build_markdown(paper, score, parsed)
        markdown = self._sanitize_publish_text(markdown)
        markdown = self._inject_model_figure(markdown, parsed)
        return ArticleDraft(
            paper_id=paper.paper_id,
            title=title,
            digest=digest[:120],
            author=self.author,
            markdown=markdown,
            html=None,
            cover_path=None,
            source_url=paper.url,
            word_count=self._word_count(markdown),
        )

    def _build_llm_markdown(self, paper: PaperMeta, score: PaperScore, parsed: ParsedPaper) -> str | None:
        if not self.llm.configured:
            return None
        reading = self.reader.read(parsed)
        method = self.method_analyzer.analyze(parsed)
        experiments = self.experiment_analyzer.analyze(parsed)
        limitations = self.limitation_analyzer.analyze(parsed)
        system = (
            "你是一名长期从事机器学习与大模型研究的论文精读作者，写作目标是让专业读者迅速把握论文，"
            "也让具备基础背景的非研究读者能够理解其意义。只基于用户提供的论文元数据、摘要和可解析原文证据写作。"
            "不要编造作者未声称的贡献、实验数值或结论；需要区分论文事实、基于证据的解释和作者之外的推断。"
            "遇到不确定内容，用“论文声称”“从可解析文本看”“可以推断”“仍需复核”等表述。"
            "文风应当学术、克制、清楚，避免标题党、夸张判断和空泛套话。首次出现的专业术语需要用一句话解释。"
            "只输出文章正文，不要写任何寒暄、说明、总结性前言或额外注释。"
            "输出必须是微信公众号中文 Markdown，包含固定十个二级标题。"
        )
        evidence_text = "\n\n".join(
            f"[{item['section']}]\n{item['text']}" for item in reading.get("evidence", [])[:8]
        )
        user = f"""请生成一篇完整的微信公众号论文精读文章。

论文标题：{paper.title}
作者：{", ".join(paper.authors)}
来源：{paper.source}
发布时间：{paper.published_at}
链接：{paper.url}
PDF：{paper.pdf_url}
分类：{", ".join(paper.categories)}

摘要：
{paper.abstract}

方法相关证据：
{method}

实验相关证据：
{experiments}

局限性候选：
{"；".join(limitations)}

可引用证据片段：
{evidence_text}

必须包含以下二级标题，且顺序一致：
## 为什么要读这篇论文
## 论文基本信息
## 这篇论文解决了什么问题
## 核心方法拆解
## 创新点总结
## 实验结果分析
## 这篇论文有什么不足
## 对项目实践有什么启发
## 面试可能怎么问
## 总结

写作要求：
- 先解释研究问题，再解释为什么既有方法不足，之后再讲方法本身。
- 对方法的叙述至少回答四件事：输入是什么、关键机制是什么、优化或推理流程如何运作、它为何可能有效。
- 对实验的叙述至少回答四件事：比较对象是谁、评价什么能力、结果支持了什么主张、仍不能证明什么。
- 明确区分“论文已经证明的结论”“论文提供了支持但仍有限的证据”“面向工程实践的延伸判断”。
- 不要写成摘要翻译，不要直接大段复制英文原文。
- 如需引用原文，只能使用极短摘录；优先转述，不要输出长块引用。
- 不要声称“顶会接收”“SOTA”除非证据明确。
- 每个关键技术判断都尽量绑定摘要或正文证据，避免只给结论不给理由。
- 列表项必须一行一个完整条目，不要输出空列表项，也不要把“论文标题/作者/来源”等字段名和值拆成两行。
- 微信公众号不支持 LaTeX/MathJax；公式必须写成纯文本，例如 Attention(Q,K,V)=softmax(QK^T/sqrt(d_k))V，不要输出 \\(...\\)、\\frac、\\sqrt 等 LaTeX 命令。
- 不要输出 Markdown 表格；实验指标、对比结果和论文基本信息都用普通段落或项目列表表达。无法确认指标名称时，不要编造“指标A/指标B”。
- 保持学术表达，但优先使用短句和清楚的因果关系，让非本领域读者也能跟上。
- 文章长度控制在 2500 到 5000 中文字之间。
"""
        try:
            content = self.llm.complete(system, user, temperature=0.25, max_tokens=6000)
        except Exception:
            return None
        if not content or "## 核心方法" not in content:
            return None
        return content.strip()

    def _inject_model_figure(self, markdown: str, parsed: ParsedPaper) -> str:
        figure = self._model_figure(parsed)
        if not figure:
            return markdown
        image_path = str(figure["image_path"]).replace("\\", "/")
        block = (
            "\n\n"
            f"![论文模型图]({image_path})\n"
        )
        pattern = r"(##\s+核心方法拆解\s*\n)"
        if re.search(pattern, markdown):
            return re.sub(pattern, r"\1" + block + "\n", markdown, count=1)
        return markdown + block

    def _model_figure(self, parsed: ParsedPaper) -> dict | None:
        for figure in parsed.figures:
            if figure.get("kind") == "model_figure_candidate" and figure.get("image_path"):
                return figure
        for figure in parsed.figures:
            if figure.get("image_path"):
                return figure
        return None

    def _build_markdown(self, paper: PaperMeta, score: PaperScore, parsed: ParsedPaper) -> str:
        authors = "、".join(paper.authors[:6]) + (" 等" if len(paper.authors) > 6 else "")
        method = self._section_or_fallback(parsed.method, paper.abstract, width=480)
        experiments = self._section_or_fallback(
            self.experiment_analyzer.analyze(parsed),
            "论文摘要中未给出足够完整的实验细节，正式发布前建议人工复核 PDF 中的实验表格和设置。",
            width=480,
        )
        limitations = "\n".join(f"- {item}" for item in self.limitation_analyzer.analyze(parsed))
        abstract_brief = self._section_or_fallback(paper.abstract, paper.abstract, width=420)
        return f"""# {paper.title}

> 论文链接：[{paper.url}]({paper.url})  
> PDF：{paper.pdf_url or "暂无"}

## 为什么要读这篇论文

这篇论文值得精读，并不只是因为它属于当前热门方向，而是因为它触及了一个更具研究价值的问题：模型能力的提升究竟来自什么机制，现有方法在哪些条件下仍然不足，以及作者给出的证据是否足以支撑其主张。下面的解读会依次讨论研究问题、方法机制、实验依据、贡献边界和实践含义。

## 论文基本信息

- 标题：{paper.title}
- 作者：{authors or "未获取到作者信息"}
- 来源：{paper.source}
- 发布时间：{paper.published_at}
- 分类：{", ".join(paper.categories) or "未标注"}
- 摘要短摘：{abstract_brief}

## 这篇论文解决了什么问题

{self._section_or_fallback(parsed.introduction, paper.abstract, width=480)}

从摘要和可解析正文来看，这项工作关注的并非单个经验技巧，而是一个更基础的问题：在给定任务设定下，怎样的建模假设、训练信号或推理流程能够带来可重复的能力改进。阅读这类论文时，不能只看最终指标，还要看作者如何界定问题、如何构造比较对象，以及是否真正说明了性能收益来自哪个环节。

## 核心方法拆解

{method}

可以按四层理解这篇工作的技术路线：

1. 问题设定：论文默认了怎样的输入、输出与优化目标。
2. 核心机制：真正带来差异的模块、目标函数或推理策略是什么。
3. 作用路径：这些设计为何可能改善模型行为，而不是只增加参数或算力。
4. 证据闭环：作者用哪些实验去验证上述机制确实发挥了作用。

如果后续要复现或借鉴，建议先把方法拆成“必要组件”和“辅助组件”。前者决定论文的主要贡献，后者则可能只是让系统在特定实验设置下更完整。只有先完成这一步，后续的消融实验和工程迁移才有明确抓手。

## 创新点总结

- 论文尝试把一个重要但尚未充分解决的问题形式化，并给出可操作的研究路径。
- 方法贡献如果成立，其价值不只在于提升指标，更在于提供了可以复用的机制解释。
- 若论文同时给出强 baseline、消融实验和跨任务评测，那么其结论的外推性会更可信。
- 对读者而言，最值得学习的往往不是单一技巧，而是作者如何把“问题定义、方法设计、实验验证”组织成一个完整论证。

## 实验结果分析

{experiments}

判断实验是否可信，可以重点看四件事：第一，baseline 是否足够强；第二，消融是否能够隔离核心机制的贡献；第三，结果是否在多个任务或设置下保持一致；第四，收益是否伴随额外成本、数据依赖或失败模式。若论文只展示平均分提升，还需要继续检查方差、失败案例和资源开销。

## 这篇论文有什么不足

{limitations}

对大模型相关论文尤其要注意两个风险：其一，评测集或任务设定过窄，导致结果难以外推；其二，训练或推理成本被弱化描述，掩盖了真实部署代价。真正落到项目里时，除了离线指标，还要同时计算数据成本、算力开销、延迟、鲁棒性和维护复杂度。

## 对项目实践有什么启发

- 先把论文中的问题定义转化为内部评测集，验证它是否对应真实业务痛点。
- 若方法依赖额外数据、反馈信号或复杂标注，优先评估数据构造成本与可持续性。
- 若方法强调推理能力，应单独测试长链路任务、失败恢复、鲁棒性与推理时延。
- 若论文提供开源实现，建议先做小规模复现与关键消融，再决定是否进入主线实验。

## 面试可能怎么问

1. 这篇论文解决的核心问题是什么，为什么已有方法不够？
2. 论文的关键创新点到底在数据、模型、训练目标还是推理流程？
3. 实验设计中最能证明方法有效的是哪一个对比？
4. 如果要复现这篇论文，最大的不确定性在哪里？
5. 如果把这个方法用于真实业务，成本和风险是什么？

## 总结

这篇论文的价值不只体现在某个指标是否提升，更体现在它如何提出问题、如何组织证据，以及哪些结论已经被实验支持、哪些仍需要后续工作继续检验。对研究者而言，这种“从问题到证据”的结构比单次结果更重要；对工程团队而言，真正值得带走的是可复用的机制和可验证的实验路线。

原文链接：[{paper.url}]({paper.url})
"""

    def _section_or_fallback(self, value: str, fallback: str, width: int = 1600) -> str:
        value = " ".join(value.split())
        if not value:
            value = fallback
        return shorten(value, width=width, placeholder="...")

    def _word_count(self, text: str) -> int:
        chinese_chars = len(re.findall(r"[\u4e00-\u9fff]", text))
        english_words = len(re.findall(r"\b[A-Za-z][A-Za-z0-9-]*\b", text))
        return chinese_chars + english_words

    def _sanitize_publish_text(self, text: str) -> str:
        text = self._strip_preface(text)
        text = self._shorten_long_blockquotes(text)
        text = self._clean_empty_list_items(text)
        text = self._merge_split_metadata_list_items(text)
        text = self._normalize_metadata_list_items(text)
        replacements = {
            "绝对领先": "表现突出",
            "一定正确": "更可能稳定",
            "彻底解决": "缓解",
            "完全消除": "降低",
            "吊打": "明显优于",
            "100%": "接近全部",
            "已被顶会接收": "论文声称",
        }
        for source, target in replacements.items():
            text = text.replace(source, target)
        return text

    def _clean_empty_list_items(self, text: str) -> str:
        lines = []
        for line in text.splitlines():
            if re.match(r"^\s*(?:[-*+]|\d+[.)])\s*$", line):
                continue
            lines.append(line.rstrip())
        return "\n".join(lines).strip()

    def _normalize_metadata_list_items(self, text: str) -> str:
        label_pattern = self._metadata_label_pattern()
        pattern = re.compile(
            rf"(?m)^(\s*[-*+]\s+)(?:\*\*)?\s*({label_pattern})\s*(?:\*\*)?\s*[:：]\s*(.+?)\s*$"
        )

        def replace(match: re.Match[str]) -> str:
            label = re.sub(r"\s+", "", match.group(2))
            return f"{match.group(1)}**{label}**：{match.group(3).strip()}"

        return pattern.sub(replace, text)

    def _merge_split_metadata_list_items(self, text: str) -> str:
        label_pattern = self._metadata_label_pattern()
        label_only = re.compile(rf"^(\s*[-*+]\s+)(?:\*\*)?\s*({label_pattern})\s*(?:\*\*)?\s*$")
        value_line = re.compile(r"^\s*[:：]\s*(.+?)\s*$")
        lines = text.splitlines()
        merged: list[str] = []
        index = 0
        while index < len(lines):
            label_match = label_only.match(lines[index])
            if not label_match:
                merged.append(lines[index])
                index += 1
                continue
            value_index = index + 1
            while value_index < len(lines) and not lines[value_index].strip():
                value_index += 1
            if value_index < len(lines):
                value_match = value_line.match(lines[value_index])
                if value_match:
                    label = re.sub(r"\s+", "", label_match.group(2))
                    merged.append(f"{label_match.group(1)}**{label}**：{value_match.group(1).strip()}")
                    index = value_index + 1
                    continue
            merged.append(lines[index])
            index += 1
        return "\n".join(merged)

    def _metadata_label_pattern(self) -> str:
        labels = {
            "论文标题",
            "标题",
            "作者",
            "来源",
            "发布时间",
            "发布日期",
            "链接",
            "论文链接",
            "分类",
            "核心贡献",
            "核心问题",
            "关键主张",
        }
        return "|".join(r"\s*".join(map(re.escape, label)) for label in sorted(labels, key=len, reverse=True))

    def _strip_preface(self, text: str) -> str:
        heading = re.search(r"(?m)^##\s+", text)
        if heading:
            return text[heading.start():].lstrip()
        return text.strip()

    def _shorten_long_blockquotes(self, text: str) -> str:
        lines = []
        for line in text.splitlines():
            if not line.startswith("> "):
                lines.append(line)
                continue
            quote = line[2:].strip()
            if len(quote.split()) > 45 or len(quote) > 220:
                quote = shorten(quote, width=180, placeholder="...")
            lines.append(f"> {quote}")
        return "\n".join(lines)

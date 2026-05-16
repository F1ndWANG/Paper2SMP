# Paper2Wechat 开发文档

版本：v0.1  
定位：由 Codex / MCP 驱动的 AI 前沿论文自动精读与微信公众号全自动发布系统  
目标用户：大模型算法论文精读公众号运营者、AI 研究生、算法实习生、技术内容创作者

---

## 1. 项目背景

本项目用于自动完成“大模型算法论文精读公众号文章”的生产与发布流程。

用户只需要提供一个主题，例如：

```text
大模型后训练最新论文
多模态大模型视觉推理
Agent 与工具调用
AIGC 图像生成模型
RAG 与长上下文
MoE 与高效推理
```

系统自动完成以下任务：

```text
论文收集 → 论文筛选 → PDF 下载 → 论文解析 → 深度精读 → 文章生成 → 事实检查 → 排版 → 上传公众号素材 → 创建草稿 → 自动发布 → 发布状态记录
```

最终目标是实现：

```text
Codex 一句话触发，系统自动发布一篇微信公众号论文精读文章。
```

---

## 2. 项目目标

### 2.1 核心目标

构建一个可由 Codex、MCP 或命令行触发的自动化系统，实现：

1. 自动收集 arXiv、OpenReview、Semantic Scholar、Hugging Face Papers 等来源的 AI 前沿论文。
2. 按主题、前沿性、方法创新、实验可信度和传播价值对论文进行打分。
3. 自动选择最值得写的一篇或多篇论文。
4. 自动解析论文 PDF，提取摘要、引言、方法、实验、消融、局限等核心内容。
5. 自动生成微信公众号风格的中文论文精读文章。
6. 自动执行事实检查、引用检查、重复发布检查、排版检查和敏感风险检查。
7. 自动转换为微信公众号可用 HTML。
8. 自动上传封面图和正文图片。
9. 自动创建微信公众号草稿。
10. 自动提交发布。
11. 自动轮询发布状态并保存日志。

### 2.2 非目标

第一版暂不实现以下能力：

1. 自动伪原创其他公众号文章。
2. 复制论文原文大段内容。
3. 未经校验直接发布低质量文章。
4. 绕过微信公众号官方接口进行浏览器模拟发布。
5. 对未公开或无合法访问权限的论文进行下载。

---

## 3. 总体架构

系统整体分为四层：

```text
调用层：Codex Skill / MCP Server / CLI / 定时任务
        ↓
编排层：Workflow Orchestrator
        ↓
能力层：Collector / Parser / Analyzer / Writer / Renderer / Publisher / Safety
        ↓
存储层：本地文件系统 / SQLite / 日志 / 发布索引
```

### 3.1 调用层

支持四种触发方式：

1. Codex Skill：用户在 Codex 中用自然语言触发。
2. MCP Server：Codex、Cursor、Claude Code 等工具通过 MCP 调用。
3. CLI：本地命令行执行。
4. Scheduler：定时任务自动执行。

### 3.2 编排层

核心文件：

```text
src/workflow.py
```

负责按状态机执行完整流程：

```text
START
  ↓
collect_papers
  ↓
rank_papers
  ↓
select_best_paper
  ↓
download_pdf
  ↓
parse_paper
  ↓
deep_read
  ↓
write_article
  ↓
fact_check
  ↓
quality_gate
  ↓
render_wechat_html
  ↓
generate_cover
  ↓
upload_assets
  ↓
create_draft
  ↓
publish_draft
  ↓
poll_publish_status
  ↓
save_report
  ↓
END
```

### 3.3 能力层

核心模块：

```text
collectors/     论文收集
ranking/        论文评分与去重
parser/         PDF 解析与结构化提取
agents/         论文精读与文章生成
renderer/       Markdown / HTML / 公众号排版
publisher/      微信公众号接口封装
safety/         质量门禁与风险检查
```

### 3.4 存储层

本地存储：

```text
data/papers/          论文元数据
data/pdfs/            PDF 文件
data/parsed/          解析后的结构化论文 JSON
data/notes/           精读笔记
data/articles/        Markdown 文章
data/rendered/        微信公众号 HTML
data/covers/          封面图
data/publish_logs/    发布日志
data/published_index.json  已发布论文索引
```

---

## 4. 推荐目录结构

```text
paper-wechat-agent/
├── AGENTS.md
├── README.md
├── .env.example
├── pyproject.toml
├── requirements.txt
├── configs/
│   ├── topics.yaml
│   ├── scoring.yaml
│   ├── publish.yaml
│   ├── article_template.yaml
│   └── wechat_style.yaml
├── data/
│   ├── papers/
│   ├── pdfs/
│   ├── parsed/
│   ├── notes/
│   ├── articles/
│   ├── rendered/
│   ├── covers/
│   ├── publish_logs/
│   └── published_index.json
├── src/
│   ├── main.py
│   ├── workflow.py
│   ├── collectors/
│   │   ├── arxiv_collector.py
│   │   ├── openreview_collector.py
│   │   ├── semantic_scholar_collector.py
│   │   └── hf_papers_collector.py
│   ├── ranking/
│   │   ├── scorer.py
│   │   └── deduplicator.py
│   ├── parser/
│   │   ├── pdf_parser.py
│   │   ├── section_extractor.py
│   │   ├── table_extractor.py
│   │   └── figure_extractor.py
│   ├── agents/
│   │   ├── paper_reader.py
│   │   ├── method_analyzer.py
│   │   ├── experiment_analyzer.py
│   │   ├── limitation_analyzer.py
│   │   ├── article_writer.py
│   │   └── fact_checker.py
│   ├── renderer/
│   │   ├── markdown_to_wechat.py
│   │   ├── html_validator.py
│   │   └── cover_generator.py
│   ├── publisher/
│   │   ├── wechat_client.py
│   │   ├── asset_uploader.py
│   │   ├── draft_service.py
│   │   ├── publish_service.py
│   │   └── status_monitor.py
│   └── safety/
│       ├── quality_gate.py
│       ├── sensitive_checker.py
│       ├── citation_checker.py
│       ├── duplicate_checker.py
│       └── copyright_checker.py
├── skills/
│   └── paper-wechat-auto-publisher/
│       ├── SKILL.md
│       ├── scripts/
│       ├── references/
│       └── assets/
└── mcp_server/
    ├── server.py
    └── tools.py
```

---

## 5. 环境变量设计

`.env.example`：

```env
# OpenAI / LLM
OPENAI_API_KEY=
OPENAI_MODEL=gpt-5.5-thinking

# WeChat Official Account
WECHAT_APPID=
WECHAT_APPSECRET=
WECHAT_AUTHOR=Ziwen

# Semantic Scholar
SEMANTIC_SCHOLAR_API_KEY=

# Optional
OPENREVIEW_USERNAME=
OPENREVIEW_PASSWORD=

# Runtime
ENV=dev
LOG_LEVEL=INFO
DATA_DIR=./data
AUTO_PUBLISH=false
```

安全要求：

1. `.env` 不允许提交到 Git。
2. GitHub Actions 中使用 Secrets 管理密钥。
3. access token 需要缓存，不要每个模块重复刷新。
4. 日志中不得打印 AppSecret、API Key、access token。

---

## 6. 配置文件设计

### 6.1 topics.yaml

```yaml
topics:
  llm_post_training:
    display_name: "大模型后训练"
    keywords:
      - large language model
      - post-training
      - reinforcement learning
      - RLHF
      - DPO
      - GRPO
      - process reward model
      - reasoning model
      - verifier
    arxiv_categories:
      - cs.CL
      - cs.LG
      - cs.AI

  multimodal_llm:
    display_name: "多模态大模型"
    keywords:
      - vision language model
      - multimodal large language model
      - visual reasoning
      - OCR
      - document understanding
      - GUI agent
      - VQA
    arxiv_categories:
      - cs.CV
      - cs.CL
      - cs.AI

  agent:
    display_name: "LLM Agent"
    keywords:
      - LLM agent
      - tool use
      - function calling
      - planning
      - memory
      - multi-agent
      - GUI agent
      - web agent
    arxiv_categories:
      - cs.AI
      - cs.CL
      - cs.LG

  aigc_generation:
    display_name: "AIGC 图像与视频生成"
    keywords:
      - diffusion model
      - text-to-image
      - image generation
      - video generation
      - DiT
      - FLUX
      - Stable Diffusion
      - ControlNet
    arxiv_categories:
      - cs.CV
      - cs.LG
```

### 6.2 scoring.yaml

```yaml
paper_scoring:
  weights:
    frontier_score: 0.30
    method_score: 0.25
    experiment_score: 0.20
    readability_score: 0.15
    account_fit_score: 0.10

  thresholds:
    min_total_score: 75
    min_auto_publish_score: 85

  boost_keywords:
    - GRPO
    - reasoning
    - multimodal
    - agent
    - RAG
    - diffusion
    - MoE
    - long context

  penalty_rules:
    no_pdf: -30
    no_experiment: -20
    weak_baseline: -10
    duplicate_title: -100
```

### 6.3 publish.yaml

```yaml
wechat:
  author: "Ziwen"
  default_cover: "assets/default_cover.png"
  auto_publish: true
  poll_publish_status: true
  max_poll_times: 10
  poll_interval_seconds: 30

article:
  min_words: 3000
  max_words: 7000
  language: "zh-CN"
  style: "technical_wechat"
  include_sections:
    - "为什么要读这篇论文"
    - "论文基本信息"
    - "问题背景"
    - "核心方法"
    - "创新点总结"
    - "实验结果分析"
    - "局限性"
    - "对项目的启发"
    - "面试可能怎么问"
    - "总结"

quality_gate:
  min_total_score: 85
  min_fact_score: 90
  min_format_score: 90
  min_citation_score: 85
  reject_if_no_pdf: true
  reject_if_no_experiments: true
  reject_if_duplicate: true
  reject_if_sensitive_risk: true

schedule:
  enabled: false
  cron: "30 9 * * 1,3,5"
  timezone: "Asia/Shanghai"
```

---

## 7. 数据模型设计

### 7.1 PaperMeta

```python
from dataclasses import dataclass
from typing import List, Optional

@dataclass
class PaperMeta:
    paper_id: str
    title: str
    authors: List[str]
    abstract: str
    source: str
    url: str
    pdf_url: Optional[str]
    published_at: str
    updated_at: Optional[str]
    categories: List[str]
    keywords: List[str]
    venue: Optional[str] = None
    code_url: Optional[str] = None
    citation_count: Optional[int] = None
```

### 7.2 PaperScore

```python
@dataclass
class PaperScore:
    paper_id: str
    frontier_score: float
    method_score: float
    experiment_score: float
    readability_score: float
    account_fit_score: float
    total_score: float
    reasons: List[str]
```

### 7.3 ParsedPaper

```python
@dataclass
class ParsedPaper:
    paper_id: str
    title: str
    abstract: str
    introduction: str
    related_work: str
    method: str
    experiments: str
    ablation: str
    limitations: str
    conclusion: str
    figures: List[dict]
    tables: List[dict]
    references: List[dict]
```

### 7.4 ArticleDraft

```python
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
```

### 7.5 QualityReport

```python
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
    issues: List[dict]
```

### 7.6 PublishReport

```python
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
    error: Optional[str]
```

---

## 8. 模块设计

## 8.1 Collectors：论文收集模块

目录：

```text
src/collectors/
```

### 8.1.1 ArxivCollector

职责：

1. 根据主题关键词和 arXiv 分类检索论文。
2. 获取标题、作者、摘要、发布时间、PDF URL 等元数据。
3. 支持按最近 N 天过滤。

接口：

```python
class ArxivCollector:
    def search(self, query: str, days: int, max_results: int) -> list[PaperMeta]:
        ...
```

查询策略：

```text
主题关键词 + arXiv category + 时间范围
```

示例：

```text
cat:cs.CL AND (GRPO OR reinforcement learning OR reasoning model)
```

### 8.1.2 OpenReviewCollector

职责：

1. 检索 ICLR、NeurIPS、ICML 等会议论文。
2. 获取标题、摘要、作者、论坛链接、评审信息等。
3. 可根据会议年份、关键词筛选。

接口：

```python
class OpenReviewCollector:
    def search(self, venue: str, year: int, query: str, max_results: int) -> list[PaperMeta]:
        ...
```

### 8.1.3 SemanticScholarCollector

职责：

1. 补充论文引用数、相关论文、作者信息。
2. 用于论文打分和背景补充。
3. 可获取推荐论文列表。

接口：

```python
class SemanticScholarCollector:
    def enrich(self, papers: list[PaperMeta]) -> list[PaperMeta]:
        ...
```

### 8.1.4 HFPapersCollector

职责：

1. 抓取 Hugging Face Papers 热门论文。
2. 获取社区热度信号。
3. 作为论文筛选的传播价值参考。

接口：

```python
class HFPapersCollector:
    def search_daily(self, query: str, max_results: int) -> list[PaperMeta]:
        ...
```

---

## 8.2 Ranking：论文筛选与打分模块

目录：

```text
src/ranking/
```

### 8.2.1 Deduplicator

职责：

1. 根据标题、arXiv ID、DOI、PDF URL 去重。
2. 避免同一论文从多个来源重复进入候选池。
3. 避免重复发布已发布过的论文。

接口：

```python
class Deduplicator:
    def dedupe(self, papers: list[PaperMeta]) -> list[PaperMeta]:
        ...

    def is_published(self, paper: PaperMeta) -> bool:
        ...
```

### 8.2.2 PaperScorer

职责：

按以下维度打分：

```text
前沿性：是否属于当前 AI 热点方向
方法创新：是否有新的训练方法、模型结构、数据构造或评测方式
实验可信度：是否有强 baseline、消融实验、多个 benchmark
传播价值：是否适合公众号讲解
账号匹配度：是否符合“大模型算法论文精读”定位
```

接口：

```python
class PaperScorer:
    def score(self, paper: PaperMeta) -> PaperScore:
        ...

    def rank(self, papers: list[PaperMeta], top_k: int) -> list[tuple[PaperMeta, PaperScore]]:
        ...
```

输出示例：

```json
{
  "paper_id": "arxiv:xxxx.xxxxx",
  "title": "...",
  "total_score": 91,
  "reasons": [
    "属于大模型后训练热点方向",
    "提出新的过程奖励设计",
    "实验包含消融分析",
    "适合转化为公众号深度文章"
  ]
}
```

---

## 8.3 Parser：PDF 解析模块

目录：

```text
src/parser/
```

### 8.3.1 PdfParser

职责：

1. 下载并读取 PDF。
2. 提取全文文本。
3. 尽量保留章节结构。
4. 提取图表标题和表格内容。

可选技术：

```text
PyMuPDF
pdfplumber
GROBID
Nougat
Marker
```

第一版建议：

```text
PyMuPDF + 规则章节切分
```

接口：

```python
class PdfParser:
    def parse(self, pdf_path: str) -> ParsedPaper:
        ...
```

### 8.3.2 SectionExtractor

职责：

从全文中提取：

```text
Abstract
Introduction
Related Work
Method / Approach
Experiments
Ablation Study
Limitations
Conclusion
References
```

接口：

```python
class SectionExtractor:
    def extract(self, full_text: str) -> dict:
        ...
```

### 8.3.3 TableExtractor

职责：

1. 提取实验表格。
2. 标记 benchmark、metric、baseline、结果。
3. 供实验分析 Agent 使用。

接口：

```python
class TableExtractor:
    def extract_tables(self, pdf_path: str) -> list[dict]:
        ...
```

---

## 8.4 Agents：论文精读与文章生成模块

目录：

```text
src/agents/
```

建议拆成多个职责清晰的 Agent。

### 8.4.1 PaperReader

职责：

1. 提取论文一句话总结。
2. 识别论文任务、问题背景、核心贡献。
3. 生成结构化阅读笔记。

输出：

```json
{
  "one_sentence_summary": "...",
  "problem": "...",
  "motivation": "...",
  "main_contributions": [],
  "technical_keywords": []
}
```

### 8.4.2 MethodAnalyzer

职责：

1. 拆解方法整体框架。
2. 解释关键模块。
3. 解析训练目标、公式、算法流程。
4. 判断方法为什么可能有效。

输出：

```json
{
  "method_overview": "...",
  "modules": [
    {
      "name": "...",
      "role": "...",
      "details": "..."
    }
  ],
  "training_pipeline": "...",
  "inference_pipeline": "...",
  "why_it_works": "..."
}
```

### 8.4.3 ExperimentAnalyzer

职责：

1. 分析实验设置。
2. 提取数据集、baseline、metric。
3. 判断实验是否充分。
4. 分析消融实验。
5. 提取失败案例。

输出：

```json
{
  "datasets": [],
  "baselines": [],
  "metrics": [],
  "main_results": [],
  "ablation_findings": [],
  "weaknesses": []
}
```

### 8.4.4 LimitationAnalyzer

职责：

从以下角度分析局限：

```text
数据依赖
训练成本
推理成本
泛化能力
实验覆盖
真实场景落地
是否依赖闭源模型
是否只在 benchmark 上有效
```

### 8.4.5 ArticleWriter

职责：

生成微信公众号 Markdown 文章。

固定结构：

```text
标题
一、为什么要读这篇论文？
二、论文基本信息
三、它想解决什么问题？
四、核心方法拆解
五、创新点总结
六、实验结果怎么看？
七、这篇论文有什么不足？
八、对大模型算法项目有什么启发？
九、面试可能怎么问？
十、总结
```

文章风格：

```text
技术深度 + 白话解释 + 项目视角 + 面试视角
```

### 8.4.6 FactChecker

职责：

1. 检查文章中的论文贡献是否真实。
2. 检查实验数字是否能在论文中找到。
3. 检查是否把作者观点写成事实。
4. 检查是否把 arXiv 论文误写成已录用顶会。
5. 检查是否存在过度夸大表达。

输出：

```json
{
  "fact_score": 94,
  "citation_score": 90,
  "issues": [
    {
      "type": "unsupported_claim",
      "text": "...",
      "suggestion": "..."
    }
  ]
}
```

---

## 8.5 Renderer：公众号排版模块

目录：

```text
src/renderer/
```

### 8.5.1 MarkdownToWechatRenderer

职责：

1. 将 Markdown 转换为微信公众号兼容 HTML。
2. 添加统一样式。
3. 处理标题、引用、代码块、公式、表格。
4. 替换图片 URL。

接口：

```python
class MarkdownToWechatRenderer:
    def render(self, markdown: str) -> str:
        ...
```

公众号样式建议：

```text
一级标题：强调色背景 + 加粗
二级标题：左侧竖线 + 加粗
正文：16px，行高 1.8
代码块：浅灰背景，圆角
引用块：浅色背景，强调边框
总结块：底色突出
```

### 8.5.2 HtmlValidator

职责：

检查：

```text
HTML 非空
没有本地图片路径
没有未闭合标签
没有 Markdown 残留
摘要长度合规
标题长度合规
代码块不过长
图片链接可用
```

接口：

```python
class HtmlValidator:
    def validate(self, html: str) -> dict:
        ...
```

### 8.5.3 CoverGenerator

职责：

1. 生成公众号封面图。
2. 支持默认模板。
3. 支持根据论文主题生成标题图。

第一版可以先使用固定封面模板，不必自动生成复杂图片。

接口：

```python
class CoverGenerator:
    def generate(self, article_title: str, topic: str) -> str:
        ...
```

---

## 8.6 Publisher：微信公众号发布模块

目录：

```text
src/publisher/
```

### 8.6.1 WechatClient

职责：

封装微信公众号接口调用。

```python
class WechatClient:
    def get_access_token(self) -> str:
        ...

    def upload_cover_image(self, image_path: str) -> str:
        ...

    def upload_inline_image(self, image_path: str) -> str:
        ...

    def create_draft(self, article: dict) -> str:
        ...

    def publish_draft(self, media_id: str) -> str:
        ...

    def get_publish_status(self, publish_id: str) -> dict:
        ...
```

### 8.6.2 Access Token 管理

要求：

1. 使用 AppID 和 AppSecret 获取 access token。
2. token 需要缓存。
3. token 过期前自动刷新。
4. token 获取失败时停止发布。
5. 日志中不得打印完整 token。

伪代码：

```python
class AccessTokenManager:
    def get_token(self) -> str:
        if self.cached_token and not self.is_expiring():
            return self.cached_token
        return self.refresh_token()
```

### 8.6.3 上传封面图

要求：

1. 封面图需要先上传为素材。
2. 获取 `thumb_media_id`。
3. 草稿接口中使用该 `thumb_media_id`。

### 8.6.4 上传正文图片

要求：

1. 正文中的本地图片需要先上传。
2. 上传后替换成微信返回的图片 URL。
3. 禁止 HTML 中残留本地路径。

### 8.6.5 创建草稿

输入结构：

```json
{
  "articles": [
    {
      "title": "一文读懂 XXX：大模型后训练的新思路",
      "author": "Ziwen",
      "digest": "本文精读 XXX 论文，分析其问题背景、核心方法、实验结果、局限性和项目启发。",
      "content": "<section>公众号 HTML 正文</section>",
      "content_source_url": "论文链接",
      "thumb_media_id": "封面图 media_id",
      "show_cover_pic": 1,
      "need_open_comment": 1,
      "only_fans_can_comment": 0
    }
  ]
}
```

输出：

```json
{
  "media_id": "..."
}
```

### 8.6.6 提交发布

输入：

```json
{
  "media_id": "草稿 media_id"
}
```

输出：

```json
{
  "publish_id": "..."
}
```

### 8.6.7 轮询发布状态

发布后需要轮询状态。

伪代码：

```python
for i in range(max_poll_times):
    status = client.get_publish_status(publish_id)
    if status in ["success", "failed"]:
        break
    sleep(poll_interval_seconds)
```

---

## 8.7 Safety：质量门禁模块

目录：

```text
src/safety/
```

### 8.7.1 QualityGate

职责：

在自动发布前进行最终检查。

```python
class QualityGate:
    def check(self, article: ArticleDraft, paper: ParsedPaper) -> QualityReport:
        ...
```

发布条件：

```text
total_score >= 85
fact_score >= 90
citation_score >= 85
format_score >= 90
duplicate = false
sensitive_risk = false
```

如果不满足，停止发布。

### 8.7.2 CitationChecker

检查：

```text
关键论文贡献是否能在原文中找到
实验数字是否能在表格或正文中找到
作者机构是否准确
发布时间是否准确
arXiv / OpenReview / DOI 链接是否准确
```

### 8.7.3 DuplicateChecker

检查：

```text
论文是否已经发布过
标题是否高度相似
arXiv ID 是否重复
PDF URL 是否重复
```

维护文件：

```text
data/published_index.json
```

示例：

```json
{
  "arxiv:2505.xxxxx": {
    "title": "...",
    "published_at": "2026-05-15T09:30:00+08:00",
    "wechat_publish_id": "...",
    "article_url": "..."
  }
}
```

### 8.7.4 SensitiveChecker

检查：

```text
是否有不当政治、医疗、金融、法律等高风险断言
是否有绝对化宣传语
是否误导性声称“已被顶会接收”
是否存在未经确认的 SOTA 夸大表述
```

### 8.7.5 CopyrightChecker

检查：

```text
是否大段复制论文原文
是否直接搬运论文图表
是否复制其他平台文章
是否对论文内容做了必要改写和引用说明
```

---

## 9. CLI 命令设计

入口：

```text
src/main.py
```

### 9.1 收集论文

```bash
python -m src.main collect \
  --topic llm_post_training \
  --days 7 \
  --sources arxiv openreview semantic_scholar \
  --max-results 50
```

### 9.2 论文打分

```bash
python -m src.main rank \
  --input data/papers/latest.json \
  --top-k 5
```

### 9.3 精读指定论文

```bash
python -m src.main read \
  --paper-id arxiv:xxxx.xxxxx \
  --depth deep
```

### 9.4 生成公众号文章

```bash
python -m src.main write \
  --paper-id arxiv:xxxx.xxxxx \
  --template wechat_deep_read \
  --style technical_readable
```

### 9.5 只创建草稿，不发布

```bash
python -m src.main wechat-draft \
  --article data/articles/xxxx.md \
  --cover data/covers/default.png
```

### 9.6 全自动发布

```bash
python -m src.main auto-publish \
  --topic llm_post_training \
  --days 7 \
  --sources arxiv openreview semantic_scholar hf_papers \
  --top-k 5 \
  --auto-publish
```

### 9.7 指定论文全自动发布

```bash
python -m src.main auto-publish \
  --paper-url "https://arxiv.org/abs/xxxx.xxxxx" \
  --auto-publish
```

---

## 10. Codex Skill 设计

目录：

```text
skills/paper-wechat-auto-publisher/SKILL.md
```

建议内容：

```markdown
---
name: paper-wechat-auto-publisher
description: 自动收集 AI 前沿论文，生成大模型算法论文精读公众号文章，并自动发布到微信公众号。适用于 arXiv、OpenReview、顶会顶刊论文精读、论文盘点和技术路线文章。
---

# Paper WeChat Auto Publisher

当用户要求“自动发布公众号”“论文精读公众号”“收集最新论文并发布”“生成公众号文章并发布”时，使用本 Skill。

## 默认流程

1. 收集论文
2. 筛选论文
3. 下载 PDF
4. 解析论文
5. 生成精读笔记
6. 生成公众号文章
7. 执行事实检查
8. 执行排版检查
9. 生成微信公众号 HTML
10. 上传封面图和正文图片
11. 创建微信公众号草稿
12. 提交发布
13. 轮询发布状态
14. 保存发布日志

## 自动发布条件

只有满足以下条件才允许发布：

- quality_gate.pass = true
- total_score >= 85
- fact_score >= 90
- format_score >= 90
- citation_score >= 85
- duplicate = false
- sensitive_risk = false

## 禁止行为

- 不得编造论文贡献
- 不得把 arXiv 预印本伪装成顶会录用论文
- 不得大段复制论文原文
- 不得使用未确认的实验数字
- 不得重复发布同一篇论文
- 不得在质量检查失败时强行发布

## 默认命令

```bash
python -m src.main auto-publish --topic "${TOPIC}" --days "${DAYS}" --auto-publish
```

## 输出

完成后输出：

- 候选论文列表
- 被选中论文
- 文章标题
- 本地 Markdown 路径
- 本地 HTML 路径
- 微信草稿 media_id
- 发布 publish_id
- 发布状态
- 日志路径
```

---

## 11. MCP Server 设计

目录：

```text
mcp_server/
```

### 11.1 工具列表

```text
search_papers
score_papers
select_paper
download_pdf
parse_paper
deep_read_paper
write_wechat_article
fact_check_article
render_wechat_html
upload_wechat_assets
create_wechat_draft
publish_wechat_draft
get_publish_status
auto_publish_article
```

### 11.2 核心工具：auto_publish_article

输入：

```json
{
  "topic": "llm_post_training",
  "days": 7,
  "sources": ["arxiv", "openreview", "semantic_scholar"],
  "article_style": "wechat_deep_read",
  "auto_publish": true
}
```

输出：

```json
{
  "status": "published",
  "paper_title": "...",
  "article_title": "...",
  "draft_media_id": "...",
  "publish_id": "...",
  "quality_score": 91,
  "log_path": "data/publish_logs/2026-05-15.json"
}
```

### 11.3 MCP Server 伪代码

```python
from mcp.server import FastMCP

mcp = FastMCP("paper-wechat")

@mcp.tool()
def auto_publish_article(topic: str, days: int = 7, auto_publish: bool = True) -> dict:
    from src.workflow import PaperWechatWorkflow
    workflow = PaperWechatWorkflow()
    return workflow.run_auto_publish(
        topic=topic,
        days=days,
        auto_publish=auto_publish,
    )

if __name__ == "__main__":
    mcp.run()
```

---

## 12. 自动发布状态机

建议将完整流程实现为状态机，方便日志追踪和失败恢复。

```text
INIT
  ↓
COLLECTING
  ↓
RANKING
  ↓
PAPER_SELECTED
  ↓
PDF_DOWNLOADING
  ↓
PDF_PARSING
  ↓
READING
  ↓
WRITING
  ↓
FACT_CHECKING
  ↓
QUALITY_CHECKING
  ↓
RENDERING
  ↓
ASSET_UPLOADING
  ↓
DRAFT_CREATING
  ↓
PUBLISHING
  ↓
POLLING_STATUS
  ↓
PUBLISHED
```

失败状态：

```text
NO_PAPER_FOUND
LOW_SCORE_PAPER
PDF_DOWNLOAD_FAILED
PDF_PARSE_FAILED
ARTICLE_GENERATION_FAILED
FACT_CHECK_FAILED
FORMAT_CHECK_FAILED
DUPLICATE_ARTICLE
WECHAT_TOKEN_FAILED
COVER_UPLOAD_FAILED
IMAGE_UPLOAD_FAILED
DRAFT_CREATE_FAILED
PUBLISH_SUBMIT_FAILED
PUBLISH_REJECTED
PUBLISH_TIMEOUT
```

失败时必须：

1. 停止后续流程。
2. 保存错误日志。
3. 不得强行发布。
4. 输出失败原因。

---

## 13. 发布日志设计

每次运行生成一个日志文件：

```text
data/publish_logs/2026-05-15_llm_post_training.json
```

示例：

```json
{
  "run_id": "20260515-093000-llm-post-training",
  "topic": "llm_post_training",
  "status": "published",
  "started_at": "2026-05-15T09:30:00+08:00",
  "finished_at": "2026-05-15T09:36:20+08:00",
  "selected_paper": {
    "paper_id": "arxiv:xxxx.xxxxx",
    "title": "...",
    "url": "...",
    "score": 91
  },
  "article": {
    "title": "一文读懂 XXX：大模型后训练的新思路",
    "markdown_path": "data/articles/xxxx.md",
    "html_path": "data/rendered/xxxx.html",
    "word_count": 4520
  },
  "quality_report": {
    "passed": true,
    "total_score": 91,
    "fact_score": 94,
    "citation_score": 90,
    "format_score": 93
  },
  "wechat": {
    "draft_media_id": "...",
    "publish_id": "...",
    "publish_status": "success"
  },
  "errors": []
}
```

---

## 14. 定时任务设计

### 14.1 本地 Cron

```bash
30 9 * * 1,3,5 cd /home/paper-wechat-agent && /usr/bin/python -m src.main auto-publish --topic llm_post_training --days 7 --auto-publish
```

### 14.2 GitHub Actions

```yaml
name: Auto Publish WeChat Paper Article

on:
  schedule:
    - cron: "30 1 * * 1,3,5"
  workflow_dispatch:

jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - name: Install dependencies
        run: pip install -r requirements.txt
      - name: Auto publish
        env:
          WECHAT_APPID: ${{ secrets.WECHAT_APPID }}
          WECHAT_APPSECRET: ${{ secrets.WECHAT_APPSECRET }}
          OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
          SEMANTIC_SCHOLAR_API_KEY: ${{ secrets.SEMANTIC_SCHOLAR_API_KEY }}
        run: |
          python -m src.main auto-publish \
            --topic llm_post_training \
            --days 7 \
            --auto-publish
```

### 14.3 主题轮换

```yaml
weekly_plan:
  monday:
    topic: "llm_post_training"
    title_prefix: "大模型后训练论文精读"
  wednesday:
    topic: "multimodal_llm"
    title_prefix: "多模态大模型论文精读"
  friday:
    topic: "agent"
    title_prefix: "Agent 前沿论文精读"
  sunday:
    topic: "weekly_paper_digest"
    title_prefix: "本周 AI 前沿论文精选"
```

---

## 15. MVP 开发计划

### 第一阶段：CLI 最小闭环

目标：一句命令生成公众号 Markdown。

实现内容：

```text
arXiv 搜索
论文打分
PDF 下载
PDF 文本解析
生成论文精读 Markdown
保存到 data/articles/
```

验收标准：

```text
python -m src.main auto-publish --topic llm_post_training --no-publish
```

能够生成一篇完整 Markdown 文章。

---

### 第二阶段：公众号草稿箱

目标：自动创建微信公众号草稿。

实现内容：

```text
Markdown 转 HTML
封面图上传
正文图片上传
创建草稿
保存 draft media_id
```

验收标准：

```text
运行命令后，公众号后台草稿箱出现文章。
```

---

### 第三阶段：全自动发布

目标：自动提交发布。

实现内容：

```text
quality_gate
publish_draft
poll_publish_status
published_index.json
publish_logs
```

验收标准：

```text
文章自动发布成功，并能在日志中看到 publish_id 和发布状态。
```

---

### 第四阶段：Codex Skill

目标：Codex 一句话触发流程。

实现内容：

```text
skills/paper-wechat-auto-publisher/SKILL.md
脚本入口
Codex 调用说明
```

验收标准：

```text
在 Codex 中输入自然语言任务，可以触发 auto-publish 命令。
```

---

### 第五阶段：MCP Server

目标：多工具可调用。

实现内容：

```text
mcp_server/server.py
mcp_server/tools.py
auto_publish_article tool
search_papers tool
write_wechat_article tool
publish_wechat_draft tool
```

验收标准：

```text
Codex / Cursor / 其他 MCP Client 可以调用 paper-wechat 工具。
```

---

## 16. 文章生成标准

每篇公众号文章必须包含：

```text
1. 为什么要读这篇论文？
2. 论文基本信息
3. 这篇论文解决了什么问题？
4. 核心方法拆解
5. 创新点总结
6. 实验结果分析
7. 这篇论文有什么不足？
8. 对项目实践有什么启发？
9. 面试可能怎么问？
10. 总结
```

文章风格：

```text
不要写成论文摘要翻译。
不要只写“本文提出 XXX，效果很好”。
要写清楚“为什么提出、怎么做、为什么有效、实验是否可信、有什么局限、能否迁移到项目”。
```

推荐标题格式：

```text
一文读懂 XXX：大模型后训练的新思路
论文精读｜XXX 如何提升多模态视觉推理能力？
从 SFT 到 GRPO：大模型推理能力到底是怎么训练出来的？
Agent 为什么不只是 Prompt？从最新论文看工具调用与规划能力
```

---

## 17. 风险控制

### 17.1 幻觉风险

风险：模型编造论文贡献、实验结果或作者观点。

解决方案：

```text
关键结论绑定论文原文段落
fact_checker 二次检查
不确定内容用“可能”“论文声称”“我的理解是”区分
```

### 17.2 重复发布风险

风险：同一论文重复发布。

解决方案：

```text
published_index.json
标题相似度检测
arXiv ID 检测
PDF URL 检测
```

### 17.3 公众号接口失败

风险：token 失效、IP 白名单错误、素材上传失败、发布失败。

解决方案：

```text
token 缓存与刷新
错误码解析
失败重试
状态机停止
日志记录
```

### 17.4 版权风险

风险：大段复制论文原文或搬运图表。

解决方案：

```text
避免长段直接引用
论文图表优先重画或文字解释
保留论文链接
标注论文来源
```

### 17.5 质量风险

风险：文章机器味过重，缺少个人观点。

解决方案：

```text
固定加入“我的理解”
固定加入“项目启发”
固定加入“面试可能怎么问”
固定加入“局限性分析”
```

---

## 18. 测试计划

### 18.1 单元测试

```text
ArxivCollector.search
PaperScorer.score
PdfParser.parse
SectionExtractor.extract
MarkdownToWechatRenderer.render
HtmlValidator.validate
QualityGate.check
WechatClient.get_access_token
WechatClient.create_draft
```

### 18.2 集成测试

测试流程：

```text
collect → rank → parse → write → render
```

公众号接口测试：

```text
get_access_token → upload_cover → create_draft
```

正式发布接口单独测试，避免误发。

### 18.3 端到端测试

```bash
python -m src.main auto-publish \
  --topic llm_post_training \
  --days 7 \
  --no-publish
```

通过后再测试：

```bash
python -m src.main auto-publish \
  --topic llm_post_training \
  --days 7 \
  --auto-publish
```

---

## 19. 版本路线图

### v0.1

```text
arXiv 搜索
PDF 下载
Markdown 文章生成
本地保存
```

### v0.2

```text
论文打分
PDF 章节解析
公众号 HTML 渲染
草稿创建
```

### v0.3

```text
QualityGate
自动发布
发布日志
重复检测
```

### v0.4

```text
Codex Skill
MCP Server
多主题配置
定时任务
```

### v0.5

```text
OpenReview 集成
Semantic Scholar 增强
Hugging Face Papers 热度信号
自动封面生成
```

### v1.0

```text
稳定全自动发布
发布后监控
失败通知
文章质量评分看板
多账号支持
```

---

## 20. 推荐开发顺序

最推荐的实现顺序：

```text
1. 搭建项目结构
2. 实现 arXiv 搜索
3. 实现论文打分
4. 实现 PDF 下载和解析
5. 实现文章生成
6. 实现事实检查
7. 实现 Markdown 转公众号 HTML
8. 实现微信公众号 access token
9. 实现封面上传
10. 实现创建草稿
11. 实现发布草稿
12. 实现发布状态轮询
13. 实现日志和 published_index
14. 接入 Codex Skill
15. 接入 MCP Server
16. 接入定时任务
```

---

## 21. 最小可用命令

最终第一版应该支持：

```bash
python -m src.main auto-publish \
  --query "large language model post-training reasoning GRPO" \
  --days 7 \
  --auto-publish
```

执行效果：

```text
1. 搜索最近 7 天相关论文
2. 选择最值得写的一篇
3. 生成公众号精读文章
4. 通过质量门禁
5. 上传封面和正文图片
6. 创建公众号草稿
7. 自动发布
8. 保存发布日志
```

---

## 22. 结论

Paper2Wechat 的本质不是一个简单的“公众号发布脚本”，而是一个完整的 AI 内容生产系统。

它的核心价值在于：

```text
自动追踪前沿论文
自动理解论文内容
自动生成高质量技术文章
自动执行事实与质量检查
自动发布到微信公众号
```

第一版不要追求功能复杂，而要先跑通主链路：

```text
arXiv → PDF → 精读文章 → 质量检查 → 微信草稿 → 自动发布
```

只要这条链路稳定，后续再逐步加入 OpenReview、Semantic Scholar、Hugging Face Papers、MCP、Codex Skill、定时发布和质量看板。

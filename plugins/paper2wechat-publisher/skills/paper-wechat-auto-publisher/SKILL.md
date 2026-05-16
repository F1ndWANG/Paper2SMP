# Paper2Wechat Publisher

Use this skill when the user asks Codex to generate, draft, or publish a WeChat Official Account article from an AI paper topic or paper URL.

## Default Behavior

- Generate academically structured close-reading articles that explain the research question, method mechanism, experimental evidence, contribution boundary, and practical implication in plain Chinese.
- Prefer topic-centered covers built from the paper theme and title instead of generic product branding.
- If the user asks to "生成到公众号", "发到草稿箱", "草稿", or "公众号文章", call `create_wechat_draft_tool`.
- If the user only wants to review locally, call `generate_article_tool`.
- Do not call `publish_wechat_article_tool` by default because this account cannot use the official publish API; the normal final state is a WeChat draft.
- Before the first real draft or publish in a session, call `preflight_tool`.
- Prefer `query` for free-form Chinese or English themes. Use `topic` only for configured topic keys such as `latest_ai`, `llm_post_training`, `multimodal_llm`, `agent`, or `aigc_generation`.
- For a specific arXiv URL, pass `paper_url`.

## MCP Tools

- `preflight_tool()`: checks DeepSeek/OpenAI and WeChat token connectivity.
- `generate_article_tool(topic?, query?, paper_url?, days=7, top_k=5)`: generates local Markdown/HTML only.
- `create_wechat_draft_tool(topic?, query?, paper_url?, days=7, top_k=5)`: creates a real WeChat draft but does not submit publish.
- `publish_wechat_article_tool(topic?, query?, paper_url?, days=7, top_k=5)`: legacy optional path only if the account later receives official publish API permission.
- `publish_existing_article_tool(article_json, publish=false)`: drafts or publishes an existing generated article JSON.
- `update_existing_draft_tool(article_json, media_id, index=0)`: replaces an existing WeChat draft with a regenerated article.

## Examples

User: `帮我按大模型后训练主题生成一篇公众号草稿`

Call:

```text
preflight_tool()
create_wechat_draft_tool(query="大模型后训练 最新 reasoning GRPO 论文", days=7, top_k=5)
```

User: `按多模态大模型视觉推理主题生成一篇公众号草稿`

Call:

```text
preflight_tool()
create_wechat_draft_tool(query="多模态大模型 视觉推理 最新论文", days=7, top_k=5)
```

User: `精读 https://arxiv.org/abs/1706.03762 并发到公众号草稿箱`

Call:

```text
preflight_tool()
create_wechat_draft_tool(paper_url="https://arxiv.org/abs/1706.03762")
```

User: `用修正版替换草稿箱里 media_id=xxx 的文章`

Call:

```text
preflight_tool()
update_existing_draft_tool(article_json="data/articles/<paper>.json", media_id="xxx")
```

## Safety

Draft creation is blocked by the project if quality checks or HTML validation fail. Generated articles include a model-figure candidate when the PDF contains an architecture/framework figure.

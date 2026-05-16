# Paper2Wechat

`Paper2Wechat` is a local Python project that turns recent AI papers into Chinese WeChat Official Account draft articles.

## Current Capabilities

- collect and rank recent AI papers;
- download and parse PDFs;
- extract a paper figure candidate and insert it into the article;
- generate academically structured Chinese close-reading articles with an OpenAI-compatible model such as DeepSeek;
- render WeChat-compatible HTML and generate a topic-centered cover image;
- run local quality checks;
- create a real WeChat draft;
- replace an existing WeChat draft with a regenerated article;
- expose the workflow through CLI, MCP tools, and a Codex plugin.

Current production boundary:

```text
generate article -> create or update WeChat draft -> publish manually in WeChat backend
```

The code still keeps a legacy publish path, but the current account should treat **draft creation** as the stable final step.

## Quick Start

```powershell
python -m pip install -r requirements.txt
python -m src.main preflight
python -m src.main draft --topic latest_ai
```

Custom topic:

```powershell
python -m src.main draft --query "大模型后训练 GRPO 推理能力 最新论文"
```

Update an existing draft:

```powershell
python -m src.main wechat-update-draft --article-json data/articles/<paper>.json --media-id <media-id>
```

## Codex Plugin

Local plugin source:

```text
plugins/paper2wechat-publisher/
```

Install or refresh it:

```powershell
powershell -ExecutionPolicy Bypass -File .\plugins\paper2wechat-publisher\scripts\install_home_plugin.ps1
```

Use it in Codex:

```text
@paper2wechat-publisher 按 AI 最新论文生成一篇公众号文章并放到草稿箱
```

## Key Commands

```powershell
python -m src.main preflight
python -m src.main draft --topic latest_ai
python -m src.main draft --query "..."
python -m src.main wechat-update-draft --article-json data/articles/<paper>.json --media-id <media-id>
python -m src.main published-index
```

## Project Layout

```text
configs/      runtime configuration
docs/         project documentation
mcp_server/   MCP tool surface
plugins/      Codex plugin package
src/          application code
tests/        regression tests
```

Generated runtime content is intentionally excluded from the project tree:

```text
data/
__pycache__/
.pytest_cache/
pytest-cache-files-*/
```

## Documentation

- [Documentation index](E:/Paper2SMP/docs/README.md)
- [Plugin usage guide](E:/Paper2SMP/docs/PLUGIN_USAGE_GUIDE.md)
- [Plugin setup](E:/Paper2SMP/docs/CODEX_PLUGIN_SETUP.md)
- [Development specification](E:/Paper2SMP/docs/DEVELOPMENT_SPEC.md)

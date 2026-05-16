# Codex Plugin Setup

This document covers installation only. For day-to-day use, see `PLUGIN_USAGE_GUIDE.md`.

## 1. Required Files

```text
plugins/paper2wechat-publisher/
.agents/plugins/marketplace.json
.mcp.json
```

The plugin reads secrets from the project root `.env`; do not place secrets inside `plugins/`.

## 2. Required Configuration

Project root `.env`:

```env
OPENAI_API_KEY=...
OPENAI_MODEL=deepseek-v4-flash
OPENAI_BASE_URL=https://api.deepseek.com

WECHAT_APPID=...
WECHAT_APPSECRET=...
WECHAT_AUTHOR=或许
PAPER2WECHAT_DRY_RUN=true
```

For real WeChat draft creation, the current machine IP must also be added to the WeChat Official Account IP whitelist.

## 3. Install Dependencies

Run from the project root:

```powershell
python -m pip install -r requirements.txt
```

## 4. Install Or Refresh The Plugin

Run from the project root:

```powershell
powershell -ExecutionPolicy Bypass -File .\plugins\paper2wechat-publisher\scripts\install_home_plugin.ps1
```

The script:

1. copies plugin metadata and skill files to `~/plugins/paper2wechat-publisher`;
2. updates `~/.agents/plugins/marketplace.json`;
3. registers `paper2wechat-local` in `~/.codex/config.toml`;
4. enables `paper2wechat-publisher@paper2wechat-local`.

## 5. Reload Codex

After install or refresh:

1. fully quit Codex;
2. reopen Codex;
3. start a new thread before testing `@paper2wechat-publisher`.

## 6. Verification

Run:

```powershell
python -m src.main preflight
```

Then in a new Codex thread:

```text
@paper2wechat-publisher 按 AI 最新论文生成一篇公众号文章并放到草稿箱
```

## 7. When To Reinstall

- If you changed `src/`, `mcp_server/`, or `configs/`: restart Codex only.
- If you changed files under `plugins/paper2wechat-publisher/`: rerun the install script, then restart Codex.

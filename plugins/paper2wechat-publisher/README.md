# Paper2Wechat Publisher Plugin

This repo-local Codex plugin exposes the project's MCP server and skill instructions so Codex can generate WeChat Official Account drafts directly from a topic.

Generated drafts use an academic close-reading style and topic-centered covers by default.

The plugin reads credentials from the repository root `.env`; do not store secrets in the plugin folder.

Primary MCP tools:

- `preflight_tool`
- `generate_article_tool`
- `create_wechat_draft_tool`
- `update_existing_draft_tool`
- `publish_existing_article_tool`

Normal final output is a WeChat draft. Use the official publish tool only if the account later receives WeChat publish API permission.

Install or refresh the home-local Codex plugin with:

```powershell
powershell -ExecutionPolicy Bypass -File .\plugins\paper2wechat-publisher\scripts\install_home_plugin.ps1
```

This copies plugin metadata and skill files into the current user's Codex plugin directory, while keeping the runtime server pointed at this repository checkout.
It also registers and enables the local marketplace in `~/.codex/config.toml`, which is required before the plugin can appear in Codex plugin discovery.

Project docs:

- `docs/PLUGIN_USAGE_GUIDE.md`
- `docs/CODEX_PLUGIN_SETUP.md`

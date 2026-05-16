# Paper2Wechat 插件使用手册

本文档只讲实际使用和更新。安装步骤见 `CODEX_PLUGIN_SETUP.md`。

## 1. 当前能做什么

当前插件可以：

1. 按主题收集近期 AI 论文；
2. 自动筛选候选论文；
3. 解析 PDF；
4. 生成更偏学术精读风格的中文文章；
5. 插入论文模型图；
6. 按论文主题生成封面；
7. 创建公众号草稿；
8. 用修正版覆盖已有草稿。

稳定生产流程：

```text
自动生成草稿 -> 人工检查 -> 手动发布
```

## 2. 在 Codex 中使用

### 2.1 生成最新 AI 论文草稿

```text
@paper2wechat-publisher 按 AI 最新论文生成一篇公众号文章并放到草稿箱
```

### 2.2 按主题生成草稿

```text
@paper2wechat-publisher 按“大模型后训练 GRPO 推理能力”生成一篇公众号草稿
```

### 2.3 精读指定论文

```text
@paper2wechat-publisher 精读 https://arxiv.org/abs/1706.03762 并放到公众号草稿箱
```

### 2.4 只生成文章，不写入草稿箱

```text
@paper2wechat-publisher 先按“多模态大模型视觉推理”生成文章给我预览，不要写入公众号草稿箱
```

### 2.5 替换已有草稿

```text
@paper2wechat-publisher 用修正版替换草稿箱里 media_id=xxx 的文章
```

## 3. 插件内部流程

默认创建草稿：

```text
preflight_tool()
create_wechat_draft_tool(...)
```

替换已有草稿：

```text
preflight_tool()
update_existing_draft_tool(...)
```

生成的文章默认强调：

```text
研究问题 -> 方法机制 -> 实验依据 -> 贡献边界 -> 实践启示
```

封面默认以论文主题和论文题名为主，不再把项目名作为主视觉。

## 4. 常用命令行

检查配置：

```powershell
python -m src.main preflight
```

创建草稿：

```powershell
python -m src.main draft --topic latest_ai
python -m src.main draft --query "大模型后训练 GRPO 推理能力 最新论文"
```

本地预览：

```powershell
python -m src.main draft --query "大模型后训练 GRPO 推理能力 最新论文" --dry-run
```

覆盖已有草稿：

```powershell
python -m src.main wechat-update-draft --article-json data/articles/<paper>.json --media-id <media-id>
```

## 5. 本地修改后如何更新

### 5.1 改业务代码

如果你改的是：

```text
src/
mcp_server/
configs/
```

只需要：

1. 保存文件；
2. 重启 Codex 或新开线程。

### 5.2 改插件文件

如果你改的是：

```text
plugins/paper2wechat-publisher/.codex-plugin/plugin.json
plugins/paper2wechat-publisher/.mcp.json
plugins/paper2wechat-publisher/skills/paper-wechat-auto-publisher/SKILL.md
plugins/paper2wechat-publisher/README.md
```

执行：

```powershell
powershell -ExecutionPolicy Bypass -File .\plugins\paper2wechat-publisher\scripts\install_home_plugin.ps1
```

然后重启 Codex，并在新线程中使用。

## 6. 常见问题

### 输入 `@` 看不到插件

1. 重新执行安装脚本；
2. 完全退出并重启 Codex；
3. 在新线程里测试；
4. 检查 `~/.codex/config.toml` 是否包含：

```toml
[marketplaces.paper2wechat-local]
[plugins."paper2wechat-publisher@paper2wechat-local"]
enabled = true
```

### 插件能显示但无法创建草稿

先运行：

```powershell
python -m src.main preflight
```

重点检查：

1. LLM 配置是否可用；
2. 微信 `AppID` / `AppSecret` 是否正确；
3. 当前 IP 是否已加入白名单；
4. `.env` 是否还在项目根目录。

### 为什么现在不是自动发布

因为当前公众号账号没有官方自动发布接口权限。现阶段以“生成草稿”为正式生产路径。

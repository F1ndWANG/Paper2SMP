$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
$pluginName = "paper2wechat-publisher"
$sourcePlugin = Join-Path $repoRoot "plugins\$pluginName"
$homeRoot = $HOME
$marketplaceRoot = Join-Path $homeRoot ".codex\marketplaces\paper2wechat-local"
$homePlugin = Join-Path $marketplaceRoot "plugins\$pluginName"
$homeMarketplaceDir = Join-Path $marketplaceRoot ".agents\plugins"
$homeMarketplace = Join-Path $homeMarketplaceDir "marketplace.json"
$codexConfig = Join-Path $homeRoot ".codex\config.toml"

if (-not (Test-Path -LiteralPath $sourcePlugin)) {
    throw "Source plugin not found: $sourcePlugin"
}

New-Item -ItemType Directory -Force -Path (Join-Path $homePlugin ".codex-plugin") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $homePlugin "scripts") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $homePlugin "skills\paper-wechat-auto-publisher") | Out-Null
New-Item -ItemType Directory -Force -Path $homeMarketplaceDir | Out-Null

Copy-Item -LiteralPath (Join-Path $sourcePlugin ".codex-plugin\plugin.json") -Destination (Join-Path $homePlugin ".codex-plugin\plugin.json") -Force
Copy-Item -LiteralPath (Join-Path $sourcePlugin ".mcp.json") -Destination (Join-Path $homePlugin ".mcp.json") -Force
Copy-Item -LiteralPath (Join-Path $sourcePlugin "README.md") -Destination (Join-Path $homePlugin "README.md") -Force
Copy-Item -LiteralPath (Join-Path $sourcePlugin "skills\paper-wechat-auto-publisher\SKILL.md") -Destination (Join-Path $homePlugin "skills\paper-wechat-auto-publisher\SKILL.md") -Force

$repoLiteral = $repoRoot.Replace("'", "''")
$runMcp = @"
`"`"`"Launch Paper2Wechat MCP server from the source project checkout.`"`"`"

from __future__ import annotations

import os
import sys
from pathlib import Path


REPO_ROOT = Path(r'$repoLiteral')


def main() -> None:
    if not REPO_ROOT.exists():
        raise SystemExit(f"Paper2Wechat repo not found: {REPO_ROOT}")
    os.chdir(REPO_ROOT)
    sys.path.insert(0, str(REPO_ROOT))
    from mcp_server.server import main as server_main

    server_main()


if __name__ == "__main__":
    main()
"@
Set-Content -LiteralPath (Join-Path $homePlugin "scripts\run_mcp.py") -Value $runMcp -Encoding UTF8

$marketplace = @{
    name = "paper2wechat-local"
    interface = @{
        displayName = "Paper2Wechat Local"
    }
    plugins = @(
        @{
            name = $pluginName
            source = @{
                source = "local"
                path = "./plugins/$pluginName"
            }
            policy = @{
                installation = "INSTALLED_BY_DEFAULT"
                authentication = "ON_USE"
            }
            category = "Productivity"
        }
    )
} | ConvertTo-Json -Depth 10
Set-Content -LiteralPath $homeMarketplace -Value $marketplace -Encoding UTF8

if (Test-Path -LiteralPath $codexConfig) {
    $configText = Get-Content -Raw -LiteralPath $codexConfig
    $marketplaceHeader = "[marketplaces.paper2wechat-local]"
    $marketplaceSource = "\\?\$marketplaceRoot"
    if (-not $configText.Contains($marketplaceHeader)) {
        $timestamp = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
        $configText += @"

[marketplaces.paper2wechat-local]
last_updated = "$timestamp"
source_type = "local"
source = '$marketplaceSource'
"@
    } else {
        $configText = [regex]::Replace(
            $configText,
            "(?ms)(\[marketplaces\.paper2wechat-local\].*?^source\s*=\s*)'.*?'",
            "`${1}'$marketplaceSource'"
        )
    }

    $pluginHeader = '[plugins."paper2wechat-publisher@paper2wechat-local"]'
    if (-not $configText.Contains($pluginHeader)) {
        $configText += @"

[plugins."paper2wechat-publisher@paper2wechat-local"]
enabled = true
"@
    }

    Set-Content -LiteralPath $codexConfig -Value $configText -Encoding UTF8
}

Write-Output "Installed plugin to $homePlugin"
Write-Output "Registered marketplace at $homeMarketplace"
Write-Output "Registered Codex marketplace in $codexConfig"

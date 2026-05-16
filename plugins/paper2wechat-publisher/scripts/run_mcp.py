from __future__ import annotations

import os
import sys
from pathlib import Path


def main() -> None:
    plugin_root = Path(__file__).resolve().parents[1]
    repo_root = plugin_root.parents[1]
    os.chdir(repo_root)
    sys.path.insert(0, str(repo_root))
    from mcp_server.server import main as server_main

    server_main()


if __name__ == "__main__":
    main()


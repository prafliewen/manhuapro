#!/usr/bin/env python3
"""漫画创作系统 - 基于 SenseNova API 的 AI 漫画生成工具"""

import os
import sys

# 优先从环境变量读取 API Key
# 如果已在终端执行 export SENSENOVA_API_KEY=xxx，这里自动生效
# 也可在 ~/.zshrc 中添加: export SENSENOVA_API_KEY="sk-..."
if "SENSENOVA_API_KEY" not in os.environ or not os.environ["SENSENOVA_API_KEY"]:
    print("""
⚠️ 请先设置 SenseNova API Key:

  export SENSENOVA_API_KEY=*** 你的 sk- 开头的 key"

或者写入 ~/.zshrc 永久生效:
  echo 'export SENSENOVA_API_KEY="你的 sk- 开头的 key"' >> ~/.zshrc
  source ~/.zshrc
""")
    sys.exit(1)

from comic_system.cli import main

if __name__ == "__main__":
    main()

"""SenseNova API 配置模块 — 支持 .env 覆盖"""

import os


# SenseNova API 配置
SENSENOVA_BASE_URL = "https://token.sensenova.cn/v1"

# 从环境变量读取 API Key
API_KEY = os.environ.get("SENSENOVA_API_KEY", "")

# 模型 ID — 可通过 .env 环境变量覆盖
MODEL_FLASH_LITE   = os.environ.get("COMIC_DESCRIBE_MODEL", "sensenova-6.7-flash-lite")
MODEL_DEEPSEEK     = os.environ.get("COMIC_STORY_MODEL",    "deepseek-v4-flash")
MODEL_U1_FAST      = os.environ.get("COMIC_IMAGE_MODEL",   "sensenova-u1-fast")

# U1 Fast 支持的所有尺寸（宽x高）
PANEL_SIZES = {
    "2:3":    (1664, 2496),
    "3:2":    (2496, 1664),
    "3:4":    (1760, 2368),
    "4:3":    (2368, 1760),
    "4:5":    (1824, 2272),
    "5:4":    (2272, 1824),
    "1:1":    (2048, 2048),
    "16:9":   (2752, 1536),
    "9:16":   (1536, 2752),
    "21:9":   (3072, 1376),
    "9:21":   (1344, 3136),
}

# 默认漫画面板尺寸（竖条适合手机阅读）
DEFAULT_PANEL_SIZE = "4:5"

# 自动格数模式下 AI 建议的最小/最大格数
AUTO_PANEL_MIN = 4
AUTO_PANEL_MAX = 30

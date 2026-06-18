# Comic Studio — 漫画创作系统 V2 升级计划

## 目标
将 CLI 工具升级为完整的 Flask Web 应用，提供：
- 可视化 Web 界面
- 分步向导式创作流程
- 漫画画廊与历史管理
- 专业的漫画阅读器
- API Key 安全管理

## 架构

```
test1/
├── app.py                    # Flask 应用入口
├── requirements.txt          # 依赖
├── .env                      # API Key 配置（gitignore）
├── comic_system/             # 核心引擎（重构）
│   ├── __init__.py
│   ├── config.py
│   ├── sensenova_client.py   # API 封装（增强错误处理、重试）
│   ├── story_generator.py    # 故事生成
│   ├── panel_describer.py    # 分镜描述
│   ├── image_generator.py    # 图片生成（修复嵌套目录bug）
│   ├── comic_assembler.py    # HTML 拼装 + 多布局
│   └── pipeline.py           # 完整创作流程编排
├── static/
│   ├── css/
│   │   └── style.css         # 全局样式（暗色主题）
│   └── js/
│       └── app.js            # 前端交互逻辑
├── templates/
│   ├── base.html             # 基础模板
│   ├── index.html            # 首页 / 画廊
│   ├── create.html           # 创作向导
│   ├── preview.html          # 故事预览
│   ├── generating.html       # 生成进度页
│   ├── view.html             # 漫画阅读器
│   ├── settings.html         # 设置页
│   └── gallery.html          # 历史画廊
├── output/                   # 输出目录
└── run_full.py / main.py     # (保留但简化)
```

## 实施步骤

1. 安装 Flask 依赖
2. 重构核心引擎（修复bug + pipeline编排）
3. 构建 Flask 应用 + 路由
4. 创建前端模板（暗色主题 UI）
5. 实现漫画阅读器
6. 实现进度轮询机制
7. 端到端测试验证

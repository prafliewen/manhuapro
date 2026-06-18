# 漫画创作系统 Implementation Plan

> **Goal:** 基于 SenseNova API 构建一个 CLI 漫画创作系统
> **Architecture:** SenseNova API 管道 — DeepSeek V4 Flash (故事/脚本) → SenseNova 6.7 Flash-Lite (分镜描述) → SenseNova U1 Fast (信息图面板生成) → HTML 拼装
> **Tech Stack:** Python 3, httpx, Pillow, Jinja2, SenseNova API

---

### Task 1: 项目结构和 SenseNova API 客户端

**Objective:** 搭建项目骨架，封装 SenseNova API 调用

**Files:**
- Create: `comic_system/__init__.py`
- Create: `comic_system/sensenova_client.py`
- Create: `comic_system/config.py`

**Step 1: 创建目录结构并安装依赖**

Run:
```bash
cd /Users/prafliewen/hermes_projects/test1
mkdir -p comic_system output
```

安装依赖:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install httpx pillow jinja2
```

**Step 2: 创建 `comic_system/__init__.py`**

空包文件。

**Step 3: 创建 `comic_system/config.py`**

配置模块，从环境变量读取 SENSENOVA_API_KEY。

**Step 4: 创建 `comic_system/sensenova_client.py`**

封装 SenseNova API 的三个核心调用：
1. `chat_completion(model, messages, **kwargs)` — 通用对话
2. `deepseek_chat(messages, **kwargs)` — DeepSeek 推理
3. `generate_image(prompt, size, n)` — U1 Fast 图像生成

### Task 2: 故事生成器

**Objective:** 使用 DeepSeek V4 Flash 自动生成漫画故事、角色设定和分幕

**Files:**
- Create: `comic_system/story_generator.py`

**Step 1: 创建 `story_generator.py`**

功能：
- `generate_story(theme, style)` → 生成包含角色设定、故事大纲、各幕情节的完整故事
- `generate_script(story, panel_count)` → 输出 JSON 格式分页脚本

使用 `response_format={"type": "json_object"}` 确保结构化输出。

### Task 3: 分镜描述生成器

**Objective:** 将每一幕/每一格转换为 U1 Fast 可用的详细图像描述提示词

**Files:**
- Create: `comic_system/panel_describer.py`

**Step 1: 创建 `panel_describer.py`**

功能：
- `describe_panel(scene_desc, panel_index)` → 将文字场景转为信息图风格的详细 prompt
- U1 Fast 最佳尺寸映射

### Task 4: 图像生成器

**Objective:** 调用 U1 Fast 逐格生成漫画面板图片

**Files:**
- Create: `comic_system/image_generator.py`

**Step 1: 创建 `image_generator.py`**

功能：
- `generate_panel(prompt, panel_index)` → 调用 images/generations 接口，下载并保存图片
- 支持异步并发生成多格
- 图片下载和缓存

### Task 5: 漫画拼装器

**Objective:** 将所有面板组装成漫画阅读 HTML

**Files:**
- Create: `comic_system/comic_assembler.py`
- Create: `comic_system/templates/comic.html.j2`

**Step 1: 创建 `comic_assembler.py`**

功能：
- `assemble_comic(panels, story_title, layout)` → 生成 HTML 漫画
- 支持多种布局：竖排单列、网格、Manga 左右阅读

**Step 2: 创建 Jinja2 模板**

漫画展示 HTML 模板，包含：
- 标题、角色介绍
- 逐格漫画排列
- 对白气泡 CSS 样式
- 信息图风格适配

### Task 6: CLI 入口和主流程

**Objective:** 构建完整的命令行工具

**Files:**
- Create: `comic_system/cli.py`
- Create: `main.py`

**Step 1: 创建 `main.py`**

argparse CLI：
- `python main.py create --theme "..." --style "..." --panels 6`
- 支持指定输出目录
- 支持指定布局方式

**Step 2: 完整流程编排**

```python
1. 用户输入主题/风格 → generate_story()
2. 从故事生成分镜脚本 → generate_script()
3. 每格生成图像描述 → describe_panel()
4. 逐格生成图片 → generate_panel()
5. 拼装完成 → assemble_comic()
6. 输出最终 HTML
```

### Task 7: 测试和验证

**Objective:** 端到端验证系统可运行

**Step 1: 验证 API 连接**

测试 SENSENOVA_API_KEY 是否正确配置，调用 models list 确认。

**Step 2: 完整运行测试**

```bash
cd /Users/prafliewen/hermes_projects/test1
SENSENOVA_API_KEY="xxx" python main.py create --theme "一个程序员和AI助手的故事" --style "可爱信息图风格" --panels 4 --layout "vertical"
```

**Verification:** 在 output/ 下生成 comic_xxx/index.html，浏览器打开可查看漫画。
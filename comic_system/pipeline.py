"""漫画创作流水线 — 故事生成 → 分镜描述 → 图像生成 → HTML 拼装

提供 run_pipeline() 一站式编排入口。
"""

import os
import json
from pathlib import Path
from typing import Optional

from .sensenova_client import SenseNovaClient
from .story_generator import StoryGenerator
from .panel_describer import PanelDescriber
from .image_generator import ImageGenerator
from .comic_assembler import ComicAssembler


def run_pipeline(
    theme: str,
    style: str = "可爱信息图风格",
    panel_count: int = 6,
    panel_size: str = "4:5",
    panel_layout: str = "vertical",
    output_dir: str = "output",
    api_key: Optional[str] = None,
    use_ai_optimization: bool = False,
    progress_callback: Optional[callable] = None,
    story_text: Optional[str] = None,
) -> dict:
    """运行完整的漫画创作流水线

    流程:
      1. 使用 DeepSeek V4 Flash 生成剧本 (JSON)
      2. 将剧本转为 U1 Fast 图像生成提示词
      3. 逐格调用 U1 Fast 生成图片
      4. 拼装为 HTML 漫画

    Args:
        theme: 漫画主题
        style: 视觉风格 (默认: 可爱信息图风格)
        panel_count: 面板格数 (默认: 6)
        panel_size: 面板尺寸比例 (默认: "4:5")
        panel_layout: HTML 布局模式 (默认: "vertical")
        output_dir: 输出根目录 (默认: "output")，实际为 output/<title>/
        api_key: 可选，覆盖环境变量的 SENSENOVA_API_KEY
        use_ai_optimization: 是否使用 Flash-Lite 优化图像提示词

    Returns:
        dict: {
            "story": dict,           # 完整故事剧本
            "panels": list[dict],    # 面板生成结果 (含 local_path)
            "html_path": str,        # HTML 文件绝对路径
            "output_dir": str,       # 实际输出目录
        }

    Raises:
        ValueError: 主题为空或必要 API 未配置
        RuntimeError: 生成过程中出错
    """
    # ── 校验 ────────────────────────────────────────────────
    if not theme or not theme.strip():
        raise ValueError("主题不能为空")

    # ── 初始化客户端 ────────────────────────────────────────
    client = SenseNovaClient(api_key=api_key) if api_key else SenseNovaClient()

    # Step 1 ── 生成故事剧本 ─────────────────────────────────
    print(f"{'='*60}")
    print(f"  📝 Step 1/4：生成故事剧本（DeepSeek V4 Flash）")
    print(f"  主题：{theme}  |  风格：{style}  |  格数：{panel_count}")
    print(f"{'='*60}")

    story_gen = StoryGenerator(client=client)
    if progress_callback:
        progress_callback(15, "✍️ 故事构思中...")

    if story_text and story_text.strip():
        # 基于用户上传的故事内容改编
        print(f"  📖 使用用户上传的故事内容改编漫画剧本")
        story = story_gen.adapt_story(story_text, style, panel_count)
    else:
        # 基于主题生成
        story = story_gen.generate_script(theme, style, panel_count)

    title = story.get("title", "未命名漫画").strip()
    print(f"  ✓ 标题：{title}")
    print(f"  ✓ 角色：{len(story.get('characters', []))} 个")
    print(f"  ✓ 分格：{len(story.get('panels', []))} 格\n")

    if progress_callback:
        progress_callback(30, "🎨 生成图像描述中...")

    # ── 确定输出目录：output/<标题>/ ────────────────────────
    safe_title = _sanitize_title(title)
    actual_output_dir = str(Path(output_dir) / safe_title)
    Path(actual_output_dir).mkdir(parents=True, exist_ok=True)

    # 保存原始剧本
    script_path = Path(actual_output_dir) / "story_script.json"
    script_path.write_text(
        json.dumps(story, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"  📜 剧本已保存 -> {script_path.resolve()}\n")

    # Step 2 ── 生成图像描述提示词 ──────────────────────────
    print(f"{'='*60}")
    print(f"  🎨 Step 2/4：生成图像描述提示词")
    print(f"{'='*60}")

    describer = PanelDescriber(client=client)
    prompts = describer.describe_panels_batch(
        story.get("panels", []),
        story.get("characters", []),
        style,
        panel_size,
        use_ai_optimization=use_ai_optimization,
    )
    print(f"  ✓ 已生成 {len(prompts)} 个图像提示词\n")

    # Step 3 ── 生成图片 ─────────────────────────────────────
    print(f"{'='*60}")
    print(f"  🖼️  Step 3/4：调用 U1 Fast 逐格生成图片")
    print(f"{'='*60}")

    # output_subdir 留空，图片直接保存到 actual_output_dir/panels/
    img_gen = ImageGenerator(client=client, output_dir=actual_output_dir)

    total = len(prompts)
    panel_results = []
    for i, prompt in enumerate(prompts):
        if progress_callback:
            pct = 35 + int((i / total) * 50)
            progress_callback(pct, f"🖼️ 生成第 {i+1}/{total} 格...")
        result = img_gen.generate_panel(prompt, i + 1, panel_size)
        panel_results.append(result)
        print(f"  ✓ 第 {i+1}/{total} 格 -> {result['local_path']}")

    print()

    # Step 4 ── 拼装 HTML ────────────────────────────────────
    print(f"{'='*60}")
    print(f"  📄 Step 4/4：拼装漫画 HTML")
    print(f"{'='*60}")

    if progress_callback:
        progress_callback(90, "📄 拼装漫画中...")

    assembler = ComicAssembler()
    html_path = assembler.assemble(
        story=story,
        panel_results=panel_results,
        output_dir=actual_output_dir,
        style=style,
        layout=panel_layout,
    )
    print(f"  ✓ HTML 已生成 -> {html_path}\n")

    # ── 返回结果 ────────────────────────────────────────────
    result = {
        "story": story,
        "panels": panel_results,
        "html_path": str(Path(html_path).resolve()),
        "output_dir": str(Path(actual_output_dir).resolve()),
    }

    print(f"{'='*60}")
    print(f"  ✅ 创作完成！")
    print(f"  📖 {result['html_path']}")
    print(f"{'='*60}")

    return result


def _sanitize_title(title: str) -> str:
    """将漫画标题转为安全的目录名"""
    # 替换空格和常见非法字符
    safe = title.replace(" ", "_").replace("/", "_").replace("\\", "_")
    safe = safe.replace(":", "_").replace("*", "_").replace("?", "_")
    safe = safe.replace('"', "_").replace("<", "_").replace(">", "_")
    safe = safe.replace("|", "_")
    # 截断过长的标题
    if len(safe) > 64:
        safe = safe[:64].rstrip("_")
    return safe or "未命名漫画"
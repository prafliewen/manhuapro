#!/usr/bin/env python3
"""漫画创作系统 CLI 入口"""

import json
import sys
from pathlib import Path
from datetime import datetime


def main():
    """漫画创作系统主入口"""
    import argparse

    parser = argparse.ArgumentParser(
        description="🎨 漫画创作系统 - 基于 SenseNova API 的 AI 漫画生成工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 快速创建一篇 6 格漫画
  python main.py create --theme "一只会说话的猫和它的程序员主人"

  # 指定风格和格数
  python main.py create --theme "火星探险" --style "赛博朋克信息图" --panels 4

  # 使用横版布局
  python main.py create --theme "饺子与汤圆的中秋奇遇" --layout horizontal

  # 列出可用模型
  python main.py list-models
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="子命令")

    # create 命令
    create_parser = subparsers.add_parser("create", help="创作新漫画")
    create_parser.add_argument(
        "--theme", "-t",
        required=True,
        help="漫画主题（如：'一个程序员和AI助手的故事'）",
    )
    create_parser.add_argument(
        "--style", "-s",
        default="可爱信息图风格",
        help="漫画视觉风格（默认：可爱信息图风格）",
    )
    create_parser.add_argument(
        "--panels", "-p",
        type=int,
        default=6,
        help="漫画格数（1-200，默认：6）",
    )
    create_parser.add_argument(
        "--layout", "-l",
        default="vertical",
        choices=["vertical", "horizontal", "masonry", "manga"],
        help="排版布局（默认：vertical 竖排）",
    )
    create_parser.add_argument(
        "--output", "-o",
        default=None,
        help="输出目录（默认：output/comic_<时间戳>）",
    )
    create_parser.add_argument(
        "--size",
        default="4:5",
        choices=["2:3", "3:2", "3:4", "4:3", "4:5", "5:4", "1:1", "16:9", "9:16"],
        help="漫画面板尺寸（默认：4:5）",
    )

    # list-models 命令
    subparsers.add_parser("list-models", help="列出 SenseNova 可用模型")

    args = parser.parse_args()

    # 延迟导入，避免未安装依赖时报错
    from comic_system.sensenova_client import SenseNovaClient
    from comic_system.story_generator import StoryGenerator
    from comic_system.panel_describer import PanelDescriber
    from comic_system.image_generator import ImageGenerator
    from comic_system.comic_assembler import ComicAssembler

    if args.command == "list-models":
        client = SenseNovaClient()
        print("\n📋 SenseNova 可用模型：")
        print("-" * 60)
        for m in client.list_models():
            print(f"  {m.get('id', '?')}")
        print()
        return

    if args.command != "create":
        parser.print_help()
        return

    # ====== 开始创作 ======
    theme = args.theme
    style = args.style
    panel_count = min(args.panels, 200)
    if args.panels != panel_count:
        print(f"  ⚠️ 格数已自动截断为 {panel_count}（上限200）")
    layout = args.layout
    size = args.size
    output_dir = args.output or f"output/comic_{datetime.now():%Y%m%d_%H%M%S}"

    print(f"\n{'='*60}")
    print(f"  🎨 漫画创作系统")
    print(f"{'='*60}")
    print(f"  主题：{theme}")
    print(f"  风格：{style}")
    print(f"  格数：{panel_count} 格")
    print(f"  布局：{layout}")
    print(f"  输出：{output_dir}")
    print(f"{'='*60}\n")

    # Step 1: 生成故事剧本
    print("📝 Step 1/4：生成故事剧本（使用 DeepSeek V4 Flash）...")
    story_gen = StoryGenerator()
    story = story_gen.generate_script(theme, style, panel_count)
    print(f"  ✓ 标题：{story.get('title', '（未命名）')}")
    print(f"  ✓ 角色：{len(story.get('characters', []))} 个")
    print(f"  ✓ 分格：{len(story.get('panels', []))} 格\n")

    # Step 2: 生成图像描述
    print("🎨 Step 2/4：生成每格的图像描述提示词...")
    describer = PanelDescriber()
    prompts = describer.describe_panels_batch(
        story.get("panels", []),
        story.get("characters", []),
        style,
        size,
    )
    print(f"  ✓ 已生成 {len(prompts)} 个图像提示词\n")

    # Step 3: 生成图片
    print("🖼️  Step 3/4：调用 U1 Fast 逐格生成图片（每5小时1500次限制）...")
    img_gen = ImageGenerator(output_dir=output_dir)
    panel_results = img_gen.generate_all_panels(prompts, size)

    # Step 4: 拼装漫画
    print("\n📄 Step 4/4：拼装漫画 HTML...")
    assembler = ComicAssembler()
    html_path = assembler.assemble(
        story=story,
        panel_results=panel_results,
        output_dir=output_dir,
        style=style,
        layout=layout,
    )
    print(f"  ✓ 漫画已生成！")

    print(f"\n{'='*60}")
    print(f"  ✅ 创作完成！")
    print(f"  📖 打开以下文件查看漫画：")
    print(f"     {Path(html_path).resolve()}")
    print(f"  📜 故事剧本（JSON）：")
    print(f"     {Path(output_dir).resolve() / 'story_script.json'}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()

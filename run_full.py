"""完整 6 格漫画生成"""
import os, sys, json

os.environ["SENSENOVA_API_KEY"] = os.environ.get("SENSENOVA_API_KEY", "")
if not os.environ["SENSENOVA_API_KEY"]:
    print("❌ 请设置环境变量: export SENSENOVA_API_KEY=***")
    sys.exit(1)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from comic_system.sensenova_client import SenseNovaClient
from comic_system.story_generator import StoryGenerator
from comic_system.panel_describer import PanelDescriber
from comic_system.image_generator import ImageGenerator
from comic_system.comic_assembler import ComicAssembler

# 主题：用户可以在这里改
THEME = "一颗想变成星星的蒲公英种子"
STYLE = "温暖治愈信息图风格"
PANELS = 6
LAYOUT = "vertical"
SIZE = "4:5"

print(f"\n{'='*55}")
print(f"  🎨 漫画创作系统 - 完整 6 格")
print(f"{'='*55}")
print(f"  主题：{THEME}")
print(f"  风格：{STYLE}")
print(f"  格数：{PANELS} 格")
print(f"  布局：{LAYOUT}")
print(f"{'='*55}\n")

client = SenseNovaClient()

# Step 1: 故事剧本
print("📝 Step 1/4：生成故事剧本...")
story_gen = StoryGenerator(client)
story = story_gen.generate_story(theme=THEME, style=STYLE, panel_count=PANELS)
title = story.get("title", "（未命名）")
print(f"  ✓ 标题：{title}")
print(f"  ✓ 角色：{len(story.get('characters', []))} 个")
for c in story.get("characters", []):
    print(f"     - {c['name']}（{c.get('personality','')}）")
print(f"  ✓ 分格：{len(story.get('panels', []))} 格")

# Step 2: 图像描述
print("\n🎨 Step 2/4：生成图像提示词...")
describer = PanelDescriber(client)
prompts = describer.describe_panels_batch(
    story.get("panels", []), story.get("characters", []), STYLE, SIZE,
)
print(f"  ✓ 生成 {len(prompts)} 个提示词")

# Step 3: 逐格生成图片
print("\n🖼️  Step 3/4：逐格生成图片（U1 Fast）...")
import time
img_gen = ImageGenerator(client, output_dir=f"output/{title}")
panel_results = []
for i, prompt in enumerate(prompts):
    print(f"  生成第 {i+1}/{PANELS} 格...", end=" ", flush=True)
    result = img_gen.generate_panel(prompt, i + 1, SIZE, title)
    panel_results.append(result)
    size_kb = os.path.getsize(result["local_path"]) // 1024
    print(f"✓ {size_kb}KB")
    if i < PANELS - 1:
        time.sleep(1.5)

# Step 4: 拼装
print("\n📄 Step 4/4：拼装漫画 HTML...")
assembler = ComicAssembler()
html_path = assembler.assemble(
    story=story, panel_results=panel_results,
    output_dir=f"output/{title}", style=STYLE, layout=LAYOUT,
)

print(f"\n{'='*55}")
print(f"  ✅ 创作完成！")
print(f"  📖 打开：{os.path.abspath(html_path)}")
print(f"  📜 剧本：output/{title}/story_script.json")
print(f"{'='*55}\n")

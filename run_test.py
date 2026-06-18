"""快速端到端测试 — 创建一篇 4 格漫画"""
import os, sys, json

# 设置 API Key
os.environ["SENSENOVA_API_KEY"] = "sk-xmDIIxxocrxEjeTe4OH2S8XLFbNkNQ4f"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from comic_system.sensenova_client import SenseNovaClient
from comic_system.story_generator import StoryGenerator
from comic_system.panel_describer import PanelDescriber
from comic_system.image_generator import ImageGenerator
from comic_system.comic_assembler import ComicAssembler

# 先测试 API 连接
print("🔌 验证 API 连接...")
client = SenseNovaClient()
models = client.list_models()
print(f"  可用模型: {[m['id'] for m in models]}")

# Step 1: 生成故事
print("\n📝 Step 1: 生成故事剧本...")
story_gen = StoryGenerator(client)
story = story_gen.generate_story(
    theme="一个程序员和TA的AI猫伙伴的故事",
    style="可爱温暖信息图风格",
    panel_count=4,
)
print(f"  标题: {story.get('title', '?')}")
print(f"  角色: {len(story.get('characters', []))} 个")
print(f"  分格: {len(story.get('panels', []))} 格")

# Step 2: 生成描述
print("\n🎨 Step 2: 生成图像描述...")
describer = PanelDescriber(client)
prompts = describer.describe_panels_batch(
    story.get("panels", []),
    story.get("characters", []),
    "可爱温暖信息图风格",
    "4:5",
)
print(f"  已生成 {len(prompts)} 个提示词")

# Step 3: 生成图片（仅测试第一格，节省配额）
print("\n🖼️ Step 3: 测试 U1 Fast 图像生成（生成第1格）...")
img_gen = ImageGenerator(client, output_dir="output/test_comic")
panel1 = img_gen.generate_panel(prompts[0], 1, "4:5")
print(f"  ✓ 图片已保存: {panel1['local_path']}")
print(f"  URL: {panel1['url'][:80]}...")

# Step 4: 拼装
print("\n📄 Step 4: 拼装漫画...")
# 对于测试，只用一个面板
assembler = ComicAssembler()
html_path = assembler.assemble(
    story=story,
    panel_results=[panel1],
    output_dir="output/test_comic",
    style="可爱温暖信息图风格",
    layout="vertical",
)
print(f"\n✅ 完成！请查看:")
print(f"  📖 {os.path.abspath(html_path)}")
"""故事生成器 — 使用 DeepSeek 生成漫画故事剧本（支持自动格数）"""

from typing import Optional
from .config import AUTO_PANEL_MIN, AUTO_PANEL_MAX
from .sensenova_client import SenseNovaClient


COMIC_STORY_SYSTEM_PROMPT = """你是一位漫画编剧大师，擅长创作结构完整、角色鲜活、情感丰富的漫画故事。
你需要根据用户的主题和风格要求，生成一个完整的漫画故事剧本。

请严格按照以下 JSON 格式输出：

{
  "title": "漫画标题（中文，有吸引力）",
  "characters": [
    {
      "name": "角色名",
      "role": "主角/配角等",
      "personality": "性格描述",
      "appearance": "外貌描述（对生成图像有用）"
    }
  ],
  "story_summary": "故事梗概（100-200字）",
  "panels": [
    {
      "panel_id": 1,
      "scene_title": "这一幕的小标题",
      "narration": "旁白或场景描述文字",
      "dialogue": [
        {
          "speaker": "角色名",
          "text": "对白内容",
          "emotion": "情绪（开心/愤怒/悲伤/惊讶等）"
        }
      ],
      "visual_description": "画面视觉描述（用于后续生成图像，描述构图、颜色、人物位置、背景等，200-300字）",
      "panel_layout_hint": "建议画面比例（如：特写/中景/远景/分格）"
    }
  ]
}

创作要点：
- 每格 panel 的 visual_description 要足够详细，包含具体颜色、构图、人物表情姿势
- 对白要自然生动，符合角色性格
- 故事要有起承转合，最好有反转或亮点
- 漫画风格应与用户指定的风格一致
- 每格画面描述需要体现信息图/漫画融合风格：用色块、线条、图标、文字标签增强叙事
"""


AUTO_PROMPT_SUFFIX = """
请根据主题的复杂程度，自行决定用多少格（panels）来讲述这个故事。
原则：
- 简单的日常/温馨短篇 → 4-6 格
- 中等复杂度的故事（有起承转合） → 8-12 格
- 复杂叙事（多条线索、角色成长） → 12-20 格
- 史诗级长篇 → 20-30 格
请自行判断，让格数与故事内容匹配。
"""


ADAPT_PROMPT_SUFFIX = """
请基于用户提供的原始故事内容，改编为漫画剧本。
不要偏离原始故事的核心情节和情感，但可以用漫画分格的手法增强表现力。
对白可以从原文对话中提取或合理扩展。
"""


class StoryGenerator:
    """故事生成器"""

    def __init__(self, client: Optional[SenseNovaClient] = None):
        self.client = client or SenseNovaClient()

    def generate_story(
        self,
        theme: str,
        style: str = "可爱信息图风格",
        panel_count: int = 6,
    ) -> dict:
        """根据主题和风格生成漫画故事剧本

        Args:
            theme: 故事主题
            style: 视觉风格
            panel_count: 指定格数。传 0 或负数表示自动适配

        Returns:
            dict: 含 title, characters, story_summary, panels 的剧本
        """
        if panel_count is None or panel_count <= 0:
            # 自动模式 — 让 AI 决定格数
            user_prompt = f"""请为我创作一个 {style} 的漫画故事。

主题：{theme}
{AUTO_PROMPT_SUFFIX}
请严格按照 JSON 格式输出，包含 title、characters、story_summary 和 panels。
每格的 visual_description 要足够详细，需包含颜色、布局、角色位置等。"""
        else:
            user_prompt = f"""请为我创作一个 {style} 的漫画故事。

主题：{theme}
需要生成的面板/分格数：{panel_count}

请严格按照 JSON 格式输出，包含 title、characters、story_summary 和 panels（{panel_count} 格）。
每格的 visual_description 要足够详细，需包含颜色、布局、角色位置等。"""

        messages = [
            {"role": "system", "content": COMIC_STORY_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ]

        result = self.client.deepseek_chat(
            messages=messages,
            temperature=0.8,
            max_tokens=16384,
            reasoning_effort="high",
            response_format={"type": "json_object"},
        )

        content = result["choices"][0]["message"]["content"]

        import json
        try:
            story = json.loads(content)
        except json.JSONDecodeError:
            import re
            match = re.search(r'```(?:json)?\s*({.*?})\s*```', content, re.DOTALL)
            if match:
                story = json.loads(match.group(1))
            else:
                raise ValueError(f"无法解析 AI 输出为 JSON:\n{content[:500]}")

        return story

    def generate_script(
        self,
        theme: str,
        style: str = "可爱信息图风格",
        panel_count: int = 6,
    ) -> dict:
        """一键生成完整故事脚本"""
        return self.generate_story(theme, style, panel_count)

    def adapt_story(
        self,
        story_text: str,
        style: str = "可爱信息图风格",
        panel_count: int = 6,
    ) -> dict:
        """将用户提供的原始故事内容改编为漫画剧本"""
        if panel_count is None or panel_count <= 0:
            panel_instruction = AUTO_PROMPT_SUFFIX
        else:
            panel_instruction = f"需要生成的面板/分格数：{panel_count}\n请严格按照 JSON 格式输出，包含 title、characters、story_summary 和 panels（{panel_count} 格）。"

        user_prompt = f"""请为我创作一个 {style} 的漫画故事。

{panel_instruction}

用户提供的原始故事内容如下（请在此基础上改编为漫画剧本）：
---
{story_text}
---

每格的 visual_description 要足够详细，需包含颜色、布局、角色位置等。"""

        messages = [
            {"role": "system", "content": COMIC_STORY_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ]

        result = self.client.deepseek_chat(
            messages=messages,
            temperature=0.8,
            max_tokens=16384,
            reasoning_effort="high",
            response_format={"type": "json_object"},
        )

        content = result["choices"][0]["message"]["content"]

        import json
        try:
            story = json.loads(content)
        except json.JSONDecodeError:
            import re
            match = re.search(r'```(?:json)?\s*({.*?})\s*```', content, re.DOTALL)
            if match:
                story = json.loads(match.group(1))
            else:
                raise ValueError(f"无法解析 AI 输出为 JSON:\n{content[:500]}")

        return story

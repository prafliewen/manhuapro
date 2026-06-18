"""分镜描述生成器 — 将故事剧本转为 U1 Fast 图像生成提示词"""

from typing import Optional
from .sensenova_client import SenseNovaClient
from .config import PANEL_SIZES, DEFAULT_PANEL_SIZE


AI_OPTIMIZATION_PROMPT = """你是一位漫画信息图提示词优化专家。你需要优化以下 U1 Fast 图像生成提示词，
使其更具体、更精准、更适合 AI 图像生成模型生成高质量的信息图风格漫画。

优化原则：
1. 保持原始场景内容不变，不要添加新元素
2. 增加更具体的视觉细节（颜色、光影、质感）
3. 强化信息图/漫画融合风格的元素（圆角卡片、气泡框、色块分区）
4. 使用更精确的构图描述（前景/中景/背景、视角、景深）
5. 简体中文输出，简洁有力，不超过 800 字
6. 保留角色名和关键对白/旁白文字
7. 图像中所有文字、标签、标题、对白气泡内容必须使用简体中文，严禁出现任何繁体字或英文

直接输出优化后的 prompt 内容，不要加任何解释或包装。"""  # noqa: E501


class PanelDescriber:
    """将故事场景转换为 U1 Fast 可用的图像生成提示词"""

    def __init__(self, client: Optional[SenseNovaClient] = None):
        self.client = client or SenseNovaClient()

    def describe_panel(
        self,
        panel: dict,
        characters: list[dict],
        overall_style: str = "可爱信息图风格",
        panel_size: str = DEFAULT_PANEL_SIZE,
        use_ai_optimization: bool = False,
    ) -> str:
        """将一格漫画场景转为 U1 Fast 信息图 prompt

        Args:
            panel: 单格故事面板数据
            characters: 角色列表
            overall_style: 整体视觉风格
            panel_size: 面板尺寸比例
            use_ai_optimization: 是否使用 Flash-Lite 对 prompt 进行 AI 优化
        """
        scene_title = panel.get("scene_title", "")
        narration = panel.get("narration", "")
        dialogue = panel.get("dialogue", [])
        visual_desc = panel.get("visual_description", "")
        panel_id = panel.get("panel_id", 1)

        char_summary = "\n".join(
            f"- {c['name']}（{c.get('role','')}）：{c.get('appearance','')}"
            for c in characters
        )

        dialogue_text = ""
        for d in dialogue:
            speaker = d.get("speaker", "")
            text = d.get("text", "")
            emotion = d.get("emotion", "")
            dialogue_text += f"  {speaker}（{emotion}）：\"{text}\"\n"

        prompt = self._build_prompt(
            panel_id=panel_id,
            scene_title=scene_title,
            narration=narration,
            dialogue_text=dialogue_text,
            visual_desc=visual_desc,
            char_summary=char_summary,
            overall_style=overall_style,
            panel_size=panel_size,
        )

        if use_ai_optimization and prompt.strip():
            prompt = self._ai_optimize_prompt(prompt)

        return prompt

    def _build_prompt(
        self,
        panel_id: int,
        scene_title: str,
        narration: str,
        dialogue_text: str,
        visual_desc: str,
        char_summary: str,
        overall_style: str,
        panel_size: str,
    ) -> str:
        """构建 U1 Fast 兼容的信息图 prompt"""
        size_hint = PANEL_SIZES.get(panel_size, PANEL_SIZES["4:5"])
        is_vertical = size_hint[1] > size_hint[0]
        orientation = "竖版" if is_vertical else "横版"

        narration_line = ""
        if narration:
            narration_line = f"旁白/说明文本：「{narration}」"

        dialogue_line = ""
        if dialogue_text:
            dialogue_line = f"角色对白（以气泡形式展示）：\n{dialogue_text}"

        prompt = f"""这张漫画信息图采用{overall_style}，{orientation}构图，整体色调柔和明亮。图片呈现漫画第{panel_id}格的画面。

场景标题：「{scene_title}」

{narration_line}

画面视觉描述：
{visual_desc}

{dialogue_line}

角色设定：
{char_summary}

设计要求：
- 使用柔和的粉、黄、蓝、紫色调
- 角色以可爱的卡通/拟人化风格呈现
- 包含圆角卡片、气泡对白框等漫画元素
- 文字标签清晰醒目，使用简体中文
- 用色块和线条分割画面区域
- 整体风格轻松有趣，信息密度适中
- 注意：所有文字、标签、标题、气泡中的对白都必须使用简体中文，不能出现繁体字或英文
- 仅包含卡通角色、自然风景、日常温馨场景等健康内容，不涉及任何敏感话题"""

        return prompt.strip()

    def _ai_optimize_prompt(self, raw_prompt: str) -> str:
        """使用 Flash-Lite 优化图像生成提示词"""
        messages = [
            {"role": "system", "content": AI_OPTIMIZATION_PROMPT},
            {"role": "user", "content": f"请优化以下提示词：\n\n{raw_prompt}"},
        ]
        try:
            result = self.client.flash_lite_chat(
                messages=messages,
                temperature=0.5,
                max_tokens=1024,
            )
            optimized = result["choices"][0]["message"]["content"].strip()
            if optimized:
                return optimized
        except Exception:
            # AI 优化失败时回退到原始 prompt
            pass
        return raw_prompt

    def describe_panels_batch(
        self,
        panels: list[dict],
        characters: list[dict],
        overall_style: str = "可爱信息图风格",
        panel_size: str = DEFAULT_PANEL_SIZE,
        use_ai_optimization: bool = False,
    ) -> list[str]:
        """批量生成所有面板的 prompt"""
        return [
            self.describe_panel(p, characters, overall_style, panel_size, use_ai_optimization)
            for p in panels
        ]
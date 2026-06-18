"""漫画拼装器 — 将生成的面板组装成 HTML 漫画"""

import json
from pathlib import Path
from typing import Optional
from jinja2 import Environment, FileSystemLoader
from .sensenova_client import SenseNovaClient


class ComicAssembler:
    """漫画拼装器"""

    def __init__(self, template_dir: Optional[str] = None):
        self.template_dir = template_dir or (
            Path(__file__).parent / "templates"
        )
        self.env = Environment(
            loader=FileSystemLoader(str(self.template_dir)),
            autoescape=True,
        )

    def assemble(
        self,
        story: dict,
        panel_results: list[dict],
        output_dir: str,
        style: str = "可爱信息图风格",
        layout: str = "vertical",
    ) -> str:
        """将所有面板组装为漫画 HTML"""
        # 将面板结果与故事剧本关联
        for i, pr in enumerate(panel_results):
            if i < len(story.get("panels", [])):
                pr["story_panel"] = story["panels"][i]
            else:
                pr["story_panel"] = None

        template = self.env.get_template("comic.html.j2")
        html = template.render(
            story=story,
            panels=panel_results,
            story_style=style,
            layout=layout,
        )

        output_path = Path(output_dir) / "index.html"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(html, encoding="utf-8")

        # 同时保存一份 JSON 格式的剧本，方便查看
        script_path = Path(output_dir) / "story_script.json"
        script_path.write_text(
            json.dumps(story, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        return str(output_path.resolve())
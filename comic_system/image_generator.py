"""图像生成器 — 调用 U1 Fast 逐格生成漫画面板"""

import os
import time
import json
from pathlib import Path
from typing import Optional
from .sensenova_client import SenseNovaClient
from .config import DEFAULT_PANEL_SIZE


class ImageGenerator:
    """漫画面板图像生成器"""

    def __init__(self, client: Optional[SenseNovaClient] = None, output_dir: str = "output"):
        self.client = client or SenseNovaClient()
        self.output_dir = Path(output_dir)

    def generate_panel(
        self,
        prompt: str,
        panel_index: int,
        size: str = DEFAULT_PANEL_SIZE,
        output_subdir: str = "",
    ) -> dict:
        """生成一格漫画并下载到本地，返回面板信息

        Args:
            prompt: 图像生成提示词
            panel_index: 面板序号（从 1 开始）
            size: 面板尺寸比例
            output_subdir: 可选子目录名，会在 output_dir 下创建子目录。
                          如果为空，图片直接保存到 output_dir/panels/。
                          例如 output_dir="output/我的漫画" 且 output_subdir=""
                          → output/我的漫画/panels/panel_001.png
        """
        if output_subdir:
            save_dir = self.output_dir / output_subdir / "panels"
        else:
            save_dir = self.output_dir / "panels"
        save_dir.mkdir(parents=True, exist_ok=True)

        # 调用 U1 Fast 生成
        urls = self.client.generate_image(prompt=prompt, size=size, n=1)
        if not urls:
            raise RuntimeError(f"面板 {panel_index} 生成失败：未返回图片 URL")

        img_url = urls[0]
        ext = ".png"
        save_path = str(save_dir / f"panel_{panel_index:03d}{ext}")

        # 下载图片
        local_path = self.client.download_image(img_url, save_path)

        return {
            "panel_index": panel_index,
            "url": img_url,
            "local_path": local_path,
            "prompt": prompt,
        }

    def generate_all_panels(
        self,
        prompts: list[str],
        size: str = DEFAULT_PANEL_SIZE,
        output_subdir: str = "",
    ) -> list[dict]:
        """批量生成所有面板"""
        results = []
        total = len(prompts)

        for i, prompt in enumerate(prompts):
            print(f"  正在生成第 {i+1}/{total} 格...")
            result = self.generate_panel(prompt, i + 1, size, output_subdir)
            results.append(result)
            print(f"    ✓ 第 {i+1} 格完成 -> {result['local_path']}")

            # U1 Fast 有限速（每5小时1500次），逐格生成时加一点间隔
            if i < total - 1:
                time.sleep(1)

            # 批量超过20格时，每20格额外休息10秒避免限流
            if (i + 1) % 20 == 0 and i < total - 1:
                print(f"    ⏳ 已生成 {i+1} 格，休息10秒避免限流...")
                time.sleep(10)

        return results

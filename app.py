"""Comic Studio — Flask Web 应用"""

import os, sys, json, uuid, threading, time, shutil, zipfile, io
from pathlib import Path
from PIL import Image
from flask import (
    Flask, render_template, request, jsonify,
    redirect, url_for, send_from_directory, send_file,
)
from dotenv import load_dotenv, set_key

# 加载 .env
env_path = Path(__file__).parent / ".env"
if env_path.exists():
    load_dotenv(env_path)

# 确保 comic_system 可导入
sys.path.insert(0, str(Path(__file__).parent))
from comic_system.pipeline import run_pipeline
from comic_system.sensenova_client import SenseNovaClient

app = Flask(__name__)

# 内存任务队列
jobs: dict[str, dict] = {}
OUTPUT_DIR = Path(__file__).parent / "output"


# ─── 工具函数 ────────────────────────────────────────────

def _resolve_job_dir(job_id: str) -> Path:
    """根据 job_id 找到实际的作品输出目录
    - 优先从运行中的 jobs 内存获取
    - 其次尝试 output/<job_id>/
    - 最后扫描 output/ 下所有目录的 story_script.json 匹配 job_id
    """
    # 1) 内存中的 job
    job = jobs.get(job_id)
    if job and job.get("result"):
        od = job["result"].get("output_dir", "")
        if od:
            return Path(od)

    # 2) 直接路径
    direct = OUTPUT_DIR / job_id
    if direct.exists():
        return direct

    # 3) 扫描匹配（job_id 可能是漫画标题的 sanitized 版本）
    for d in OUTPUT_DIR.iterdir():
        if not d.is_dir():
            continue
        # 目录名匹配
        if d.name == job_id:
            return d
        # story_script.json 里找标题匹配
        script = d / "story_script.json"
        if script.exists():
            try:
                story = json.loads(script.read_text(encoding="utf-8"))
                title = story.get("title", "")
                # 简易 sanitize：与 pipeline._sanitize_title 保持一致
                safe = title.replace(" ", "_").replace("/", "_").replace("\\", "_")
                safe = safe.replace(":", "_").replace("*", "_").replace("?", "_")
                safe = safe.replace('"', "_").replace("<", "_").replace(">", "_")
                safe = safe.replace("|", "_")
                if len(safe) > 64:
                    safe = safe[:64].rstrip("_")
                if safe == job_id:
                    return d
            except Exception:
                pass
    return direct  # fallback, caller checks .exists()


def get_api_key() -> str:
    """从 .env 或环境变量获取 API Key"""
    key = os.environ.get("SENSENOVA_API_KEY", "")
    if not key and env_path.exists():
        load_dotenv(env_path)
        key = os.environ.get("SENSENOVA_API_KEY", "")
    return key


def list_completed_jobs() -> list[dict]:
    """扫描 output/ 目录列出已完成作品"""
    if not OUTPUT_DIR.exists():
        return []
    jobs_list = []
    for d in sorted(OUTPUT_DIR.iterdir(), key=os.path.getmtime, reverse=True):
        if not d.is_dir():
            continue
        script_path = d / "story_script.json"
        html_path = d / "index.html"
        panels_dir = d / "panels"
        if not script_path.exists():
            continue
        try:
            story = json.loads(script_path.read_text(encoding="utf-8"))
            panel_files = sorted(p.name for p in panels_dir.glob("*.png")) if panels_dir.exists() else []
            jobs_list.append({
                "id": d.name,
                "title": story.get("title", d.name),
                "char_count": len(story.get("characters", [])),
                "panel_count": len(story.get("panels", 0)),
                "created": os.path.getmtime(d),
                "thumbnail": f"/output/{d.name}/panels/{panel_files[0]}" if panel_files else None,
                "dir": d.name,
            })
        except Exception:
            continue
    return jobs_list


# ─── 后台创作线程 ────────────────────────────────────────

def _run_creation(job_id: str, theme: str, style: str, panels: int, size: str, layout: str, story_text: str = ""):
    """后台线程执行漫画创作"""
    try:
        jobs[job_id]["status"] = "running"
        jobs[job_id]["progress"] = 5
        jobs[job_id]["step"] = "✍️ 构思故事中..."

        api_key = get_api_key()
        result = run_pipeline(
            theme=theme,
            style=style,
            panel_count=panels,
            panel_size=size,
            panel_layout=layout,
            output_dir=str(OUTPUT_DIR),
            api_key=api_key,
            progress_callback=lambda p, s: jobs[job_id].update(progress=p, step=s),
            story_text=story_text,
        )

        jobs[job_id].update(
            status="done",
            progress=100,
            step="✅ 创作完成！",
            result=result,
        )
    except Exception as e:
        import traceback
        jobs[job_id].update(
            status="error",
            progress=0,
            step=f"❌ {str(e)}",
            error=str(e),
            traceback=traceback.format_exc(),
        )


# ─── 路由 ─────────────────────────────────────────────────

@app.route("/")
def index():
    """首页：最近作品画廊"""
    return render_template("index.html", jobs=list_completed_jobs()[:12])


@app.route("/create")
def create_page():
    """创作表单页"""
    return render_template("create.html")


@app.route("/create", methods=["POST"])
def create_job():
    """提交创作任务"""
    api_key = get_api_key()
    if not api_key:
        return jsonify({"error": "请先在设置中配置 API Key"}), 400

    data = request.get_json()
    theme = (data.get("theme") or "").strip()
    story_text = (data.get("story_text") or "").strip()
    if not theme and not story_text:
        return jsonify({"error": "请输入漫画主题或上传故事内容"}), 400
    if not theme and story_text:
        theme = "改编自用户上传的故事"

    job_id = str(uuid.uuid4())[:8]
    panel_count_raw = data.get("panel_count", 6)
    try:
        panel_count = max(0, min(int(panel_count_raw), 200))
    except (ValueError, TypeError):
        panel_count = 0

    jobs[job_id] = {
        "id": job_id,
        "status": "pending",
        "progress": 0,
        "step": "⏳ 排队中...",
        "theme": theme,
        "style": data.get("style", "可爱信息图风格"),
        "panel_count": panel_count,
        "size": data.get("size", "4:5"),
        "layout": data.get("layout", "vertical"),
        "result": None,
        "error": None,
    }

    thread = threading.Thread(
        target=_run_creation,
        args=(
            job_id,
            theme,
            data.get("style", "可爱信息图风格"),
            panel_count,
            data.get("size", "4:5"),
            data.get("layout", "vertical"),
            story_text,
        ),
        daemon=True,
    )
    thread.start()

    return jsonify({"job_id": job_id})


@app.route("/progress/<job_id>")
def progress_page(job_id: str):
    """生成进度展示页"""
    job = jobs.get(job_id)
    title = (job.get("theme") or "漫画创作中") if job else "漫画创作中"
    return render_template("generating.html", job_id=job_id, title=title)


@app.route("/status/<job_id>")
def job_status(job_id: str):
    """轮询任务状态"""
    job = jobs.get(job_id)
    if not job:
        return jsonify({"error": "任务不存在"}), 404

    resp = {
        "status": job["status"],
        "progress": job.get("progress", 0),
        "step": job.get("step", ""),
    }
    if job["status"] == "done" and job.get("result"):
        result = job["result"]
        resp["result"] = {
            "title": result.get("title", "漫画"),
            "html_path": result.get("html_path", ""),
            "output_dir": result.get("output_dir", ""),
            "panels": [
                {
                    "panel_index": p["panel_index"],
                    "local_path": p["local_path"],
                    "story_panel": p.get("story_panel", {}),
                }
                for p in (result.get("panels") or [])
            ],
        }
        # 构造阅读器 URL
        rel_path = os.path.relpath(
            result.get("html_path", ""),
            str(OUTPUT_DIR.parent),
        )
        resp["view_url"] = f"/view/{job_id}"
    if job["status"] == "error":
        resp["error"] = job.get("error", "未知错误")

    return jsonify(resp)


@app.route("/view/<job_id>")
def view_comic(job_id: str):
    """漫画阅读器"""

    def _rel_path(abs_path: str) -> str:
        """将绝对文件路径转为 /output/ 下的相对 URL"""
        try:
            rel = os.path.relpath(abs_path, str(OUTPUT_DIR))
            return f"output/{rel}"
        except ValueError:
            return abs_path

    job = jobs.get(job_id)
    if job and job.get("result"):
        result = job["result"]
        # 修复面板图片路径为相对 URL
        for p in (result.get("panels") or []):
            p["local_path"] = _rel_path(p["local_path"])
        return render_template(
            "view.html",
            story=result,
            job_id=job_id,
            output_dir=result.get("output_dir", ""),
        )

    # 如果 job 不在内存中，尝试从 output 读取
    output_path = OUTPUT_DIR / job_id / "story_script.json"
    if output_path.exists():
        story = json.loads(output_path.read_text(encoding="utf-8"))
        panels_dir = OUTPUT_DIR / job_id / "panels"
        panels = []
        if panels_dir.exists():
            for pf in sorted(panels_dir.glob("*.png")):
                panels.append({
                    "panel_index": len(panels) + 1,
                    "local_path": _rel_path(str(pf)),
                })
        return render_template(
            "view.html",
            story={"story": story, "panels": panels, "output_dir": f"output/{job_id}"},
            job_id=job_id,
            output_dir=f"output/{job_id}",
        )

    return redirect(url_for("index"))


@app.route("/gallery")
def gallery():
    """历史画廊"""
    return render_template("gallery.html", jobs=list_completed_jobs())


@app.route("/gallery/delete/<dir_name>", methods=["POST"])
def delete_comic(dir_name: str):
    """删除一部作品"""
    target = OUTPUT_DIR / dir_name
    if target.exists() and target.is_dir():
        shutil.rmtree(target)
        return jsonify({"ok": True})
    return jsonify({"error": "未找到"}), 404


@app.route("/settings", methods=["GET", "POST"])
def settings():
    """API Key 设置页 + 模型配置信息"""
    from comic_system.config import MODEL_DEEPSEEK, MODEL_U1_FAST, MODEL_FLASH_LITE

    models_info = {
        "story_model": MODEL_DEEPSEEK,
        "image_model": MODEL_U1_FAST,
        "describe_model": MODEL_FLASH_LITE,
    }

    if request.method == "POST":
        key = (request.form.get("api_key") or "").strip()
        if key:
            dotenv_path = str(env_path)
            set_key(dotenv_path, "SENSENOVA_API_KEY", key)
            os.environ["SENSENOVA_API_KEY"] = key
            return render_template("settings.html", saved=True, has_key=True, models=models_info)
        return render_template("settings.html", error="请输入有效的 API Key")
    has_key = bool(get_api_key())
    return render_template("settings.html", has_key=has_key, models=models_info)


@app.route("/output/<path:subpath>")
def serve_output(subpath: str):
    """提供 output/ 下的静态文件（图片等）"""
    return send_from_directory(str(OUTPUT_DIR), subpath)


@app.route("/download/<job_id>")
def download_comic(job_id: str):
    """下载整部漫画为 ZIP"""
    dir_path = _resolve_job_dir(job_id)
    if not dir_path or not dir_path.exists():
        return jsonify({"error": "未找到"}), 404

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in dir_path.rglob("*"):
            if f.is_file():
                arcname = str(f.relative_to(dir_path.parent))
                zf.write(f, arcname)
    buf.seek(0)
    return send_file(
        buf,
        mimetype="application/zip",
        as_attachment=True,
        download_name=f"{job_id}.zip",
    )


@app.route("/download/<job_id>/pdf")
def download_comic_pdf(job_id: str):
    """下载整部漫画为 PDF（每格一页，基于 Pillow）"""
    dir_path = _resolve_job_dir(job_id)
    if not dir_path or not dir_path.exists():
        return jsonify({"error": "未找到"}), 404

    panels_dir = dir_path / "panels"
    if not panels_dir.exists():
        return jsonify({"error": "未找到图片"}), 404

    panel_files = sorted(panels_dir.glob("*.png"))
    if not panel_files:
        return jsonify({"error": "没有可导出的图片"}), 404

    # 用 Pillow 将多张图片合并为一个 PDF
    # 每格图片作为一个独立页面，保持原始分辨率
    pdf_buf = io.BytesIO()
    images = []
    for pf in panel_files:
        img = Image.open(pf).convert("RGB")
        images.append(img)

    if images:
        images[0].save(
            pdf_buf,
            format="PDF",
            save_all=True,
            append_images=images[1:],
            quality=95,
        )
    pdf_buf.seek(0)

    # 读取标题作为文件名
    title = job_id
    script_path = dir_path / "story_script.json"
    if script_path.exists():
        try:
            story = json.loads(script_path.read_text(encoding="utf-8"))
            title = story.get("title", job_id)
        except Exception:
            pass

    return send_file(
        pdf_buf,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"{title}.pdf",
    )


@app.route("/api/check-key")
def check_api_key():
    """检查 API Key 是否有效"""
    key = get_api_key()
    if not key:
        return jsonify({"valid": False})
    try:
        client = SenseNovaClient(api_key=key)
        models = client.list_models()
        return jsonify({"valid": True, "models": [m["id"] for m in models]})
    except Exception as e:
        return jsonify({"valid": False, "error": str(e)})


# ─── 启动 ─────────────────────────────────────────────────

if __name__ == "__main__":
    # 确保 output 目录存在
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # 如果 .env 不存在，从模板创建
    if not env_path.exists():
        example = Path(__file__).parent / ".env.example"
        if example.exists():
            shutil.copy(example, env_path)

    print(f"\n  🎨 Comic Studio")
    print(f"  {'='*40}")
    print(f"  打开浏览器访问: http://127.0.0.1:5000")
    print(f"  {'='*40}\n")
    app.run(debug=True, port=5000)
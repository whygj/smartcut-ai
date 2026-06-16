"""剪辑流水线 API"""
import asyncio
import json
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse

from app.config import settings
from app.models.schema import (
    RunPipelineRequest,
    PipelineProgress,
    PipelineStep,
)
from app.services.pipeline import orchestrator
from app.services.pipeline.base import PipelineContext
from .upload import _projects

router = APIRouter()

# 进度存储（MVP阶段用内存）
_progress_store: dict = {}


@router.post("/pipeline/run")
async def run_pipeline(req: RunPipelineRequest):
    """启动Pipeline处理"""
    if req.project_id not in _projects:
        raise HTTPException(status_code=404, detail="项目不存在")

    project = _projects[req.project_id]
    project_dir = Path(project["dir"])

    # 收集素材文件
    source_files = [
        str(f) for f in project_dir.iterdir()
        if f.suffix.lower() in [".mp4", ".mov", ".avi", ".mkv", ".flv"]
    ]

    if not source_files:
        raise HTTPException(status_code=400, detail="没有可处理的视频素材")

    # 构建上下文
    ctx = PipelineContext(
        project_id=req.project_id,
        project_dir=str(project_dir),
        source_files=source_files,
        style=req.style or project.get("style", "warm"),
        target_duration=project.get("target_duration", 60),
        aspect_ratio=project.get("aspect_ratio", "9:16"),
        music_mood=req.music_mood,
    )

    # 更新项目状态
    project["status"] = "processing"

    # 异步执行Pipeline
    async def run_async():
        try:
            await orchestrator.run(ctx, on_progress=lambda p: _update_progress(req.project_id, p))
            project["status"] = "completed"
            project["output_url"] = ctx.output_path
        except Exception as e:
            project["status"] = "failed"
            project["error"] = str(e)

    asyncio.create_task(run_async())

    return {"project_id": req.project_id, "status": "processing", "message": "Pipeline已启动"}


def _update_progress(project_id: str, progress: PipelineProgress):
    """更新进度存储"""
    _progress_store[project_id] = progress.model_dump()


@router.get("/pipeline/progress/{project_id}")
async def get_progress(project_id: str):
    """获取Pipeline进度（HTTP轮询）"""
    if project_id not in _progress_store:
        return {"project_id": project_id, "overall_progress": 0, "message": "等待中..."}
    return _progress_store[project_id]


@router.websocket("/pipeline/ws/{project_id}")
async def pipeline_progress_ws(websocket: WebSocket, project_id: str):
    """WebSocket实时进度推送"""
    await websocket.accept()
    try:
        while True:
            await asyncio.sleep(0.5)
            if project_id in _progress_store:
                await websocket.send_json(_progress_store[project_id])
                if _progress_store[project_id].get("overall_progress", 0) >= 1.0:
                    break
    except WebSocketDisconnect:
        pass

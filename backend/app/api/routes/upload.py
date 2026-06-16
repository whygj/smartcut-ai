"""素材上传 API"""
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse

from app.config import settings

router = APIRouter()

# 内存存储（MVP阶段，后续换数据库）
_projects: dict = {}


@router.post("/projects")
async def create_project(
    name: str = Form(...),
    style: str = Form("warm"),
    target_duration: int = Form(60),
    aspect_ratio: str = Form("9:16"),
):
    """创建新项目"""
    project_id = str(uuid.uuid4())[:8]
    project_dir = settings.upload_dir / project_id
    project_dir.mkdir(parents=True, exist_ok=True)

    project = {
        "id": project_id,
        "name": name,
        "style": style,
        "target_duration": target_duration,
        "aspect_ratio": aspect_ratio,
        "status": "created",
        "clip_count": 0,
        "created_at": datetime.now().isoformat(),
        "dir": str(project_dir),
    }
    _projects[project_id] = project

    return project


@router.post("/projects/{project_id}/upload")
async def upload_materials(
    project_id: str,
    files: list[UploadFile] = File(...),
):
    """上传素材文件"""
    if project_id not in _projects:
        raise HTTPException(status_code=404, detail="项目不存在")

    project = _projects[project_id]
    project_dir = Path(project["dir"])

    uploaded = []
    for file in files:
        if not file.content_type or not file.content_type.startswith("video/"):
            continue

        file_path = project_dir / file.filename
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        uploaded.append(file.filename)

    project["clip_count"] += len(uploaded)
    project["status"] = "uploaded"

    return {
        "project_id": project_id,
        "uploaded_files": uploaded,
        "total_files": project["clip_count"],
    }


@router.get("/projects")
async def list_projects():
    """列出所有项目"""
    return list(_projects.values())


@router.get("/projects/{project_id}")
async def get_project(project_id: str):
    """获取项目详情"""
    if project_id not in _projects:
        raise HTTPException(status_code=404, detail="项目不存在")
    return _projects[project_id]

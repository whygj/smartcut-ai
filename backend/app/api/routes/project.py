"""项目管理 API（导出等辅助功能）"""
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.config import settings
from .upload import _projects

router = APIRouter()


@router.get("/projects/{project_id}/download")
async def download_video(project_id: str):
    """下载成片"""
    if project_id not in _projects:
        raise HTTPException(status_code=404, detail="项目不存在")

    project = _projects[project_id]
    output = project.get("output_url")
    if not output or not Path(output).exists():
        raise HTTPException(status_code=404, detail="成片不存在或未完成")

    return FileResponse(
        output,
        media_type="video/mp4",
        filename=f"{project['name']}_smartcut.mp4"
    )


@router.get("/projects/{project_id}/clips")
async def get_clips(project_id: str):
    """获取项目的片段信息（AI分析结果）"""
    if project_id not in _projects:
        raise HTTPException(status_code=404, detail="项目不存在")

    project = _projects[project_id]
    return {
        "project_id": project_id,
        "status": project.get("status"),
        "clips": project.get("analyzed_clips", []),
        "output": project.get("output_url"),
    }


@router.delete("/projects/{project_id}")
async def delete_project(project_id: str):
    """删除项目"""
    if project_id not in _projects:
        raise HTTPException(status_code=404, detail="项目不存在")

    project = _projects.pop(project_id)
    # 清理文件
    import shutil
    project_dir = Path(project.get("dir", ""))
    if project_dir.exists():
        shutil.rmtree(project_dir, ignore_errors=True)

    return {"message": f"项目 {project_id} 已删除"}

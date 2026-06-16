"""
数据模型 / Schema 定义
"""
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ============================================================
# 枚举
# ============================================================

class ProjectStatus(str, Enum):
    CREATED = "created"
    UPLOADING = "uploading"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class PipelineStep(str, Enum):
    ROUGH_CUT = "rough_cut"        # 粗剪：场景检测+去废片
    AI_VISION = "ai_vision"        # AI视觉理解
    NARRATIVE = "narrative"        # 叙事排序
    MUSIC_SYNC = "music_sync"      # 音乐踩点
    EXPORT = "export"              # 合成导出


class ClipTag(str, Enum):
    """AI给视频片段打的标签"""
    PURCHASING = "purchasing"      # 采购/买卖
    MAKING = "making"              # 制作/加工
    DISTRIBUTING = "distributing"  # 分发/发放
    TASTING = "tasting"            # 品尝/食用
    PEOPLE = "people"              # 人物特写
    SCENERY = "scenery"            # 风景/环境
    DETAIL = "detail"              # 细节特写
    ACTION = "action"              # 动作/运动
    EMOTION = "emotion"            # 情感/表情
    UNKNOWN = "unknown"


# ============================================================
# 请求模型
# ============================================================

class CreateProjectRequest(BaseModel):
    name: str = Field(..., description="项目名称")
    style: str = Field("warm", description="视频风格：warm/funny/epic/minimal")
    target_duration: int = Field(60, description="目标时长（秒）")
    aspect_ratio: str = Field("9:16", description="画幅比例：9:16 / 16:9 / 1:1")


class UploadCompleteRequest(BaseModel):
    project_id: str


class RunPipelineRequest(BaseModel):
    project_id: str
    steps: list[PipelineStep] = Field(
        default=list(PipelineStep),
        description="要执行的Pipeline步骤，默认全部"
    )
    style: Optional[str] = None
    music_mood: Optional[str] = None  # happy / warm / epic / chill


# ============================================================
# 响应模型
# ============================================================

class ClipInfo(BaseModel):
    """单个视频片段信息"""
    index: int
    source_file: str
    start_time: float        # 在原始素材中的起始时间（秒）
    end_time: float          # 结束时间（秒）
    duration: float
    thumbnail: Optional[str] = None  # 缩略图路径

    # AI 分析结果
    tags: list[str] = []     # ClipTag 列表
    description: str = ""    # AI描述："几个人在包粽子"
    quality_score: float = 0.0  # 0-1 画面质量分
    interest_score: float = 0.0  # 0-1 趣味度分


class PipelineProgress(BaseModel):
    """Pipeline 进度"""
    project_id: str
    current_step: Optional[PipelineStep] = None
    step_progress: float = 0.0  # 当前步骤进度 0-1
    overall_progress: float = 0.0
    total_steps: int = 5
    completed_steps: int = 0
    message: str = ""
    error: Optional[str] = None


class ProjectResponse(BaseModel):
    id: str
    name: str
    status: ProjectStatus
    style: str
    target_duration: int
    aspect_ratio: str
    clip_count: int = 0
    output_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ExportFormat(str, Enum):
    MP4 = "mp4"
    JIANYING_DRAFT = "jianying_draft"   # 剪映草稿
    PREMIERE_XML = "premiere_xml"
    RESOLVE_XML = "resolve_xml"

"""
Pipeline 基类 — 所有处理步骤的抽象接口
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional

from app.models.schema import ClipInfo, PipelineStep, PipelineProgress


@dataclass
class PipelineContext:
    """Pipeline 上下文，在各步骤间传递数据"""
    project_id: str
    project_dir: str
    source_files: list[str] = field(default_factory=list)  # 原始素材路径

    # 各步骤产出的数据
    raw_clips: list[ClipInfo] = field(default_factory=list)       # Step1 产出：粗剪后的片段
    analyzed_clips: list[ClipInfo] = field(default_factory=list)  # Step2 产出：AI分析后的片段
    ordered_clips: list[ClipInfo] = field(default_factory=list)   # Step3 产出：排序后的片段
    music_synced_clips: list[ClipInfo] = field(default_factory=list)  # Step4 产出

    # 配置
    style: str = "warm"
    target_duration: int = 60
    aspect_ratio: str = "9:16"
    music_mood: Optional[str] = None

    # 结果
    output_path: Optional[str] = None


class PipelineStepBase(ABC):
    """Pipeline 步骤基类"""

    step: PipelineStep

    @abstractmethod
    async def execute(self, ctx: PipelineContext, on_progress=None) -> PipelineContext:
        """
        执行此步骤
        Args:
            ctx: Pipeline 上下文
            on_progress: 进度回调 fn(progress: float, message: str)
        Returns:
            更新后的上下文
        """
        ...

    @abstractmethod
    def estimate_time(self, ctx: PipelineContext) -> float:
        """预估此步骤耗时（秒）"""
        ...

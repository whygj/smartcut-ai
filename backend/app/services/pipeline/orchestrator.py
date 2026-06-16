"""
Pipeline 编排引擎
- 管理Step1-5的执行顺序
- 进度回调
- 支持跳过/重试单个步骤
"""
import logging
from typing import Callable, Optional

from app.models.schema import PipelineStep, PipelineProgress
from .base import PipelineContext
from .rough_cut import RoughCutStep
from .ai_vision import AIVisionStep
from .narrative import NarrativeStep
from .music_sync import MusicSyncStep
from .export import ExportStep

logger = logging.getLogger(__name__)

# 步骤注册表
STEP_CLASSES = {
    PipelineStep.ROUGH_CUT: RoughCutStep,
    PipelineStep.AI_VISION: AIVisionStep,
    PipelineStep.NARRATIVE: NarrativeStep,
    PipelineStep.MUSIC_SYNC: MusicSyncStep,
    PipelineStep.EXPORT: ExportStep,
}


class PipelineOrchestrator:
    """Pipeline编排器"""

    def __init__(self):
        self.steps: dict[PipelineStep, object] = {}
        for step_enum, cls in STEP_CLASSES.items():
            self.steps[step_enum] = cls()

    async def run(
        self,
        ctx: PipelineContext,
        steps: Optional[list[PipelineStep]] = None,
        on_progress: Optional[Callable] = None,
    ) -> PipelineContext:
        """
        执行Pipeline
        Args:
            ctx: 上下文
            steps: 要执行的步骤（None=全部）
            on_progress: 全局进度回调 fn(progress: PipelineProgress)
        """
        if steps is None:
            steps = list(STEP_CLASSES.keys())

        total = len(steps)
        logger.info(f"Pipeline 开始，{total} 个步骤")

        for i, step_enum in enumerate(steps):
            step = self.steps[step_enum]
            logger.info(f"--- Step {i+1}/{total}: {step_enum.value} ---")

            # 发送步骤开始进度
            if on_progress:
                on_progress(PipelineProgress(
                    project_id=ctx.project_id,
                    current_step=step_enum,
                    step_progress=0,
                    overall_progress=i / total,
                    total_steps=total,
                    completed_steps=i,
                    message=f"开始: {step_enum.value}"
                ))

            # 步骤内进度回调
            def step_callback(p: float, msg: str):
                if on_progress:
                    on_progress(PipelineProgress(
                        project_id=ctx.project_id,
                        current_step=step_enum,
                        step_progress=p,
                        overall_progress=(i + p) / total,
                        total_steps=total,
                        completed_steps=i,
                        message=msg
                    ))

            try:
                ctx = await step.execute(ctx, step_callback)
            except Exception as e:
                logger.error(f"Step {step_enum.value} 失败: {e}")
                if on_progress:
                    on_progress(PipelineProgress(
                        project_id=ctx.project_id,
                        current_step=step_enum,
                        step_progress=0,
                        overall_progress=i / total,
                        total_steps=total,
                        completed_steps=i,
                        message=f"失败: {step_enum.value}",
                        error=str(e)
                    ))
                raise

        logger.info(f"Pipeline 完成！输出: {ctx.output_path}")
        return ctx


# 全局实例
orchestrator = PipelineOrchestrator()

"""
Step 3: 叙事排序 — SmartCut AI 核心壁垒
- 根据AI标签+评分，按叙事逻辑排序片段
- 支持多种叙事模式（时间线/因果关系/主题优先）
- LLM辅助生成叙事结构
"""
import logging
from typing import Optional

from app.config import settings
from app.models.schema import ClipInfo, ClipTag
from .base import PipelineStepBase, PipelineContext, PipelineStep

logger = logging.getLogger(__name__)


# 叙事模式预设
NARRATIVE_TEMPLATES = {
    # 时间线叙事：按事情发生顺序
    "timeline": [ClipTag.PURCHASING, ClipTag.MAKING, ClipTag.DISTRIBUTING, ClipTag.TASTING],

    # 活动记录：人物 → 过程 → 高潮 → 收尾
    "event": [ClipTag.PEOPLE, ClipTag.ACTION, ClipTag.MAKING, ClipTag.EMOTION, ClipTag.TASTING],

    # 美食叙事：食材 → 制作 → 成品 → 品尝
    "food": [ClipTag.PURCHASING, ClipTag.DETAIL, ClipTag.MAKING, ClipTag.DETAIL, ClipTag.TASTING, ClipTag.EMOTION],

    # Vlog风格：环境 → 人物 → 活动 → 情感
    "vlog": [ClipTag.SCENERY, ClipTag.PEOPLE, ClipTag.ACTION, ClipTag.EMOTION, ClipTag.DETAIL],

    # 高燃混剪：按趣味度从高到低
    "highlights": [],
}


class NarrativeStep(PipelineStepBase):
    """叙事排序：让视频有头有尾有故事"""

    step = PipelineStep.NARRATIVE

    async def execute(self, ctx: PipelineContext, on_progress=None) -> PipelineContext:
        clips = ctx.analyzed_clips
        logger.info(f"[Step3] 叙事排序开始，{len(clips)} 个片段，风格={ctx.style}")

        if on_progress:
            on_progress(0.1, "分析素材内容结构...")

        # 选择叙事模板
        template = self._select_template(ctx.style)
        logger.info(f"[Step3] 使用叙事模板: {ctx.style}")

        if on_progress:
            on_progress(0.3, "按叙事逻辑排序...")

        # 排序
        ordered = self._order_clips(clips, template, ctx.target_duration)

        if on_progress:
            on_progress(0.7, "优化片段节奏...")

        # 优化：确保总时长接近目标
        ordered = self._fit_duration(ordered, ctx.target_duration)

        ctx.ordered_clips = ordered

        if on_progress:
            on_progress(1.0, f"排序完成，{len(ordered)} 个片段，总时长约{sum(c.duration for c in ordered):.0f}秒")

        logger.info(f"[Step3] 排序完成，{len(ordered)} 个片段")
        return ctx

    def _select_template(self, style: str) -> list[ClipTag]:
        """根据风格选择叙事模板"""
        mapping = {
            "warm": "event",       # 温馨 → 活动记录
            "funny": "highlights", # 搞笑 → 高光混剪
            "epic": "highlights",  # 大气 → 高光混剪
            "minimal": "vlog",     # 简约 → Vlog
            "food": "food",        # 美食 → 美食叙事
            "timeline": "timeline",# 时间线
            "vlog": "vlog",
        }
        template_name = mapping.get(style, "event")
        return NARRATIVE_TEMPLATES.get(template_name, [])

    def _order_clips(
        self,
        clips: list[ClipInfo],
        template: list[ClipTag],
        target_duration: int
    ) -> list[ClipInfo]:
        """
        按叙事模板排序片段
        核心算法：把每个片段归入模板中的某个"阶段"，按阶段顺序排列
        """
        if not template:
            # 无模板：按趣味度排序（高光混剪模式）
            return sorted(clips, key=lambda c: c.interest_score, reverse=True)

        # 把片段按标签归入各阶段
        stages: dict[int, list[ClipInfo]] = {}
        for clip in clips:
            # 找到片段的主标签在模板中的位置
            primary_tag = clip.tags[0] if clip.tags else ClipTag.UNKNOWN
            if primary_tag in template:
                stage_idx = template.index(primary_tag)
            else:
                # 未知标签的片段放到最后
                stage_idx = len(template)

            if stage_idx not in stages:
                stages[stage_idx] = []
            stages[stage_idx].append(clip)

        # 每个阶段内按质量分排序
        for stage_idx in stages:
            stages[stage_idx].sort(key=lambda c: c.quality_score, reverse=True)

        # 按阶段顺序拼接
        ordered = []
        for stage_idx in sorted(stages.keys()):
            ordered.extend(stages[stage_idx])

        return ordered

    def _fit_duration(self, clips: list[ClipInfo], target: int) -> list[ClipInfo]:
        """裁剪/填充到目标时长"""
        total = sum(c.duration for c in clips)
        tolerance = target * 0.2  # 允许±20%误差

        if abs(total - target) <= tolerance:
            return clips

        if total > target + tolerance:
            # 太长：从末尾砍（保留叙事完整性）
            result = []
            acc = 0
            for clip in clips:
                if acc + clip.duration <= target + tolerance:
                    result.append(clip)
                    acc += clip.duration
                else:
                    # 最后一个片段可能需要截短
                    remaining = target - acc
                    if remaining > settings.min_clip_duration:
                        clip.end_time = clip.start_time + remaining
                        clip.duration = remaining
                        result.append(clip)
                    break
            return result
        else:
            # 太短：不填充，保持自然
            return clips

    def estimate_time(self, ctx: PipelineContext) -> float:
        return 2.0  # 纯计算，很快

"""
Step 4: 音乐踩点合成
- 分析背景音乐节拍（Librosa）
- 将片段切换点对齐到节拍
- 添加转场效果
"""
import logging
import subprocess
from pathlib import Path
from typing import Optional

from app.config import settings
from app.models.schema import ClipInfo
from .base import PipelineStepBase, PipelineContext, PipelineStep

logger = logging.getLogger(__name__)


class MusicSyncStep(PipelineStepBase):
    """音乐踩点：让视频切换和音乐节拍同步"""

    step = PipelineStep.MUSIC_SYNC

    async def execute(self, ctx: PipelineContext, on_progress=None) -> PipelineContext:
        clips = ctx.ordered_clips
        logger.info(f"[Step4] 音乐踩点开始，{len(clips)} 个片段")

        if on_progress:
            on_progress(0.2, "分析音乐节拍...")

        # 1. 分析节拍
        beats = await self._analyze_music_beats(ctx.music_mood)

        if on_progress:
            on_progress(0.5, "对齐片段到节拍...")

        # 2. 调整片段时长，让切换点对齐节拍
        synced = self._align_to_beats(clips, beats)

        ctx.music_synced_clips = synced

        if on_progress:
            on_progress(1.0, "音乐踩点完成")

        logger.info(f"[Step4] 完成")
        return ctx

    async def _analyze_music_beats(self, mood: Optional[str]) -> list[float]:
        """分析音乐节拍，返回节拍时间点列表"""
        # TODO: 用Librosa分析真实音乐文件
        # MVP阶段：假设120BPM，每0.5秒一个节拍
        bpm = 120
        beat_interval = 60.0 / bpm
        duration = 90  # 假设90秒
        beats = [i * beat_interval for i in range(int(duration / beat_interval))]
        return beats

    def _align_to_beats(
        self,
        clips: list[ClipInfo],
        beats: list[float]
    ) -> list[ClipInfo]:
        """微调每个片段的时长，让总时长落在节拍上"""
        if not beats or not clips:
            return clips

        result = []
        beat_idx = 0
        timeline_pos = 0.0

        for clip in clips:
            result.append(clip)
            timeline_pos += clip.duration

            # 找最近的节拍
            while beat_idx < len(beats) and beats[beat_idx] < timeline_pos:
                beat_idx += 1

            if beat_idx < len(beats):
                target = beats[beat_idx]
                diff = target - timeline_pos
                # 微调（±0.3秒内）
                if abs(diff) < 0.3:
                    clip.duration += diff
                    timeline_pos = target

        return result

    def estimate_time(self, ctx: PipelineContext) -> float:
        return 3.0

"""
Step 5: 合成导出
- FFmpeg 直接调用（不用MoviePy，性能更好）
- 拼接片段 + 背景音乐 + 字幕 → MP4
- 支持导出剪映草稿 / Premiere XML
"""
import json
import logging
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

from app.config import settings
from app.models.schema import ClipInfo, ExportFormat
from .base import PipelineStepBase, PipelineContext, PipelineStep

logger = logging.getLogger(__name__)


class ExportStep(PipelineStepBase):
    """合成导出：拼成最终视频"""

    step = PipelineStep.EXPORT

    async def execute(self, ctx: PipelineContext, on_progress=None) -> PipelineContext:
        clips = ctx.music_synced_clips or ctx.ordered_clips
        logger.info(f"[Step5] 合成导出开始，{len(clips)} 个片段")

        if on_progress:
            on_progress(0.1, "准备片段文件...")

        # 1. 切割每个片段为独立文件
        clip_files = []
        total = len(clips)
        for i, clip in enumerate(clips):
            if on_progress:
                on_progress(0.1 + 0.4 * (i / total), f"切割片段 {i+1}/{total}")
            clip_path = await self._cut_clip(clip, ctx.project_dir, i)
            if clip_path:
                clip_files.append(clip_path)

        if on_progress:
            on_progress(0.5, "拼接视频...")

        # 2. 拼接
        concat_path = await self._concat_clips(clip_files, ctx.project_dir)

        if on_progress:
            on_progress(0.8, "添加音乐和字幕...")

        # 3. 加音乐+导出
        output_path = str(Path(ctx.project_dir) / "output.mp4")
        await self._add_music_and_export(concat_path, output_path)

        ctx.output_path = output_path

        if on_progress:
            on_progress(1.0, "导出完成！")

        logger.info(f"[Step5] 导出完成: {output_path}")
        return ctx

    async def _cut_clip(
        self, clip: ClipInfo, project_dir: str, index: int
    ) -> Optional[str]:
        """从原始素材中切割单个片段"""
        output = Path(project_dir) / "clips" / f"clip_{index:04d}.mp4"
        output.parent.mkdir(parents=True, exist_ok=True)

        duration = clip.end_time - clip.start_time
        cmd = [
            settings.ffmpeg_path,
            "-ss", str(clip.start_time),
            "-i", clip.source_file,
            "-t", str(duration),
            "-c:v", "libx264",
            "-c:a", "aac",
            "-preset", "fast",
            "-y", str(output)
        ]
        try:
            subprocess.run(cmd, capture_output=True, timeout=120)
            return str(output) if output.exists() else None
        except Exception as e:
            logger.error(f"切割片段失败: {e}")
            return None

    async def _concat_clips(self, clip_files: list[str], project_dir: str) -> str:
        """用FFmpeg concat拼接所有片段"""
        if not clip_files:
            raise ValueError("没有可拼接的片段")

        # 创建concat列表文件
        concat_list = Path(project_dir) / "concat.txt"
        with open(concat_list, "w") as f:
            for clip_path in clip_files:
                f.write(f"file '{clip_path}'\n")

        output = str(Path(project_dir) / "concat.mp4")
        cmd = [
            settings.ffmpeg_path,
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_list),
            "-c", "copy",
            "-y", output
        ]
        subprocess.run(cmd, capture_output=True, timeout=300)
        return output

    async def _add_music_and_export(self, video_path: str, output_path: str):
        """添加背景音乐，输出最终视频"""
        # TODO: 接入真实音乐文件
        # MVP阶段：只复制视频
        cmd = [
            settings.ffmpeg_path,
            "-i", video_path,
            "-c:v", "libx264",
            "-c:a", "aac",
            "-preset", "fast",
            "-y", output_path
        ]
        subprocess.run(cmd, capture_output=True, timeout=300)

    def export_jianying_draft(
        self,
        clips: list[ClipInfo],
        output_path: str
    ) -> str:
        """导出剪映(CapCut)草稿文件"""
        # TODO: 实现剪映草稿JSON格式
        draft = {
            "version": "1.0",
            "tracks": [
                {
                    "type": "video",
                    "segments": [
                        {
                            "source": clip.source_file,
                            "source_start": clip.start_time,
                            "source_end": clip.end_time,
                            "target_start": 0,  # 后续计算
                            "target_end": clip.duration,
                            "description": clip.description,
                            "tags": clip.tags,
                        }
                        for clip in clips
                    ]
                }
            ]
        }
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(draft, f, ensure_ascii=False, indent=2)
        return output_path

    def estimate_time(self, ctx: PipelineContext) -> float:
        clips = ctx.music_synced_clips or ctx.ordered_clips
        return len(clips) * 2.0

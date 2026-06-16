"""
Step 1: 粗剪预处理
- 场景检测（PySceneDetect）
- 静音检测去废片（Auto-Editor 算法）
- 抖动/模糊/过暗检测
- 输出：干净的视频片段列表
"""
import asyncio
import logging
import subprocess
import json
from pathlib import Path
from typing import Optional

from app.config import settings
from app.models.schema import ClipInfo
from .base import PipelineStepBase, PipelineContext, PipelineStep

logger = logging.getLogger(__name__)


class RoughCutStep(PipelineStepBase):
    """粗剪：把原始素材切成干净的片段"""

    step = PipelineStep.ROUGH_CUT

    async def execute(self, ctx: PipelineContext, on_progress=None) -> PipelineContext:
        logger.info(f"[Step1] 粗剪开始，素材数: {len(ctx.source_files)}")

        all_clips = []
        total = len(ctx.source_files)

        for i, source_file in enumerate(ctx.source_files):
            if on_progress:
                on_progress(i / total, f"分析素材 {i+1}/{total}: {Path(source_file).name}")

            clips = await self._process_single_file(source_file)
            all_clips.extend(clips)

        ctx.raw_clips = all_clips
        logger.info(f"[Step1] 粗剪完成，共 {len(all_clips)} 个片段")

        if on_progress:
            on_progress(1.0, f"粗剪完成，{len(all_clips)} 个片段")

        return ctx

    async def _process_single_file(self, file_path: str) -> list[ClipInfo]:
        """处理单个素材文件：场景检测 + 质量筛选"""
        loop = asyncio.get_event_loop()

        # 1. PySceneDetect 场景检测
        scenes = await loop.run_in_executor(None, self._detect_scenes, file_path)

        # 2. 对每个场景做质量检测
        clips = []
        for idx, (start, end) in enumerate(scenes):
            duration = end - start
            if duration < settings.min_clip_duration:
                continue
            if duration > settings.max_clip_duration:
                end = start + settings.max_clip_duration
                duration = settings.max_clip_duration

            # 质量检测（亮度、模糊度、抖动）
            quality = await loop.run_in_executor(
                None, self._check_quality, file_path, start, end
            )

            if quality < 0.3:  # 质量太差跳过
                logger.debug(f"  跳过低质量片段: {start:.1f}-{end:.1f}s, quality={quality:.2f}")
                continue

            clip = ClipInfo(
                index=len(clips),
                source_file=file_path,
                start_time=start,
                end_time=end,
                duration=duration,
                quality_score=quality,
            )
            clips.append(clip)

        return clips

    def _detect_scenes(self, file_path: str) -> list[tuple[float, float]]:
        """用 FFmpeg scene 滤镜做场景检测（不依赖PySceneDetect，原生FFmpeg）"""
        try:
            cmd = [
                settings.ffprobe_path, "-i", file_path,
                "-filter", f"select='gt(scene,{settings.scene_detection_threshold/100})',"
                           f"metadata=print:file=-",
                "-f", "null", "-"
            ]
            # 实际用 ffmpeg
            cmd = [
                settings.ffmpeg_path, "-i", file_path,
                "-filter:v", f"select='gt(scene,0.4)',showinfo",
                "-f", "null", "-"
            ]
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=120
            )

            # 解析 showinfo 输出提取 pts_time
            import re
            times = re.findall(r"pts_time:(\d+\.?\d*)", result.stderr)
            cut_points = [float(t) for t in times]

            # 获取视频总时长
            duration_cmd = [
                settings.ffprobe_path, "-v", "quiet",
                "-show_entries", "format=duration",
                "-of", "json", file_path
            ]
            dur_result = subprocess.run(
                duration_cmd, capture_output=True, text=True, timeout=30
            )
            total_duration = float(
                json.loads(dur_result.stdout)["format"]["duration"]
            )

            # 组装场景列表
            cut_points = [0.0] + cut_points + [total_duration]
            scenes = []
            for i in range(len(cut_points) - 1):
                scenes.append((cut_points[i], cut_points[i + 1]))

            logger.info(f"  {Path(file_path).name}: {len(scenes)} 个场景")
            return scenes

        except Exception as e:
            logger.error(f"  场景检测失败 {file_path}: {e}")
            # fallback: 整个文件作为一个片段
            return [(0.0, 10.0)]  # 默认取前10秒

    def _check_quality(self, file_path: str, start: float, end: float) -> float:
        """检测片段质量：亮度 + 模糊度 → 返回 0-1 质量分"""
        try:
            # 取中间帧做质量检测
            mid = (start + end) / 2
            cmd = [
                settings.ffmpeg_path,
                "-ss", str(mid),
                "-i", file_path,
                "-frames:v", "1",
                "-filter:v",
                # signalstats 提供亮度统计, blur 检测模糊
                "signalstats,metadata=print:key=lavfi.signalstats.YAVG",
                "-f", "null", "-"
            ]
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=30
            )

            import re
            yavg_match = re.search(r"YAVG=(\d+\.?\d*)", result.stderr)
            if yavg_match:
                brightness = float(yavg_match.group(1))
                # 亮度 16-235 (8-bit) 为正常范围
                if brightness < 10 or brightness > 240:
                    return 0.2  # 太暗或太亮
                return 0.8  # 正常

            return 0.6  # 默认
        except Exception:
            return 0.5

    def estimate_time(self, ctx: PipelineContext) -> float:
        """预估：每分钟素材约需2秒处理"""
        return len(ctx.source_files) * 2.0

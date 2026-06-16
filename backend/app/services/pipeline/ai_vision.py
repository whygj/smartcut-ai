"""
Step 2: AI 视觉理解
- 对每个片段抽取关键帧
- 调用视觉大模型（Qwen2-VL / GLM-4V）理解内容
- 输出：每个片段的标签 + 描述 + 趣味度评分
"""
import asyncio
import base64
import logging
import subprocess
from pathlib import Path
from typing import Optional

from app.config import settings
from app.models.schema import ClipInfo, ClipTag
from .base import PipelineStepBase, PipelineContext, PipelineStep

logger = logging.getLogger(__name__)


class AIVisionStep(PipelineStepBase):
    """AI视觉理解：看懂每个片段在拍什么"""

    step = PipelineStep.AI_VISION

    async def execute(self, ctx: PipelineContext, on_progress=None) -> PipelineContext:
        clips = ctx.raw_clips
        logger.info(f"[Step2] AI视觉理解开始，{len(clips)} 个片段")

        analyzed = []
        total = len(clips)

        # 并发处理（最多3个同时）
        semaphore = asyncio.Semaphore(3)

        async def analyze_one(idx: int, clip: ClipInfo):
            async with semaphore:
                if on_progress:
                    on_progress(idx / total, f"AI分析片段 {idx+1}/{total}")
                return await self._analyze_clip(clip)

        tasks = [analyze_one(i, clip) for i, clip in enumerate(clips)]
        analyzed = await asyncio.gather(*tasks)

        ctx.analyzed_clips = list(analyzed)
        logger.info(f"[Step2] AI视觉理解完成")

        if on_progress:
            on_progress(1.0, f"AI分析完成，{len(analyzed)} 个片段已标注")

        return ctx

    async def _analyze_clip(self, clip: ClipInfo) -> ClipInfo:
        """分析单个片段"""
        loop = asyncio.get_event_loop()

        # 1. 抽取关键帧（取片段中间帧）
        frame_path = await loop.run_in_executor(
            None, self._extract_keyframe, clip
        )
        if not frame_path:
            clip.description = "无法提取画面"
            clip.tags = [ClipTag.UNKNOWN]
            return clip

        clip.thumbnail = frame_path

        # 2. 调用视觉模型分析
        result = await self._call_vision_model(frame_path)
        clip.description = result.get("description", "")
        clip.tags = [ClipTag(t) for t in result.get("tags", ["unknown"])]
        clip.interest_score = result.get("interest_score", 0.5)

        return clip

    def _extract_keyframe(self, clip: ClipInfo) -> Optional[str]:
        """从片段中间抽取一帧作为关键帧"""
        mid_time = (clip.start_time + clip.end_time) / 2
        thumb_dir = Path(settings.cache_dir) / "thumbnails"
        thumb_dir.mkdir(parents=True, exist_ok=True)
        output = thumb_dir / f"clip_{clip.index}_{int(mid_time)}.jpg"

        if output.exists():
            return str(output)

        try:
            cmd = [
                settings.ffmpeg_path,
                "-ss", str(mid_time),
                "-i", clip.source_file,
                "-frames:v", "1",
                "-q:v", "2",
                "-y", str(output)
            ]
            subprocess.run(cmd, capture_output=True, timeout=30)
            return str(output) if output.exists() else None
        except Exception as e:
            logger.error(f"提取关键帧失败: {e}")
            return None

    async def _call_vision_model(self, image_path: str) -> dict:
        """调用视觉大模型分析画面"""
        # 读取图片转base64
        with open(image_path, "rb") as f:
            img_b64 = base64.b64encode(f.read()).decode()

        # 统一接口，后续接入具体Provider
        # TODO: 接入 Qwen2-VL / GLM-4V / GPT-4V
        prompt = """分析这个视频截图，返回JSON格式：
{
  "description": "一句话描述画面内容（中文）",
  "tags": ["标签1", "标签2"],
  "interest_score": 0.0-1.0
}

标签必须从以下选择：
- purchasing: 采购/买卖
- making: 制作/加工
- distributing: 分发/发放
- tasting: 品尝/食用
- people: 人物特写
- scenery: 风景/环境
- detail: 细节特写
- action: 动作/运动
- emotion: 情感/表情

interest_score: 画面趣味度，0=无聊 1=非常有趣"""

        # 占位：实际调用视觉模型API
        # from app.services.llm import get_vision_provider
        # provider = get_vision_provider()
        # return await provider.analyze_image(img_b64, prompt)

        # MVP阶段返回默认值
        return {
            "description": "待AI分析",
            "tags": ["unknown"],
            "interest_score": 0.5
        }

    def estimate_time(self, ctx: PipelineContext) -> float:
        """每个片段约2秒（含API调用）"""
        return len(ctx.raw_clips) * 2.0

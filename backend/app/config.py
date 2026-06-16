"""
SmartCut AI 配置管理
支持环境变量 + .env 文件 + 默认值
"""
import os
from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """全局配置"""

    # === 应用 ===
    app_name: str = "SmartCut AI"
    app_version: str = "0.1.0"
    debug: bool = Field(default=True, alias="DEBUG")

    # === 路径 ===
    base_dir: Path = Path(__file__).parent.parent.parent
    upload_dir: Path = base_dir / "uploads"
    output_dir: Path = base_dir / "output"
    cache_dir: Path = base_dir / "cache"
    music_dir: Path = base_dir / "resources" / "music"

    # === 服务器 ===
    host: str = "0.0.0.0"
    port: int = 8000

    # === Redis / Celery ===
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # === LLM 配置 ===
    llm_provider: str = "openai"  # openai / deepseek / qwen / glm / ollama
    llm_api_key: str = ""
    llm_base_url: str = ""
    llm_model: str = "deepseek-chat"

    # === 视觉模型 ===
    vision_model: str = "qwen2-vl"  # qwen2-vl / glm-4v / openai-vision
    vision_api_key: str = ""
    vision_base_url: str = ""

    # === TTS ===
    tts_engine: str = "edge-tts"  # edge-tts / azure / custom
    tts_voice: str = "zh-CN-YunxiNeural"

    # === 视频处理 ===
    ffmpeg_path: str = "ffmpeg"
    ffprobe_path: str = "ffprobe"
    default_resolution: tuple = (1080, 1920)  # 9:16 竖屏
    default_fps: int = 30
    default_bitrate: str = "5M"

    # === AI 剪辑参数 ===
    scene_detection_threshold: float = 27.0  # PySceneDetect 灵敏度
    min_clip_duration: float = 1.5  # 最短片段（秒）
    max_clip_duration: float = 8.0  # 最长片段（秒）
    target_video_duration: int = 60  # 目标成片时长（秒）
    silence_threshold: float = 0.04  # 静音检测阈值（RMS）
    motion_threshold: float = 0.02  # 运动检测阈值

    # === 素材源 ===
    pexels_api_key: str = ""
    pixabay_api_key: str = ""

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

    def ensure_dirs(self):
        """确保所有必要目录存在"""
        for d in [self.upload_dir, self.output_dir, self.cache_dir, self.music_dir]:
            d.mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_dirs()

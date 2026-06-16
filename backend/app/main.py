"""
SmartCut AI — 智能视频剪辑引擎
FastAPI 主入口，支持 WebUI + API 双模式
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.api.routes import pipeline, upload, project

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 SmartCut AI starting...")
    # 启动时初始化
    logger.info(f"   Upload dir: {settings.upload_dir}")
    logger.info(f"   Output dir: {settings.output_dir}")
    logger.info(f"   LLM Provider: {settings.llm_provider}")
    logger.info(f"   Vision Model: {settings.vision_model}")
    yield
    logger.info("👋 SmartCut AI shutting down...")


app = FastAPI(
    title="SmartCut AI",
    description="开源智能视频剪辑引擎 — 丢素材进去，成片出来。AI理解内容，自动叙事排序，智能配乐卡点。",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境改为具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(upload.router, prefix="/api/v1", tags=["素材上传"])
app.include_router(pipeline.router, prefix="/api/v1", tags=["剪辑流水线"])
app.include_router(project.router, prefix="/api/v1", tags=["项目管理"])


@app.get("/", tags=["健康检查"])
async def root():
    return {
        "name": "SmartCut AI",
        "version": "0.1.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health", tags=["健康检查"])
async def health():
    return {"status": "ok"}

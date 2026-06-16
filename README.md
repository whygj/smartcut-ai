# 🎬 SmartCut AI

> **开源智能视频剪辑引擎** — 丢素材进去，成片出来。AI理解内容，自动叙事排序，智能配乐卡点。

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue.svg)](https://www.docker.com/)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)]()

---

## 🤔 为什么需要 SmartCut AI？

你拍了一堆视频素材，想让AI帮你剪成一条完整的短视频。你试过现有的工具，发现：

- **剪映/CapCut 一键成片**：只是套模板，不理解内容
- **Opus Clip / AutoClip**：只能从长视频里找高光，不会剪辑
- **MoneyPrinterTurbo**：是从关键词生成视频，不是处理你的素材

**SmartCut AI 做的事：**

```
你的20段素材 → AI看懂每段在拍什么 → 按叙事逻辑排序 → 音乐踩点 → 直出成片
```

### 与现有工具对比

| 能力 | 剪映一键成片 | AutoClip | MoneyPrinterTurbo | **SmartCut AI** |
|------|:----------:|:--------:|:-----------------:|:---------------:|
| 处理用户素材 | ✅ | ✅ | ❌ | ✅ |
| AI理解内容 | ❌ | ⚠️ 字幕 | ❌ | ✅ 视觉模型 |
| 叙事排序 | ❌ | ❌ | ❌ | ✅ **核心壁垒** |
| 音乐踩点 | ⚠️ | ❌ | ❌ | ✅ |
| 编辑器导出 | ❌ | ❌ | ❌ | ✅ 剪映/Premiere |
| API模式 | ❌ | ✅ | ✅ | ✅ |
| Docker部署 | ❌ | ✅ | ✅ | ✅ |
| 完全开源MIT | - | ✅ | ✅ | ✅ |

---

## ✨ 核心功能

### 🎯 五步智能Pipeline

| 步骤 | 名称 | 做什么 | 技术 |
|------|------|--------|------|
| Step 1 | **粗剪预处理** | 场景检测 → 去静音 → 去模糊/抖动/过暗 | FFmpeg + 算法 |
| Step 2 | **AI视觉理解** | 逐帧分析 → 识别内容 → 打标签评分 | Qwen2-VL / GLM-4V |
| Step 3 | **叙事排序** | 按故事逻辑排序片段 | LLM + 叙事模板 |
| Step 4 | **音乐踩点** | 分析节拍 → 片段切换对齐节拍 | Librosa |
| Step 5 | **合成导出** | 拼接 + 音乐 + 字幕 → MP4/剪映/Premiere | FFmpeg |

### 📖 叙事模板（核心差异化）

SmartCut AI 理解"讲故事"的逻辑：

- **时间线叙事**：采购 → 制作 → 分发 → 品尝
- **活动记录**：人物 → 过程 → 高潮 → 收尾
- **美食叙事**：食材 → 制作细节 → 成品 → 品尝 → 情感
- **Vlog风格**：环境 → 人物 → 活动 → 感受
- **高光混剪**：按趣味度排序

### 🔌 双模式

- **WebUI模式**：浏览器操作，拖拽上传，实时进度，适合普通用户
- **API模式**：RESTful API + WebSocket，适合开发者集成

---

## 🚀 快速开始

### 方式一：Docker 一键部署（推荐）

```bash
git clone https://github.com/yaotutu/smartcut-ai.git
cd smartcut-ai
cp .env.example .env  # 填入你的API Key
docker compose up -d
```

- WebUI: http://localhost:3000
- API文档: http://localhost:8000/docs

### 方式二：本地开发

**后端：**
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**前端：**
```bash
cd frontend
npm install
npm run dev
```

### 系统要求

- **FFmpeg**（必须）：`sudo apt install ffmpeg` 或 [Windows下载](https://ffmpeg.org/download.html)
- **Python 3.11+**
- **Node.js 18+**（前端开发）
- **Docker + Docker Compose**（Docker部署）
- **GPU可选**：有NVIDIA显卡可加速AI推理

---

## 🏗️ 架构

```
┌─────────────────────────────────────────────┐
│           React WebUI (端口 3000)            │
│   素材上传 · 实时进度 · 时间线预览 · 导出      │
└─────────────────┬───────────────────────────┘
                  │ REST API + WebSocket
┌─────────────────▼───────────────────────────┐
│          FastAPI 后端 (端口 8000)             │
│          Swagger文档 · 双模式                 │
├─────────────────────────────────────────────┤
│              Pipeline 引擎                    │
│                                              │
│   Step1 粗剪 → Step2 AI理解 → Step3 排序     │
│           → Step4 踩点 → Step5 导出           │
│                                              │
├─────────────────────────────────────────────┤
│  LLM Service │ Vision Service │ TTS Service  │
│  (20+ 适配器)  │ (Qwen2-VL等)   │ (多引擎)     │
├─────────────────────────────────────────────┤
│  Redis + Celery 异步任务队列                  │
└─────────────────────────────────────────────┘
```

### 项目结构

```
smartcut-ai/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI 入口
│   │   ├── config.py            # 全局配置
│   │   ├── api/routes/          # API 路由
│   │   │   ├── upload.py        # 素材上传
│   │   │   ├── pipeline.py      # Pipeline控制
│   │   │   └── project.py       # 项目管理
│   │   ├── models/schema.py     # 数据模型
│   │   ├── services/
│   │   │   └── pipeline/        # 核心！五步流水线
│   │   │       ├── base.py      # 步骤基类
│   │   │       ├── rough_cut.py # Step1: 粗剪
│   │   │       ├── ai_vision.py # Step2: AI理解
│   │   │       ├── narrative.py # Step3: 叙事排序 ★
│   │   │       ├── music_sync.py# Step4: 音乐踩点
│   │   │       ├── export.py    # Step5: 导出
│   │   │       └── orchestrator.py # 编排引擎
│   │   └── ...
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                    # React WebUI（开发中）
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 🔧 配置

编辑 `.env` 文件：

```env
# LLM（选一个）
LLM_PROVIDER=deepseek
LLM_API_KEY=your-key

# 视觉模型（选一个）
VISION_MODEL=qwen2-vl
VISION_API_KEY=your-key

# TTS
TTS_ENGINE=edge-tts  # 免费选项
```

**支持的LLM Provider：** OpenAI / DeepSeek / Qwen / GLM / Ollama（本地）

**支持的视觉模型：** Qwen2-VL / GLM-4V / GPT-4V

---

## 📖 API 文档

启动后访问 http://localhost:8000/docs 查看完整Swagger文档。

**快速示例：**

```python
import httpx

# 1. 创建项目
r = httpx.post("http://localhost:8000/api/v1/projects", data={
    "name": "端午节包粽子",
    "style": "warm",
    "target_duration": 60
})
project_id = r.json()["id"]

# 2. 上传素材
httpx.post(f"http://localhost:8000/api/v1/projects/{project_id}/upload",
    files=[("files", open("video1.mp4", "rb")), ...]
)

# 3. 启动Pipeline
httpx.post("http://localhost:8000/api/v1/pipeline/run", json={
    "project_id": project_id,
    "style": "warm"
})

# 4. 查进度
progress = httpx.get(f"http://localhost:8000/api/v1/pipeline/progress/{project_id}")

# 5. 下载成片
httpx.get(f"http://localhost:8000/api/v1/projects/{project_id}/download")
```

---

## 🗺️ Roadmap

### v0.1.0 — MVP（当前）
- [x] 后端架构搭建（FastAPI + Pipeline引擎）
- [x] 粗剪预处理（场景检测+质量检测）
- [x] 叙事排序引擎（核心）
- [x] FFmpeg合成导出
- [x] REST API + WebSocket
- [ ] React WebUI
- [ ] AI视觉理解接入Qwen2-VL

### v0.2.0
- [ ] 剪映/Premiere草稿导出
- [ ] 音乐踩点（Librosa节拍分析）
- [ ] Docker一键部署完善

### v0.3.0
- [ ] 多语言TTS配音
- [ ] 声音克隆
- [ ] 批量处理

### v1.0.0
- [ ] 时间线编辑器（WebUI）
- [ ] 用户系统
- [ ] 插件系统

---

## 🤝 贡献

欢迎提交 Issue 和 PR！

---

## 📄 License

MIT License — 完全开源，商用自由。

---

## 🙏 致谢

本项目吸取了以下优秀开源项目的优点：

- [MoneyPrinterTurbo](https://github.com/harry0703/MoneyPrinterTurbo) — MVC架构 + LLM适配器
- [AutoClip](https://github.com/zhouxiaoka/autoclip) — 前后端分离 + Celery异步
- [NarratoAI](https://github.com/linyqh/NarratoAI) — Qwen2-VL视频理解
- [Auto-Editor](https://github.com/WyattBlue/auto-editor) — 静音/运动检测算法
- [JJYB_AI智剪](https://github.com/jianjieyiban/JJYB_AI_VideoAutoCut) — 音乐踩点算法

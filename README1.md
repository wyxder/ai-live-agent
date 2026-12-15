<p align="center"><img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white" /> <img src="https://img.shields.io/badge/FastAPI-0.115-009688?style=flat-square&logo=fastapi&logoColor=white" /> <img src="https://img.shields.io/badge/React-19-61DAFB?style=flat-square&logo=react&logoColor=black" /> <img src="https://img.shields.io/badge/TypeScript-6-3178C6?style=flat-square&logo=typescript&logoColor=white" /> <img src="https://img.shields.io/badge/Vite-8-646CFF?style=flat-square&logo=vite&logoColor=white" /> <img src="https://img.shields.io/badge/Tailwind_CSS-3.4-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white" /> <img src="https://img.shields.io/badge/PostgreSQL-16-4169E1?style=flat-square&logo=postgresql&logoColor=white" /> <img src="https://img.shields.io/badge/SQLAlchemy-2.0-D71F00?style=flat-square&logo=sqlalchemy&logoColor=white" /> <img src="https://img.shields.io/badge/FFmpeg.wasm-Browser-FF6600?style=flat-square&logo=ffmpeg&logoColor=white" /> <img src="https://img.shields.io/badge/License-MIT-yellow?style=flat-square" /></p>

<h1 align="center">✂️ AI Slice — 直播切片自动剪辑 Agent</h1>

> 上传一场数小时的直播回放，AI 自动完成「音频提取 → 语音转录 → 内容理解 → 精彩片段定位 → 浏览器端一键切片」，把找素材的时间还给创作。

---

## 📋 项目简介

AI Slice 是一个面向直播运营、短视频创作者和内容团队的**端到端自动切片工作站**。项目采用「**浏览器负责媒体处理、服务端负责 AI 编排**」的轻量架构：前端使用 FFmpeg.wasm 在本地提取音频和裁切视频，后端只负责 ASR 转录与 LLM 精彩片段分析，最终输出带标题、摘要、爆款指数、发布文案和剪辑思路的结构化切片清单。

| 目标 | 实现 |
|------|------|
| 不再上传 GB 级完整视频 | 浏览器内提取 16kHz 单声道 MP3，2.5 GB 视频约压缩到 30 MB，上传体积减少约 99% |
| 不再人工看完整场回放 | ASR + 大模型按场景识别高能片段，输出精确到秒的时间区间 |
| 不再手动写标题文案 | 每个切片自动生成标题、摘要、发布文案、1–10 分爆款指数 |
| 不再来回切换剪辑工具 | 浏览器端按 AI 时间点批量裁切，打包 ZIP 直接下载 |
| 后续运营素材 | 按需生成 5 个抖音风格爆款标题和 5 维结构化剪辑思路 |

> 说明：当前代码的**真实实现**是「纯前端 FFmpeg 架构」——服务端只做 ASR + LLM，不接触视频本体。`/api/upload/video`、`clipping` 状态和 `/api/clips/{id}/download` 属于**历史兼容或预留能力**，并非当前主链路，详见「⚠️ 已知限制与风险」。

---

## 🛠️ 技术栈

### 🎨 前端

| 分类 | 技术 | 版本 | 用途 |
|------|------|:----:|------|
| UI 框架 | React | 19.2 | 组件化页面与状态管理 |
| 开发语言 | TypeScript | ~6.0 | 类型安全的接口与业务模型 |
| 构建工具 | Vite | 8.0 | 开发服务器、HMR、生产构建、`/api` 代理 |
| 样式方案 | Tailwind CSS + PostCSS + Autoprefixer | 3.4 | Glassmorphism 暗色主题、响应式布局 |
| 路由 | React Router DOM | 7.14 | `/upload`、`/tasks`、`/tasks/:id` |
| HTTP 客户端 | Axios | 1.14 | REST 调用、上传进度、`AbortSignal` 取消 |
| 浏览器媒体处理 | @ffmpeg/ffmpeg + @ffmpeg/core + @ffmpeg/util | 0.12 | WORKERFS 挂载、音频提取、视频切片 |
| ZIP 打包 | fflate | 0.8 | 在浏览器内将多个切片压缩为 ZIP |
| 字体 / 图标 | Inter + 内联 SVG | — | 无额外 UI 组件库，保持轻量 |

### 🧰 后端

| 分类 | 技术 | 版本 | 用途 |
|------|------|:----:|------|
| Web 框架 | FastAPI | 0.115 | 异步 REST API、SSE、OpenAPI 文档 |
| ASGI 服务器 | Uvicorn | 0.30 | 本地开发与生产运行 |
| ORM | SQLAlchemy（async） | 2.0.35 | 异步数据库访问、关系映射 |
| 数据库驱动 | asyncpg / psycopg | 0.30 / 3.2 | PostgreSQL 异步连接 |
| 数据库迁移 | Alembic | 1.14 | 版本化 Schema 管理 |
| 配置管理 | pydantic-settings | 2.5 | `.env` 环境变量加载与校验 |
| 数据库 | PostgreSQL | 16 | 任务、切片、转录 JSON 持久化 |
| 后台任务 | asyncio 协程池 | 标准库 | 单进程内并发处理 pending 任务 |
| HTTP 客户端 | httpx | 0.27 | 火山引擎 / Groq ASR 调用 |
| LLM SDK | openai | 1.50 | `AsyncOpenAI` 调用 Agnes OpenAI 兼容接口 |
| 音频处理 | pydub | 0.25 | 音频处理依赖（当前主链路以 FFmpeg.wasm 为主） |
| 测试 | pytest / unittest | 8.4 | 后端单元测试 |
| 包管理 | uv | — | 依赖安装、锁文件、虚拟环境管理 |

### 🤖 AI 服务

| 能力 | 服务 / 模型 | 接口 | 说明 |
|------|-------------|------|------|
| 语音识别（默认） | 火山引擎 MediaKit ASR | `asr-subtitles` | 本地上传模式：申请预签名地址 → PUT 音频 → `mediakit://file_id` 提交 → 轮询任务；支持说话人区分，单文件上限 5 GB |
| 语音识别（备选） | Groq Whisper | `whisper-large-v3-turbo` | 长音频按 25 分钟切分后逐段转录，再合并时间偏移 |
| 精彩片段分析 | Agnes 大模型 | `agnes-3.0-flash` | OpenAI 兼容接口；按约 6000 Token/批分析转录文本，3 次重试 |
| 爆款标题生成 | Agnes 大模型 | `agnes-3.0-flash` | 生成 5 个抖音风格标题，温度 0.8 |
| 剪辑思路生成 | Agnes 大模型 | `agnes-3.0-flash` | 输出特效、配乐、字幕、节奏、封面 5 维建议，温度 0.5 |
| 视频处理（前端） | FFmpeg.wasm | `@ffmpeg/core` | 浏览器端音频提取、按时间段 `-c copy` 切片 |
| 视频处理（后端可选） | FFmpeg / ffprobe | 本地可执行文件 | 仅在 Groq 分片、历史任务时长回填等场景需要 |

### 🗄️ 基础设施

| 组件 | 方案 | 说明 |
|------|------|------|
| 容器化 | Docker Compose | 仓库仅提供 `postgres:16-alpine`，后端/前端默认本机运行 |
| 文件存储 | 本地文件系统 | `STORAGE_DIR=./storage`，保存上传音频与历史切片 |
| 临时目录 | 本地目录 | `TEMP_DIR=/tmp/ai-slice`，Pipeline 结束后自动清理 |
| 进度推送 | SSE | 从 PostgreSQL 读取进度，前端 1 秒一条事件 |
| 反向代理 | Vite 开发代理 / Nginx（生产建议） | 开发环境 `/api → http://localhost:8001` |

---

## 📁 目录结构

```text
ai-live-agent/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── upload.py              # 音频 / 视频上传
│   │   │   ├── tasks.py               # 任务 CRUD、重试、重命名、SSE 进度
│   │   │   ├── clips.py               # 切片列表、下载、爆款标题、剪辑思路
│   │   │   └── export.py              # 导出路由预留（当前无实际路由）
│   │   ├── models/
│   │   │   ├── database.py            # Task / Clip ORM 模型
│   │   │   └── schemas.py             # Pydantic 请求 / 响应模型
│   │   ├── services/
│   │   │   ├── analyzer.py            # 多场景 LLM 精彩片段分析
│   │   │   ├── transcriber.py         # 火山引擎 / Groq ASR
│   │   │   ├── llm_client.py          # Agnes 客户端单例
│   │   │   ├── viral_title_generator.py
│   │   │   ├── editing_guide_generator.py
│   │   │   ├── clipper.py             # 服务端 FFmpeg 工具（历史/可选）
│   │   │   ├── ffmpeg_tools.py        # ffmpeg / ffprobe 路径解析
│   │   │   ├── task_runner.py         # 协程池任务领取与恢复
│   │   │   ├── task_progress.py       # 进度写入与排队位置
│   │   │   ├── task_duration.py       # 缺失时长惰性回填
│   │   │   └── task_lifecycle.py      # 重试、存储清理
│   │   ├── workers/
│   │   │   └── pipeline.py            # 音频 → ASR → LLM → clip plans
│   │   ├── config.py                  # Pydantic Settings
│   │   ├── db.py                      # AsyncEngine / Session
│   │   ├── migrate.py                 # Alembic 编程式迁移
│   │   └── main.py                    # FastAPI 入口（v0.2.0）
│   ├── alembic/versions/              # 6 个数据库迁移
│   ├── tests/                         # 后端测试
│   ├── pyproject.toml                 # uv 项目与依赖
│   ├── uv.lock
│   └── .env.example
├── frontend/
│   ├── public/                        # favicon / icons；FFmpeg core 可放此处
│   ├── src/
│   │   ├── pages/
│   │   │   ├── UploadPage.tsx         # 场景选择、上传、创建任务
│   │   │   ├── TaskListPage.tsx       # 历史任务看板
│   │   │   └── TaskDetailPage.tsx     # 进度、切片卡片、一键切片
│   │   ├── components/
│   │   │   ├── FileUploader.tsx       # 拖拽上传 + 音频提取
│   │   │   ├── TaskCard.tsx           # 任务卡片
│   │   │   ├── ClipCard.tsx           # 切片详情、标题、剪辑思路入口
│   │   │   ├── ProgressBar.tsx        # 阶段进度、ETA、耗时
│   │   │   ├── LocalClipExportModal.tsx
│   │   │   └── EditingGuideModal.tsx
│   │   ├── services/
│   │   │   ├── api.ts                 # Axios API 封装
│   │   │   ├── audioExtractor.ts      # FFmpeg.wasm 音频提取
│   │   │   ├── ffmpegRuntime.ts       # FFmpeg 实例复用、WORKERFS
│   │   │   └── videoClipExporter.ts   # 浏览器端批量切片 + ZIP
│   │   ├── utils/                     # 时间、轮询、上传、文件匹配等纯函数
│   │   ├── types/task.ts              # 前端类型与场景配置
│   │   ├── App.tsx / main.tsx
│   │   └── index.css                  # Tailwind 与玻璃拟态样式
│   ├── tests/                         # 前端纯函数测试文件
│   ├── package.json
│   └── vite.config.ts                 # 代理与 COOP/COEP 头
├── docs/                              # 架构、阶段原理、面试技术方案
├── scripts/                           # Windows 启动 / 停止脚本
├── docker-compose.yml                 # PostgreSQL 容器
├── Makefile                           # uv / alembic 快捷命令
├── start_windows.bat                  # Windows 一键启动
├── stop_windows.bat                   # Windows 一键停止
└── README1.md
```

---

## ⚡ 核心功能模块和工作流程

### 🧩 模块总览

| 模块 | 职责 | 关键文件 |
|------|------|----------|
| 上传与场景选择 | 选择直播 / 面试 / 课程场景，拖拽视频，浏览器端提取音频并上传 | `UploadPage.tsx`、`FileUploader.tsx`、`audioExtractor.ts` |
| 任务管理 | 任务列表、详情、重命名、删除、失败重试 | `TaskListPage.tsx`、`TaskDetailPage.tsx`、`TaskCard.tsx`、`api.ts` |
| 进度追踪 | SSE 实时进度、断线轮询兜底、浏览器完成通知、ETA 估算 | `ProgressBar.tsx`、`taskPolling.ts` |
| AI 处理 Pipeline | 音频校验 → ASR 转录 → PTS 偏移修正 → LLM 分析 → clip plans 落库 | `pipeline.py`、`transcriber.py`、`analyzer.py` |
| 后台调度 | 协程池并发领取 pending 任务、启动时恢复中断任务 | `task_runner.py` |
| 切片展示 | 时间区间、摘要、分类、爆款评分、发布文案、时间复制 | `ClipCard.tsx` |
| AI 二次创作 | 按需生成 5 个爆款标题、5 维剪辑思路 | `viral_title_generator.py`、`editing_guide_generator.py`、`EditingGuideModal.tsx` |
| 一键切片 | 选择原视频后在浏览器内批量裁切并打包 ZIP | `LocalClipExportModal.tsx`、`videoClipExporter.ts`、`localClipExport.ts` |
| 数据持久化 | `tasks` / `clips` 表、Alembic 迁移、JSON 字段 | `database.py`、`schemas.py`、`alembic/` |

### 🔄 端到端工作流程

```mermaid
sequenceDiagram
    autonumber
    actor U as 用户
    participant FE as 前端 React + FFmpeg.wasm
    participant API as FastAPI
    participant DB as PostgreSQL
    participant ASR as 火山引擎 / Groq
    participant LLM as Agnes 大模型

    U->>FE: 选择场景模式并拖入视频
    FE->>FE: FFmpeg.wasm 提取 16kHz 单声道 MP3
    FE->>FE: 解析视频 start_time / duration
    FE->>API: POST /api/upload/audio
    API-->>FE: audio_path
    FE->>API: POST /api/tasks
    API->>DB: 写入 pending 任务
    API-->>FE: task_id
    FE->>API: GET /api/tasks/{id}/progress（SSE）
    API->>DB: Worker 领取 pending → downloading
    API->>ASR: 提交音频转录
    ASR-->>API: [{start, end, text}]
    API->>API: 应用视频 PTS 偏移
    API->>LLM: 分批分析精彩片段
    LLM-->>API: 切片 JSON
    API->>API: 时间对齐 / 时长过滤 / 去重 / 排序
    API->>DB: 写入 clips + done
    API-->>FE: SSE progress=100
    FE->>FE: 生成爆款标题 / 剪辑思路（按需）
    U->>FE: 一键切片，选择原视频
    FE->>FE: FFmpeg.wasm 逐段裁切 + ZIP 打包
    U->>FE: 下载切片包
```

### 🧠 Pipeline 阶段说明

| 阶段 | 任务状态 | 进度 | 真实实现 |
|------|----------|:----:|----------|
| 音频就绪 | `transcribing` | 15% | 校验 `source_path` 存在且非空 |
| 语音转录 | `transcribing` | 15% → 60% | 按 `ASR_PROVIDER` 选择火山或 Groq；输出 `{start, end, text}` 段列表 |
| PTS 偏移修正 | `transcribing` | — | `video_start_offset > 1s` 时给所有转录段时间戳加偏移 |
| 精彩片段分析 | `analyzing` | 60% → 90% | 按场景 Prompt 分批（约 6000 Token/批），每批最多重试 3 次 |
| 时间对齐 | `analyzing` | — | 将 LLM 时间裁切并对齐到真实转录 segment 边界 |
| 时长过滤 | `analyzing` | — | 低于场景 `min_duration` 丢弃，超过 `max_duration` 截断 |
| 去重排序 | `analyzing` | — | 时间重叠超过阈值保留高分项，按爆款指数降序 |
| 结果落库 | `uploading` | 95% | 写入 `clips`，`file_key` 固定为 `None`（切片在浏览器生成） |
| 完成 | `done` | 100% | 前端可生成标题、剪辑思路或一键切片 |

### 📊 任务状态机

```text
pending
   │  Worker 领取
   ▼
downloading ──► transcribing ──► analyzing ──► uploading ──► done
   │                 │               │             │
   └─────────────────┴───────────────┴─────────────┴──► failed
                                                          │
                                     retry（pending / failed / done 可重试）
                                                          ▼
                                                       pending
```

| 状态 | 含义 | 说明 |
|------|------|------|
| `pending` | 等待处理 | 可计算 `queue_position`，0 表示下一个被领取 |
| `downloading` | Worker 已领取 | 当前架构不再下载视频，仅作为任务占位状态 |
| `transcribing` | 转录中 | 火山 / Groq ASR |
| `analyzing` | LLM 分析中 | 多批次分析、对齐、去重 |
| `clipping` | 视频切片中 | **历史/预留状态**，纯前端切片架构不经过 |
| `uploading` | 结果落库 | 保存 clip plans |
| `done` | 完成 | 可在浏览器端切片 |
| `failed` | 失败 | 前端展示错误并支持重试 |

### 🎬 三种场景模式

| 场景 | 标识 | 切片目标 | 最短 | 最长 | 去重阈值 |
|------|------|----------|:----:|:----:|:--------:|
| 直播回放 | `livestream` | 高能时刻、搞笑片段、干货知识、互动、金句、带货亮点 | 10s | 300s | 30% |
| 面试录像 | `interview` | 按一问一答切分，保留完整问题与回答 | 30s | 600s | 20% |
| 课程讲座 | `lecture` | 按知识点切分，保留引入 → 讲解 → 总结 | 60s | 900s | 20% |

不同场景使用独立 Prompt 模板，并对齐不同的 `min_duration`、`max_duration` 和 `dedup_overlap_ratio`。

### ✂️ 浏览器端一键切片

1. 用户点击「✂️ 一键切片」，选择本任务对应的原视频。
2. `evaluateVideoSelection` 按文件名做匹配提示，降低选错视频导致时间点错位的风险。
3. `buildLocalClipSpecs` 将后端时间减去 `video_start_offset`，得到浏览器时间轴。
4. FFmpeg.wasm 通过 WORKERFS 挂载原视频，避免整文件读入 WASM 内存。
5. 逐段执行 `-ss start -i input -t duration -c copy -avoid_negative_ts make_zero`，无需重编码。
6. 成功片段写入内存，使用 `fflate.zipSync` 打包为 ZIP；至少一个片段成功才产出下载文件。
7. 失败片段记录原因并在界面提示，支持取消与清理挂载点。

### 🔌 进度与容错设计

| 机制 | 实现 |
|------|------|
| SSE 实时进度 | `GET /api/tasks/{id}/progress` 每秒从数据库读取并推送 |
| 轮询兜底 | SSE 断开后前端每 5 秒调用 `GET /api/tasks/{id}` |
| 排队位置 | `pending` 状态返回前面还有多少个更早创建的任务 |
| 浏览器通知 | 页面隐藏且任务完成 / 失败时发送 Notification |
| 启动恢复 | 服务启动时把 `downloading / transcribing / analyzing / clipping / uploading` 重置为 `pending` |
| 临时清理 | Pipeline `finally` 清理 `TEMP_DIR` 下的任务目录 |
| 删除清理 | 删除任务时清理 `storage/clips/{task_id}` 与 `storage` 内的源音频 |

---

## ⚙️ 部署指南

### 📦 环境要求

| 组件 | 版本要求 | 是否必需 | 说明 |
|------|----------|:--------:|------|
| Python | 3.11+ | ✅ | 后端运行时 |
| uv | 最新版 | ✅ | 安装依赖、运行 Alembic / Uvicorn |
| Node.js | 20+，推荐 22 LTS | ✅ | 前端构建与开发服务器 |
| npm | 10+ | ✅ | 前端依赖管理 |
| PostgreSQL | 16 | ✅ | 任务与切片数据 |
| Docker | 可选 | 推荐 | 仅用于快速启动 PostgreSQL |
| FFmpeg / ffprobe | 可选 | 按需 | Groq 长音频分片、历史任务时长回填时需要 |
| Agnes API Key | — | ✅ | LLM 分析、爆款标题、剪辑思路 |
| 火山引擎 API Key | — | 二选一 | `ASR_PROVIDER=volc` 时必需 |
| Groq API Key | — | 二选一 | `ASR_PROVIDER=groq` 时必需 |

### 1️⃣ 启动 PostgreSQL

```bash
docker compose up -d
# PostgreSQL → localhost:5432
# 数据库 ai_slice，用户 slice，密码 slice_dev
```

也可以使用已有 PostgreSQL，修改 `backend/.env` 中的 `DATABASE_URL` 即可。

### 2️⃣ 配置环境变量

```bash
cd backend
cp .env.example .env
```

关键配置：

```dotenv
# 数据库
DATABASE_URL=postgresql+asyncpg://slice:slice_dev@localhost:5432/ai_slice

# Agnes 大模型（必填）
AGNES_API_KEY=你的密钥
AGNES_BASE_URL=https://apihub.agnes-ai.com/v1
AGNES_MODEL=agnes-3.0-flash
AGNES_MAX_TOKENS=4096

# ASR：volc（默认）或 groq
ASR_PROVIDER=volc

# 火山引擎 ASR（volc 模式必填）
VOLC_API_KEY=你的密钥
VOLC_ASR_LANGUAGE=cmn-Hans-CN
VOLC_ASR_ENABLE_SPEAKER_INFO=true
VOLC_ASR_POLL_INTERVAL_SECONDS=3
VOLC_ASR_TIMEOUT_SECONDS=600

# Groq ASR（groq 模式必填）
GROQ_API_KEY=你的密钥
GROQ_ASR_MODEL=whisper-large-v3-turbo
GROQ_ASR_CHUNK_MINUTES=25

# 存储与并发
STORAGE_DIR=./storage
TEMP_DIR=/tmp/ai-slice
WORKER_CONCURRENCY=10

# 可选：服务端 FFmpeg 目录
FFMPEG_BIN_DIR=
```

### 3️⃣ 启动后端

```bash
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 8001
```

后端地址：

- API：`http://localhost:8001`
- Swagger：`http://localhost:8001/docs`
- 健康检查：`http://localhost:8001/api/health`

也可以使用仓库根目录 Makefile：

```bash
make sync         # 安装依赖
make dev          # 启动后端（8001）
make db-upgrade   # 数据库迁移
```

### 4️⃣ 启动前端

```bash
cd frontend
npm install
npm run dev
# http://localhost:5173
```

Vite 已配置：

- `/api` 代理到 `http://localhost:8001`
- `Cross-Origin-Opener-Policy: same-origin`
- `Cross-Origin-Embedder-Policy: require-corp`

> FFmpeg.wasm 依赖 `SharedArrayBuffer`，上述 COOP/COEP 响应头不可省略，否则音频提取和切片功能会失败。

### 5️⃣ Windows 一键启动

仓库根目录提供：

```bat
start_windows.bat
stop_windows.bat
```

`start_windows.bat` 会执行以下检查与操作：

1. 关闭旧的后端 / 前端进程并释放 `8001`、`5173` 端口；
2. 检查 `backend/.env`、`frontend/node_modules`、`uv`、`npm.cmd`；
3. 检查 PostgreSQL `127.0.0.1:5432` 是否可达；
4. 自动识别 `tools/ffmpeg/bin`、`ffmpeg/bin`、`backend/tools/ffmpeg/bin`；
5. 后台启动 FastAPI 与 Vite，日志写入 `logs/`；
6. 启动完成后打开 `http://127.0.0.1:5173`。

如需显示服务窗口：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start_windows.ps1 -ShowWindows
```

### 6️⃣ 生产部署建议

前端构建：

```bash
cd frontend
npm run build
# 产物在 frontend/dist
```

后端运行：

```bash
cd backend
uv sync --no-dev
uv run alembic upgrade head
uv run uvicorn app.main:app --host 0.0.0.0 --port 8001 --workers 1
```

> ⚠️ **建议 `--workers 1`**：`task_runner` 的领取锁是 `asyncio.Lock`，只在单进程内有效。多 worker / 多实例会各自启动协程池，跨进程领取同一 `pending` 任务存在竞态风险。若必须横向扩展，请改用数据库行锁或外部分布式任务队列。

Nginx 反向代理示例：

```nginx
server {
    listen 80;
    server_name your-domain.com;

    root /var/www/ai-slice;
    index index.html;

    # FFmpeg.wasm 必需
    add_header Cross-Origin-Opener-Policy same-origin always;
    add_header Cross-Origin-Embedder-Policy require-corp always;

    location / {
        try_files $uri $uri/ /index.html;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:8001;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;

        # SSE 需要关闭缓冲并延长读超时
        proxy_buffering off;
        proxy_read_timeout 3600s;

        # 音频上传大小限制
        client_max_body_size 1g;
    }
}
```

生产环境还需要：

| 项目 | 建议 |
|------|------|
| 持久化 | `STORAGE_DIR`、`TEMP_DIR` 挂载持久化卷 |
| 数据库 | 使用托管 PostgreSQL 或独立实例，定期备份 |
| CORS | 将 `allow_origins=["*"]` 收紧为实际前端域名 |
| 鉴权 | 在网关或应用层增加登录 / Token / 配额 |
| 限流 | 对上传、创建任务、LLM 接口做速率限制 |
| HTTPS | FFmpeg.wasm 与 Notification 均建议在 HTTPS 下使用 |
| 静态资源 | 若使用 `/ffmpeg` fallback，需在构建时准备 `ffmpeg-core.js` 与 `ffmpeg-core.wasm` |

### 7️⃣ 常见问题

| 现象 | 排查方向 |
|------|----------|
| 页面提示 `SharedArrayBuffer` 不可用 | 检查 COOP / COEP 响应头，开发环境确认使用 Vite 启动 |
| FFmpeg 引擎加载失败 | 检查 `@ffmpeg/core` 资源是否可访问，或准备 `public/ffmpeg` fallback |
| 任务一直 `pending` | 确认后端已启动、数据库可连、`WORKER_CONCURRENCY > 0`、查看 `queue_position` |
| 转录失败 | 检查 `VOLC_API_KEY` / `GROQ_API_KEY`、额度、音频是否为空、网络是否可达 |
| LLM 返回空或 JSON 截断 | 检查 `AGNES_API_KEY`、限流；适当调大 `AGNES_MAX_TOKENS` |
| 切片时间不准确 | 确认选择的是本任务原视频；检查 `video_start_offset` 是否为 OBS 分段录制产生 |
| Windows 启动失败 | 检查 `backend/.env`、`frontend/node_modules`、PostgreSQL 5432、`uv` 是否在 PATH |
| 上传大文件失败 | 检查 Nginx `client_max_body_size`、网络稳定性；当前未实现断点续传 |

---

## 📦 API 接口

### 🌐 接口总表

| 方法 | 路径 | 说明 | 请求 / 响应要点 |
|------|------|------|-----------------|
| `POST` | `/api/upload/audio` | 上传浏览器端提取的音频 | `multipart/form-data`，支持 MP3 / WAV / M4A / OGG；返回 `audio_path`、`original_filename`、`size_bytes` |
| `POST` | `/api/upload/video` | 上传完整视频（历史兼容） | `multipart/form-data`，流式写入；返回 `video_path`、`video_filename`、`size_bytes` |
| `POST` | `/api/tasks` | 创建切片任务 | JSON：`video_path`、`video_filename`、`video_start_offset`、`video_duration`、`scene_mode`；返回任务详情 |
| `GET` | `/api/tasks` | 获取任务列表 | 返回 `TaskListItem[]`，按创建时间倒序 |
| `GET` | `/api/tasks/{task_id}` | 获取任务详情 | 返回任务及 `clips`；为有 `file_key` 的切片填充 `download_url` |
| `PATCH` | `/api/tasks/{task_id}/rename` | 重命名任务 | JSON：`video_filename`；返回更新后的任务 |
| `POST` | `/api/tasks/{task_id}/retry` | 重试任务 | 仅允许 `pending / failed / done`；清空旧切片并重置为 `pending` |
| `DELETE` | `/api/tasks/{task_id}` | 删除任务 | 删除任务及关联切片，清理本地存储；返回 `message`、`id` |
| `GET` | `/api/tasks/{task_id}/progress` | SSE 实时进度 | `text/event-stream`；每秒推送 `progress`、`message`、`status`、`queue_position` |
| `GET` | `/api/tasks/{task_id}/clips` | 获取切片列表 | 返回 `ClipResponse[]`，按 `clip_index` 排序 |
| `GET` | `/api/clips/{clip_id}/download` | 下载切片文件 | 仅当 `file_key` 存在且文件存在时可用；当前纯前端模式下通常不可用 |
| `POST` | `/api/clips/{clip_id}/viral-titles` | 生成爆款标题 | 返回 `clip_id`、`viral_titles[]`；覆盖旧结果 |
| `POST` | `/api/clips/{clip_id}/editing-guide` | 生成剪辑思路 | 返回 `clip_id`、`editing_guide` 对象；覆盖旧结果 |
| `GET` | `/api/health` | 健康检查 | 返回 `{"status":"ok","service":"ai-slice","storage":"local"}` |
| `GET` | `/docs` | Swagger 文档 | FastAPI 自动生成 |

### 📝 创建任务示例

```http
POST /api/tasks
Content-Type: application/json
```

```json
{
  "video_path": "./storage/uploads/1712345678901_demo.mp3",
  "video_filename": "demo.mp4",
  "video_start_offset": 0,
  "video_duration": 7200,
  "scene_mode": "livestream"
}
```

响应要点：

```json
{
  "id": "uuid",
  "status": "pending",
  "video_filename": "demo.mp4",
  "video_duration": 7200,
  "scene_mode": "livestream",
  "video_start_offset": 0,
  "progress": 0,
  "progress_message": "等待处理",
  "error_message": null,
  "created_at": "2026-01-01T00:00:00",
  "updated_at": "2026-01-01T00:00:00",
  "clips": []
}
```

### 📡 SSE 事件示例

```text
data: {"progress": 0, "message": "等待处理", "status": "pending", "queue_position": 2}

data: {"progress": 15, "message": "音频已就绪 (28.6 MB)，开始转录", "status": "transcribing", "queue_position": null}

data: {"progress": 60, "message": "转录完成，共 128 段", "status": "analyzing", "queue_position": null}

data: {"progress": 100, "message": "分析完成！识别到 8 个精彩片段", "status": "done", "queue_position": null}
```

> `queue_position` 仅在 `pending` 状态有值：`0` 表示下一个被领取，`null` 表示任务已开始或不需要排队信息。任务进入 `done` / `failed` 后 SSE 连接结束。

### 🧾 错误响应

| 状态码 | 典型场景 |
|:------:|----------|
| `400` | 文件名为空、音频格式不支持、任务状态不允许重试 |
| `404` | 任务不存在、切片不存在、切片文件尚未生成 |
| `500` | 文件写入失败、ASR / LLM 调用异常、Pipeline 处理失败 |

FastAPI 统一返回：

```json
{ "detail": "错误描述" }
```

---

## 🗃️ 数据模型

### `tasks` 表

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | UUID | 主键 |
| `status` | String(20) | 任务状态 |
| `scene_mode` | String(30) | `livestream / interview / lecture` |
| `video_filename` | String(500) | 原视频文件名 / 用户可重命名 |
| `source_path` | String(500) | 当前存音频文件路径（原 `video_oss_key`） |
| `video_duration` | Float / null | 原视频时长（秒） |
| `video_start_offset` | Float | 视频 PTS 偏移（OBS 分段录制） |
| `progress` | Integer | 0–100 |
| `progress_message` | String(200) | 当前进度文案 |
| `transcript_json` | JSON / null | ASR 转录结果 |
| `error_message` | Text / null | 失败原因 |
| `created_at` / `updated_at` | DateTime | 创建 / 更新时间 |

### `clips` 表

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | UUID | 主键 |
| `task_id` | UUID | 外键，关联 `tasks.id` |
| `clip_index` | Integer | 切片序号 |
| `title` | String(200) | AI 生成标题 |
| `summary` | Text | 内容摘要 |
| `clip_type` | String(50) | 内容分类 |
| `start_time` / `end_time` | Float | 起止秒数 |
| `duration` | Float | 时长 |
| `virality_score` | Integer | 爆款指数 1–10 |
| `suggested_caption` | Text | 推荐发布文案 |
| `file_key` | String(500) / null | 历史切片文件路径；纯前端模式为 `null` |
| `viral_titles` | JSON / null | 5 个爆款标题 |
| `editing_guide` | JSON / null | 结构化剪辑思路 |
| `created_at` | DateTime | 创建时间 |

---

## 🧪 测试

| 范围 | 位置 | 运行方式 | 覆盖内容 |
|------|------|----------|----------|
| 后端 | `backend/tests/` | `cd backend && uv run pytest` | 导出路由、火山 / Groq 转录器、任务时长、任务生命周期、进度写入、转录器选择 |
| 前端 | `frontend/tests/` | 待接入测试运行器 | 时间格式化、FFmpeg 运行时、本切片导出、任务 API、轮询、上传流程、视频匹配 |

> 当前 `frontend/package.json` 尚未配置 `test` 脚本，也未引入 Vitest。前端测试文件已存在，但需要补充测试运行器后才能纳入 CI。

---

## ⚠️ 已知限制与风险

| 类别 | 现状 | 影响 | 建议 |
|------|------|------|------|
| **任务调度** | 单进程 asyncio 协程池 + 进程内 `asyncio.Lock` | 多 worker / 多实例可能重复领取同一任务 | 改用 Redis / Arq / Celery，或使用 `SELECT ... FOR UPDATE SKIP LOCKED`；生产先保持 `--workers 1` |
| **安全** | CORS `*`、无登录鉴权、上传仅校验扩展名 | 公网暴露时存在滥用与恶意文件风险 | 网关鉴权、限流、大小限制、文件类型深度校验、病毒扫描 |
| **前端性能** | FFmpeg.wasm 单线程运行 | 长视频提取和切片速度约为原生 FFmpeg 的 1/6–1/10 | 多线程 WASM / WebCodecs；或提供可选服务端切片 |
| **浏览器兼容** | 依赖 `SharedArrayBuffer` | 缺少 COOP/COEP 时核心功能不可用 | 部署层强制响应头，页面增加能力检测提示 |
| **状态语义** | `clipping` / `uploading` 为历史状态，`ProgressBar` 仍显示“生成切片 / 云端同步” | UI 文案与纯前端架构不完全一致 | 精简状态机，更新进度步骤文案 |
| **视频上传接口** | `/api/upload/video` 保留，但 Pipeline 不消费视频 | 容易被误解为服务端也会切视频 | 标记为兼容接口或移除 |
| **切片下载接口** | `/api/clips/{id}/download` 依赖 `file_key`，纯前端模式下为 `null` | 当前主链路不可用，仅兼容历史数据 | 明确文档说明或改为前端产物下载 |
| **LLM 稳定性** | JSON 正则兜底、`AGNES_MAX_TOKENS=4096` | 长切片清单可能被截断或解析失败 | 使用 JSON Schema / Function Calling，调大 token，批次并发 |
| **上传可靠性** | 无分片、无断点续传 | 大音频或弱网失败后需重传 | 分片上传、幂等重试、上传会话 |
| **切片精度** | 浏览器端使用 `-c copy` 流拷贝 | 依赖关键帧，可能出现首帧黑屏或时间偏差 | 需要精确时改为重编码，或在 UI 提示精度差异 |
| **测试与 CI** | 后端测试覆盖工具层，前端测试未接入运行器 | 回归保障不足 | 接入 Vitest、API 集成测试、GitHub Actions |
| **可观测性** | 使用标准 logging，无指标 / 链路追踪 | 线上排障依赖日志 | 接入结构化日志、Prometheus、OpenTelemetry |

---

## 💡 总结与展望

### ✅ 项目评价

AI Slice 的核心设计取舍非常清晰：**把重媒体处理下沉到浏览器，把服务端做成轻量 AI 编排层**。这让项目在带宽、隐私、部署成本上都有明显优势，同时保留了完整的任务生命周期、实时进度、场景化 Prompt 和二次创作能力，已经具备一个可用的直播切片工作流雏形。

从工程完成度看，以下部分是**真实落地**的：

- 浏览器端 WORKERFS 音频提取与 FFmpeg.wasm 批量切片；
- 火山引擎本地上传式 ASR 与 Groq 备选；
- 多场景 LLM 分析、分批重试、时间对齐、去重排序；
- `tasks` / `clips` 持久化、SSE 进度、轮询兜底、失败重试；
- 爆款标题与剪辑思路的按需生成。

以下部分属于**兼容、预留或已迁移**，不应在对外介绍中夸大为当前主能力：

- `/api/upload/video` 仅接收文件，当前 Pipeline 不处理视频本体；
- `clipping` / `uploading` 是历史状态语义；
- `/api/clips/{id}/download` 依赖历史 `file_key`；
- `export.py` 当前为空路由占位。

### 🚀 演进路线

| 阶段 | 方向 | 价值 |
|------|------|------|
| **短期** | 精简任务状态机与进度文案；前端接入 Vitest；补充 API 集成测试 | 降低理解成本，提升回归保障 |
| **短期** | 增加上传大小 / 类型校验、登录鉴权、限流 | 满足公网部署的最低安全要求 |
| **中期** | 用 Redis + Arq / Celery 替换进程内 Runner | 支持分布式、重试、死信、优先级与横向扩展 |
| **中期** | LLM 批次并发 + JSON Schema / Function Calling + 流式输出 | 缩短分析耗时，降低 JSON 截断风险 |
| **中期** | WebCodecs 或多线程 FFmpeg.wasm 替代单线程提取 | 显著提升长视频处理速度 |
| **长期** | 对象存储 + CDN + 分片断点续传 | 支持团队协作与大规模素材管理 |
| **长期** | 导出剪映草稿 / EDL / OTIO，增加人工审核与切片预览 | 从“时间点清单”升级为完整剪辑生产流水线 |
| **长期** | 多租户、配额、审计、任务可观测性 | 支撑商业化与团队运营 |

### 🎯 适用场景

| 场景 | 适配度 | 说明 |
|------|:------:|------|
| 直播回放二次剪辑 | ⭐⭐⭐⭐⭐ | 核心场景，高能片段识别 + 一键切片 |
| 面试录像整理 | ⭐⭐⭐⭐ | 按问答回合切分，适合复盘与题库沉淀 |
| 课程 / 讲座知识点拆分 | ⭐⭐⭐⭐ | 按知识点切分，适合课程平台 |
| 团队素材批量处理 | ⭐⭐⭐ | 当前无鉴权与多租户，需补齐权限与队列 |
| 超大团队 / 高并发生产 | ⭐⭐ | 需要分布式任务队列与存储改造 |

---

## 📄 相关文档

| 文档 | 说明 |
|------|------|
| `项目启动文档.md` | 本地启动步骤 |
| `项目架构分析报告.md` | 架构与模块分析 |
| `项目架构解读.md` | 代码结构解读 |
| `前后端交互逻辑.md` | 前后端交互说明 |
| `端到端数据流转.md` | 数据流转细节 |
| `docs/阶段A-浏览器端抽音频原理.md` | 浏览器端音频提取原理 |
| `docs/阶段B-上传MP3到服务器原理.md` | 音频上传原理 |
| `docs/阶段C-创建任务原理.md` | 任务创建原理 |
| `docs/阶段D-进度订阅SSE原理.md` | SSE 进度原理 |
| `docs/阶段E-MP3到Clips数据流详解.md` | Pipeline 数据流 |
| `docs/阶段F-纯前端FFmpeg架构方案.md` | 纯前端 FFmpeg 架构说明 |

---

## 📜 License

MIT
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """应用配置，从环境变量或 .env 文件加载"""

    # Database
    database_url: str = "postgresql+asyncpg://slice:slice_dev@localhost:5432/ai_slice"

    # Agnes 大模型（Agnes API Hub，OpenAI 兼容接口）
    # 说明：原「豆包大模型 / 火山方舟 ARK」配置已整体迁移为 Agnes
    agnes_api_key: str = ""
    agnes_base_url: str = "https://apihub.agnes-ai.com/v1"
    agnes_model: str = "agnes-3.0-flash"
    # 单次生成的最大 token 数。flash 模型默认上限偏小，
    # 不显式指定会导致长 JSON（切片清单 / 剪辑思路）被截断
    agnes_max_tokens: int = 4096

    # ASR 提供方：volc（火山引擎，默认）/ groq
    asr_provider: str = "volc"

    # 火山引擎 ASR（MediaKit asr-subtitles，本地上传模式）
    volc_api_key: str = ""
    volc_asr_url: str = "https://mediakit.cn-beijing.volces.com/api/v1/tools/asr-subtitles"
    volc_upload_url_request_url: str = "https://mediakit.cn-beijing.volces.com/api/v1/tools-sync/request-media-upload-url"
    # 异步任务查询接口（官方固定为 /api/v1/tasks/{task_id}，与提交地址不同）
    volc_task_query_url: str = "https://mediakit.cn-beijing.volces.com/api/v1/tasks"
    volc_asr_language: str = "cmn-Hans-CN"
    volc_asr_enable_speaker_info: bool = True
    volc_asr_poll_interval_seconds: float = 3.0
    volc_asr_timeout_seconds: float = 600.0

    # Groq ASR（备选）
    groq_api_key: str = ""
    groq_asr_model: str = "whisper-large-v3-turbo"
    groq_asr_chunk_minutes: int = 25

    # 本地文件存储
    storage_dir: str = "./storage"

    # Pipeline
    temp_dir: str = "/tmp/ai-slice"

    # 服务端 FFmpeg 路径（可选，仅历史任务的时长补救需要）
    # 纯前端 FFmpeg 架构下，服务端不再切视频，留空即可
    ffmpeg_bin_dir: str = ""

    # Worker 后台协程池大小：同一时刻最多并行处理的任务数
    # 纯前端 FFmpeg 架构下服务端只做 ASR + LLM（纯网络 I/O），无 CPU 抢核
    # 真正瓶颈是 ASR / LLM 的 RPM 限制，可放心调高
    worker_concurrency: int = 10

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()

"""Agnes 大模型客户端工厂（OpenAI 兼容接口）

所有需要调用 LLM 的 Service 统一从这里获取 client / model，
避免 base_url、api_key、model 在多个文件里重复散落。

接入示例（官方）：
    client = OpenAI(base_url="https://apihub.agnes-ai.com/v1", api_key="你的AgnesAPIKey")
    resp = client.chat.completions.create(model="agnes-3.0-flash", messages=[...])
"""

import logging
from functools import lru_cache

from openai import AsyncOpenAI

from app.config import settings

logger = logging.getLogger(__name__)

# 兜底占位：openai SDK 在 api_key 为 None 时直接抛错，
# 用空字符串 + 显式告警，让调用方拿到的是 401 而不是初始化异常
_PLACEHOLDER_KEY = "not-configured"


@lru_cache(maxsize=1)
def get_llm_client() -> AsyncOpenAI:
    """获取共享的 Agnes LLM 异步客户端（进程内单例，复用连接池）"""
    api_key = settings.agnes_api_key.strip()
    if not api_key:
        logger.warning(
            "AGNES_API_KEY 未配置，LLM 调用将返回鉴权失败。"
            "请在 backend/.env 中设置 AGNES_API_KEY。"
        )
        api_key = _PLACEHOLDER_KEY

    logger.info(
        f"LLM client ready: base_url={settings.agnes_base_url}, "
        f"model={settings.agnes_model}"
    )
    return AsyncOpenAI(
        api_key=api_key,
        base_url=settings.agnes_base_url,
    )


def get_llm_model() -> str:
    """当前使用的模型名"""
    return settings.agnes_model


def llm_provider_label() -> str:
    """用于日志 / 报错文案的模型提供方名称"""
    return f"Agnes 大模型（{settings.agnes_model}）"

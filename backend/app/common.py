"""项目中跨模块复用的通用工具函数与常量。"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# LLM 调用工具
# ---------------------------------------------------------------------------

def build_chat_llm():
    """创建通用 ChatOpenAI 实例。如果 API Key 未配置则返回 None。"""
    from app.config import (
        LLM_API_KEY,
        LLM_BASE_URL,
        LLM_MAX_RETRIES,
        LLM_MODEL,
        LLM_TIMEOUT_SECONDS,
    )

    if not LLM_API_KEY:
        return None
    if not LLM_MODEL:
        return None

    try:
        from langchain_openai import ChatOpenAI
    except ImportError:
        return None

    return ChatOpenAI(
        model=LLM_MODEL,
        temperature=0.3,
        api_key=LLM_API_KEY,
        base_url=LLM_BASE_URL or None,
        timeout=LLM_TIMEOUT_SECONDS,
        max_retries=LLM_MAX_RETRIES,
    )


def extract_token_usage(response) -> dict[str, int]:
    """从 LangChain AIMessage 中提取 token 使用量。"""
    usage = {"prompt_tokens": 0, "completion_tokens": 0}
    metadata = getattr(response, "response_metadata", None) or {}
    token_usage = metadata.get("token_usage", {})
    if token_usage:
        usage["prompt_tokens"] = token_usage.get("prompt_tokens", 0)
        usage["completion_tokens"] = token_usage.get("completion_tokens", 0)
    return usage


# ---------------------------------------------------------------------------
# 缓存 / 文本处理工具
# ---------------------------------------------------------------------------

def normalize_cache_text(text: str) -> str:
    """标准化缓存 key 中的文本，去空格并转小写。"""
    return text.strip().lower()


# ---------------------------------------------------------------------------
# 关键词过滤工具
# ---------------------------------------------------------------------------

TECHNICAL_KEYWORDS = (
    "LLM",
    "RAG",
    "LangChain",
    "Chroma",
    "演示",
    "测试",
    "规则",
    "模型",
    "源码",
    "trip_service",
)


def filter_technical_keywords(items: list[str]) -> list[str]:
    """过滤掉包含内部实现关键词的条目，只保留用户可见内容。"""
    cleaned: list[str] = []
    for item in items:
        normalized = item.strip()
        if not normalized:
            continue
        if any(keyword in normalized for keyword in TECHNICAL_KEYWORDS):
            continue
        if normalized not in cleaned:
            cleaned.append(normalized)
    return cleaned

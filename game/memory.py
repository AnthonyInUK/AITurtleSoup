"""
跨 session 记忆层 — 基于 Mem0
- LLM：DeepSeek（事实提取）
- Embedder：Ollama nomic-embed-text（向量化）
- Vector store：chromadb 本地持久化
"""

import os
import asyncio
from functools import lru_cache
from dotenv import load_dotenv

load_dotenv(override=True)

DB_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "data", "memories")
)
os.makedirs(DB_PATH, exist_ok=True)

MEM0_CONFIG = {
    "llm": {
        "provider": "openai",
        "config": {
            "model": "deepseek-chat",
            "openai_base_url": "https://api.deepseek.com/v1",
            "api_key": os.getenv("DEEPSEEK_API_KEY", ""),
            "temperature": 0,
            "max_tokens": 500,
        },
    },
    "embedder": {
        "provider": "ollama",
        "config": {
            "model": "nomic-embed-text",
            "ollama_base_url": "http://localhost:11434",
        },
    },
    "vector_store": {
        "provider": "chroma",
        "config": {
            "collection_name": "ai_social_memories",
            "path": DB_PATH,
        },
    },
}


@lru_cache(maxsize=1)
def _get_mem():
    from mem0 import Memory
    return Memory.from_config(MEM0_CONFIG)


# ── 公开 API（和旧版签名兼容）────────────────────────────────────────────────


async def save_memory(
    user_id: str,
    user_msg: str,
    assistant_msg: str,
    mode: str,
    ai_client=None,          # 保留签名兼容，Mem0 自己管 LLM
):
    """
    游戏结束后异步保存对话记忆。
    Mem0 自动从对话中提取值得长期记住的用户事实。
    """
    def _add():
        mem = _get_mem()
        mem.add(
            [
                {"role": "user", "content": user_msg},
                {"role": "assistant", "content": assistant_msg},
            ],
            user_id=user_id,
            metadata={"mode": mode},
        )

    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, _add)


def recall_memories(user_id: str, query: str, top_k: int = 4) -> str:
    """
    对话前召回与当前话题相关的记忆，返回格式化字符串注入 prompt。
    没有记忆时返回空字符串。
    """
    try:
        mem = _get_mem()
        results = mem.search(query, user_id=user_id, limit=top_k)
        memories = results.get("results", []) if isinstance(results, dict) else results
        docs = [r.get("memory", r) if isinstance(r, dict) else str(r) for r in memories]
        return "\n".join(f"- {d}" for d in docs if d)
    except Exception:
        return ""


def get_all_memories(user_id: str) -> list[str]:
    """调试用：列出某用户的所有记忆。"""
    try:
        mem = _get_mem()
        results = mem.get_all(user_id=user_id)
        memories = results.get("results", []) if isinstance(results, dict) else results
        return [r.get("memory", str(r)) for r in memories]
    except Exception:
        return []

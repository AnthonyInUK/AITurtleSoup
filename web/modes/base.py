"""
BaseMode — 所有游戏模式的抽象基类。

添加新模式只需：
  1. 继承 BaseMode，实现下面三个方法
  2. 在 web/modes/__init__.py 的 REGISTRY 里注册
"""

from abc import ABC, abstractmethod
from openai import AsyncOpenAI
import os
import math
import httpx

MODEL = os.getenv("LLM_MODEL", "qwen2.5:7b")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
DEDUP_THRESHOLD = float(os.getenv("DEDUP_THRESHOLD", "0.88"))

def get_ai() -> AsyncOpenAI:
    return AsyncOpenAI(
        api_key=os.getenv("DEEPSEEK_API_KEY", "ollama"),
        base_url=os.getenv("LLM_BASE_URL", "http://localhost:11434/v1"),
    )


async def _embed(text: str) -> list[float] | None:
    """向 Ollama 请求 embedding 向量，失败返回 None。"""
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            r = await client.post(
                f"{OLLAMA_URL}/api/embeddings",
                json={"model": EMBED_MODEL, "prompt": text},
            )
            return r.json()["embedding"]
    except Exception:
        return None


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    return dot / (na * nb) if na and nb else 0.0


async def too_similar(text: str, past: list[str]) -> bool:
    """若 text 与 past 中任意一条余弦相似度 > DEDUP_THRESHOLD，返回 True。
    embedding 失败时放行（fail-open），不影响正常出题。"""
    if not text or not past:
        return False
    vec = await _embed(text)
    if vec is None:
        return False
    for p in past:
        pv = await _embed(p)
        if pv and _cosine(vec, pv) > DEDUP_THRESHOLD:
            return True
    return False


class BaseMode(ABC):
    # 子类必须声明这三个类属性
    key: str        # 模式唯一标识，如 "casual"
    name: str       # 显示名称，如 "道德积分"
    rounds: int     # 总轮数
    desc: str       # 一句话描述

    @abstractmethod
    async def gen_first_round(self) -> dict:
        """生成第 1 轮数据（无上下文）。"""

    @abstractmethod
    async def gen_next_round(self, prev: dict, p1_name: str, p2_name: str) -> dict:
        """根据上一轮结果生成下一轮数据。"""

    @abstractmethod
    async def process_round(self, round_data: dict, p1_name: str, p2_name: str) -> dict:
        """结算当前轮，填写 result/verdict/reaction 等字段，返回更新后的 round_data。"""

    # ── 钩子（可选覆盖）──────────────────────────────────────────────────────

    def init_extra_state(self) -> dict:
        """初始化游戏状态时附加的额外字段（如卧底需要的 words/imposter_role）。"""
        return {}

    def update_scores(self, scores: dict, round_data: dict) -> dict:
        """根据本轮结果更新分数，返回新 scores dict。默认不变。"""
        return scores

    async def gen_ai_move(self, game_state: dict, ai_role: str) -> str:
        """生成 AI 玩家的动作（选项字母或文本）。子类按需覆盖。"""
        import random
        return random.choice(["A", "B"])

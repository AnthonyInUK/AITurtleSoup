import json
import os
from dotenv import load_dotenv
from .ai_config import ai_model, make_client
from .prompts import GENERATE_SOUP_SYSTEM, GENERATE_SOUP_EXAMPLES, make_judge_system
from .mock import MOCK_SOUP, mock_judge, use_mock

load_dotenv(override=True)

client = make_client()


async def generate_soup() -> dict:
    """
    生成一道海龟汤题目。
    返回: {"tang_mian": str, "tang_di": str, "core_insight": str}
    """
    if use_mock():
        return dict(MOCK_SOUP)

    messages = [{"role": "system", "content": GENERATE_SOUP_SYSTEM}]
    for ex in GENERATE_SOUP_EXAMPLES:
        messages.append({"role": "user", "content": "出一道海龟汤题目"})
        messages.append({"role": "assistant", "content": json.dumps(ex, ensure_ascii=False)})
    messages.append({"role": "user", "content": "出一道海龟汤题目"})

    resp = await client.chat.completions.create(
        model=ai_model(),
        messages=messages,
        max_tokens=450,
        temperature=1.1,
        response_format={"type": "json_object"},
    )
    result = json.loads(resp.choices[0].message.content)
    result.setdefault("core_insight", "")
    return result


async def judge_question(
    tang_di: str,
    content: str,
    core_insight: str = "",
    trigger_available: bool = False,
    consecutive_irrelevant: int = 0,
) -> str:
    """
    主持人判断玩家的问题或猜测。

    trigger_available=True 且 core_insight 存在时，开启关键线索触发机制。
    触发后调用方需自行将 trigger_available 设为 False，防止本局再次触发。

    返回: "是"/"否"/"不相关"/"接近了！"/"✅ 猜对了！"/"✅ 触发关键线索！猜对了！"/"❌ 还差一点。"
    """
    if use_mock():
        return mock_judge(content)

    resp = await client.chat.completions.create(
        model=ai_model(),
        messages=[
            {"role": "system", "content": make_judge_system(
                tang_di, core_insight, trigger_available, consecutive_irrelevant
            )},
            {"role": "user", "content": content},
        ],
        max_tokens=40,
        temperature=0.1,
    )
    return resp.choices[0].message.content.strip()

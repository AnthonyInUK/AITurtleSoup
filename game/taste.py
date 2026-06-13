"""
品味提取器
从每局游戏的对话中提取用户的品味画像标签，用于匹配气质相近的玩家。

画像维度：
- topic_interests : 话题偏好（亲密关系 / 家庭责任 / 职场伦理 / 知情权 / 规则与例外 / 不可逆后果）
- thinking_style  : 思维方式（情感驱动 / 原则导向 / 后果分析 / 直觉优先）
- expression      : 表达风格（直接对抗 / 追问深挖 / 分享经历 / 抽象分析）
- depth           : 思考深度（浅层 / 深度）
"""

import json
from game.ai_config import ai_model, make_client

client = make_client()

TOPIC_OPTIONS     = ["亲密关系", "家庭责任", "职场伦理", "知情权", "规则与例外", "不可逆后果"]
THINKING_OPTIONS  = ["情感驱动", "原则导向", "后果分析", "直觉优先"]
EXPRESSION_OPTIONS = ["直接对抗", "追问深挖", "分享经历", "抽象分析"]
DEPTH_OPTIONS     = ["浅层", "深度"]


async def extract_taste(
    topic: str,
    user_answers: list[str],   # 用户在这局说过的所有话
) -> dict:
    """
    从一局游戏提取品味标签。
    返回：
    {
        "topic_interests": ["亲密关系", "知情权"],
        "thinking_style":  "后果分析",
        "expression":      "直接对抗",
        "depth":           "深度"
    }
    """
    answers_text = "\n".join(f"- {a}" for a in user_answers if a.strip())

    resp = await client.chat.completions.create(
        model=ai_model(),
        messages=[{
            "role": "system",
            "content": f"""根据用户在这道题上的回答，判断用户的品味画像。

话题类型选项（可多选）：{TOPIC_OPTIONS}
思维方式选项（选一个最主要的）：{THINKING_OPTIONS}
表达风格选项（选一个最主要的）：{EXPRESSION_OPTIONS}
思考深度选项（选一个）：{DEPTH_OPTIONS}

判断标准：
- topic_interests：这道题涉及哪些主题，且用户表现出了真实兴趣（不是随口说的）
- thinking_style：用户主要靠什么逻辑来支撑自己的立场
- expression：用户怎么参与讨论
- depth：答案是否有实质内容、有自己的判断

输出JSON：
{{"topic_interests": [...], "thinking_style": "...", "expression": "...", "depth": "..."}}"""
        }, {
            "role": "user",
            "content": f"题目：{topic}\n\n用户的回答：\n{answers_text}"
        }],
        max_tokens=120,
        temperature=0,
        response_format={"type": "json_object"},
    )
    try:
        data = json.loads(resp.choices[0].message.content)
        # 校验字段合法性
        interests = [t for t in data.get("topic_interests", []) if t in TOPIC_OPTIONS]
        style     = data.get("thinking_style", "") if data.get("thinking_style") in THINKING_OPTIONS else THINKING_OPTIONS[0]
        expr      = data.get("expression", "") if data.get("expression") in EXPRESSION_OPTIONS else EXPRESSION_OPTIONS[0]
        depth     = data.get("depth", "深度") if data.get("depth") in DEPTH_OPTIONS else "深度"
        return {
            "topic_interests": interests or [TOPIC_OPTIONS[0]],
            "thinking_style":  style,
            "expression":      expr,
            "depth":           depth,
        }
    except Exception:
        return {
            "topic_interests": [],
            "thinking_style":  "",
            "expression":      "",
            "depth":           "深度",
        }


def taste_score(profile_a: dict, profile_b: dict) -> int:
    """
    计算两个品味画像的相似度分数（越高越相近）。
    topic_interests 重叠每个 +3
    thinking_style 相同 +2
    expression 相同 +1
    depth 相同 +1
    """
    score = 0
    a_topics = set(profile_a.get("topic_interests", []))
    b_topics = set(profile_b.get("topic_interests", []))
    score += len(a_topics & b_topics) * 3
    if profile_a.get("thinking_style") == profile_b.get("thinking_style"):
        score += 2
    if profile_a.get("expression") == profile_b.get("expression"):
        score += 1
    if profile_a.get("depth") == profile_b.get("depth"):
        score += 1
    return score

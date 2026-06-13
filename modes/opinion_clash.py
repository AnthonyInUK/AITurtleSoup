"""
观点碰撞模式：AI出两难问题，你和搭档各说立场，再讨论。
"""

import os
import json
from dotenv import load_dotenv
from game.ai_config import ai_model, make_client
from .characters import PartnerConfig, select_partner
from game.mock import MOCK_HOST_PROBES, MOCK_HOST_SUMMARY, use_mock

load_dotenv(override=True)

client = make_client()

# ── 题库（每次随机选一道，AI也可以即时生成）──────

TOPIC_BANK = [
    {
        "question": "你发现好朋友在和别人暧昧，但Ta有对象。你会告诉Ta对象吗？",
        "tags": ["亲密关系", "背叛", "知情权"]
    },
    {
        "question": "公司要裁员，你能保住位置。你偶然知道了谁会被裁，要不要提前告诉那个人？",
        "tags": ["责任", "信息", "规则与人情"]
    },
    {
        "question": "你父母有一方出轨，你知道了。你告诉另一方吗？",
        "tags": ["家庭", "知情权", "不可逆"]
    },
    {
        "question": "你的朋友酒后驾车，你劝了但Ta不听。你要不要报警？",
        "tags": ["责任", "后果", "规则与人情"]
    },
    {
        "question": "你能通过一个小小的谎言让一个绝症病人过得更开心。你说谎吗？",
        "tags": ["道德选择", "后果", "信息"]
    },
    {
        "question": "你知道好友的伴侣曾经有过犯罪记录，但已经改过自新。你告诉好友吗？",
        "tags": ["亲密关系", "知情权", "不可逆"]
    },
]


async def generate_topic() -> dict:
    """从题库随机选一道，或让AI即时生成一道新题。"""
    import random
    if use_mock():
        return random.choice(TOPIC_BANK)

    # 70%概率用题库，30%概率AI生成新题
    if random.random() < 0.7:
        return random.choice(TOPIC_BANK)

    resp = await client.chat.completions.create(
        model=ai_model(),
        messages=[{
            "role": "system",
            "content": """生成一道道德两难题，用于两个人的观点碰撞讨论。

要求：
- 具体的真实情境，不要抽象哲学题
- 没有明显的"正确答案"
- 会让不同价值观的人产生真实分歧
- 不超过50字

输出JSON：{"question": "题目", "tags": ["标签1", "标签2"]}"""
        }],
        max_tokens=100,
        temperature=1.0,
        response_format={"type": "json_object"},
    )
    try:
        return json.loads(resp.choices[0].message.content)
    except Exception:
        import random
        return random.choice(TOPIC_BANK)


async def get_host_three_way_summary(
    question: str,
    human_answer: str,
    partner1_name: str, partner1_answer: str,
    partner2_name: str, partner2_answer: str,
) -> str:
    """三人观点碰撞的总结：点出三方各自的核心分歧轴。"""
    if use_mock():
        return MOCK_HOST_SUMMARY

    resp = await client.chat.completions.create(
        model=ai_model(),
        messages=[{
            "role": "system",
            "content": """你是观点碰撞游戏的主持人。
三个人各说了立场，你的任务是用2句话说清楚：
1. 这三方的核心分歧是什么（不是谁说了什么，是分歧本身）
2. 最有意思的冲突点在哪
不要评判谁对，不要说"非常好/很有深度"，说话要精准有点意思。"""
        }, {
            "role": "user",
            "content": f"""题目：{question}

人类玩家：{human_answer}
{partner1_name}：{partner1_answer}
{partner2_name}：{partner2_answer}

三方的核心分歧："""
        }],
        max_tokens=120,
        temperature=0.7,
    )
    return resp.choices[0].message.content.strip()


async def get_host_summary(question: str, human_answer: str, partner_name: str, partner_answer: str) -> str:
    """AI主持人总结双方分歧。"""
    if use_mock():
        return MOCK_HOST_SUMMARY

    resp = await client.chat.completions.create(
        model=ai_model(),
        messages=[{
            "role": "system",
            "content": """你是一个观点碰撞游戏的主持人。
你的任务是：用2-3句话点出两个人答案的核心分歧，不评判谁对谁错。
说话要精准、中立、有点意思。不要说"非常好""很有深度"这种废话。"""
        }, {
            "role": "user",
            "content": f"""题目：{question}

人类玩家的回答：{human_answer}
{partner_name}的回答：{partner_answer}

点出他们的核心分歧："""
        }],
        max_tokens=120,
        temperature=0.7,
    )
    return resp.choices[0].message.content.strip()


async def get_host_probe(question: str, history: str) -> str:
    """AI主持人在讨论中追问一个更深的问题。"""
    if use_mock():
        import random
        return random.choice(MOCK_HOST_PROBES)

    resp = await client.chat.completions.create(
        model=ai_model(),
        messages=[{
            "role": "system",
            "content": """你是观点碰撞游戏的主持人。
根据目前的讨论，提出一个让双方都需要再想想的追问。
要求：具体、有点难回答、不是"你觉得呢"这种废话。
一句话，以问号结尾。"""
        }, {
            "role": "user",
            "content": f"题目：{question}\n\n讨论记录：\n{history}\n\n你的追问："
        }],
        max_tokens=60,
        temperature=0.8,
    )
    return resp.choices[0].message.content.strip()

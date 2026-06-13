"""
共同创作模式：AI给开头，你和搭档轮流接故事，AI主持人推进情节。
"""

import os
import json
from dotenv import load_dotenv
from game.ai_config import ai_model, make_client
from .characters import PartnerConfig, select_partner
from game.mock import MOCK_ENDING, MOCK_ENDINGS, MOCK_HOST_NARRATIONS, use_mock

load_dotenv(override=True)

client = make_client()

# ── 开头题库 ────────────────────────────────────

OPENING_BANK = [
    {
        "text": "一个人发现自己的影子开始拒绝跟着走了。",
        "tags": ["荒诞", "自我", "身份"]
    },
    {
        "text": "外卖员刚放下餐盒，昨天吃完的同一份饭又出现在袋里。",
        "tags": ["悬疑", "时间", "日常"]
    },
    {
        "text": "小区公告栏贴了张纸：请勿在3楼楼道说谎，否则自负后果。",
        "tags": ["荒诞", "规则", "邻里"]
    },
    {
        "text": "她烧掉母亲遗物里的信，灰烬第二天又叠回信封里。",
        "tags": ["家庭", "秘密", "物理异常"]
    },
    {
        "text": "那台自动售货机每天会多出来一瓶没人买的水，放到第二天就消失了。",
        "tags": ["荒诞", "日常", "系统"]
    },
    {
        "text": "有个程序运行了二十年，没有人知道它在做什么，但没有人敢关掉它。",
        "tags": ["系统", "技术", "决策"]
    },
]

ENDING_STYLES = {
    "1": {
        "name": "悬疑真相",
        "prompt": "结局要揭开真相，像悬疑故事最后拼上关键证据；必须明确说明幕后来源/机制/门外的人是谁，重点是因果闭合，不要煽情。",
    },
    "2": {
        "name": "规则怪谈",
        "prompt": "结局要承认规则是真的，并解释规则如何运作；主角必须利用规则做出一个选择，结尾让开头那条规则变得更可怕或更聪明。",
    },
    "3": {
        "name": "时间闭环",
        "prompt": "结局要形成时间闭环，解释开头的怪事如何由未来/过去的某个行动造成；最后要让读者意识到结尾反过来触发了开头。",
    },
    "4": {
        "name": "身份反转",
        "prompt": "结局要重新定义某个关键人物或物件的身份；不是新增陌生真相，而是让已有角色/影子/访客/物品变成另一种身份。",
    },
    "5": {
        "name": "系统真相",
        "prompt": "结局要揭示背后有系统、程序、组织或流程一直在运行；怪事不是随机发生，而是某条规则或任务被持续执行。",
    },
    "6": {
        "name": "情感遗言",
        "prompt": "结局要把怪事落到某个人留下的告别、保护或未说出口的话；情感要克制，不要煽情，要回收已有细节。",
    },
    "7": {
        "name": "代价交换",
        "prompt": "结局要让主角解决当前问题，但必须付出明确代价；代价要和已有规则、道具或关系相关，不要凭空新增。",
    },
    "8": {
        "name": "荒诞喜剧",
        "prompt": "结局要用荒唐但自洽的误会或机制解释怪事；一本正经地圆回来，最后有轻巧笑点。",
    },
}


def get_ending_style(choice: str) -> dict:
    return ENDING_STYLES.get(choice.strip(), ENDING_STYLES["1"])


async def generate_opening() -> dict:
    """从题库随机选，或AI即时生成。"""
    import random
    if use_mock():
        return random.choice(OPENING_BANK)

    if random.random() < 0.7:
        return random.choice(OPENING_BANK)

    resp = await client.chat.completions.create(
        model=ai_model(),
        messages=[{
            "role": "system",
            "content": """生成一个故事开头，用于两个人接力创作。

要求：
- 一句话，制造一个反常或奇怪的情境
- 奇怪的事必须在物理上不可能用"搞错了/手误/记错了/巧合"解释
- 有一个具体的细节让人能接着写
- 方向未定，可以往多种类型发展
- 不超过30字
- 不要写成"收件人写错了""日期不对""名字相同"这类可被日常错误消解的怪事
- 好例子："打开包裹，里面是我昨天烧掉的信"

输出JSON：{"text": "开头", "tags": ["标签1", "标签2"]}"""
        }],
        max_tokens=80,
        temperature=1.1,
        response_format={"type": "json_object"},
    )
    try:
        return json.loads(resp.choices[0].message.content)
    except Exception:
        import random
        return random.choice(OPENING_BANK)


async def extract_user_facts(user_inputs: list[str]) -> str:
    """
    从用户的所有输入里提取已确立的关键事实。
    只看用户说的，不看AI搭档说的。
    后面的输入可以覆盖前面的。
    """
    if not user_inputs:
        return ""
    if use_mock():
        return "\n".join(user_inputs[-3:])

    combined = "\n".join(f"- {u}" for u in user_inputs)
    resp = await client.chat.completions.create(
        model=ai_model(),
        messages=[{
            "role": "system",
            "content": """从用户的故事输入中，提取已经确立的关键事实。
这些事实在后续创作中不能被更改或推翻（除非用户自己在后来的输入里改变了）。

提取规则：
- 只提取用户明确说出来的人物、关系、物品、事件
- 如果用户后来的输入改变了前面的设定，以最新的为准
- 不要推断，只提取明确说出的内容
- 用简短的短句列出，每条一行
- 最多5条，只提最关键的

输出格式：直接列出事实，每行一条，不要编号和解释。"""
        }, {
            "role": "user",
            "content": f"用户的输入（按时间顺序）：\n{combined}"
        }],
        max_tokens=100,
        temperature=0,
    )
    return resp.choices[0].message.content.strip()


async def get_host_narration(story_so_far: str, round_num: int, ending_style: dict | None = None) -> str:
    """AI主持人推进故事或写结局。round_num=99 表示写结局。"""
    is_final = round_num >= 99
    if use_mock():
        if is_final:
            if ending_style:
                return MOCK_ENDINGS.get(ending_style["name"], MOCK_ENDING)
            return MOCK_ENDING
        import random
        return random.choice(MOCK_HOST_NARRATIONS)

    if is_final:
        style_line = ""
        if ending_style:
            style_line = f"""
结局走向：{ending_style['name']}
风格要求：{ending_style['prompt']}
"""
        prompt = """你是故事游戏的主持人，现在要写这个故事的结局。

要求：
- 3-4句话，不超过80字
- 保持故事里已有的人称和视角，不要引入新角色或新名字
- 必须解释或回应开头那个最反常的事件，让读者知道"到底为什么会这样"
- 必须处理当前最主要的冲突或危险，不能停在"她更疑惑/更不安"
- 必须包含一个当下动作，让角色做出选择或完成处理
- 必须有明确的情绪落点、惊吓落点、笑点或真相落点
- 如果故事里出现"谁写的/谁敲门/谁在门外/为什么会这样"这类问题，结局必须明确回答至少一个核心问题
- 不要用"没人说话/继续等待/门外安静下来/真相仍未知"来代替结局
- 结局要让已有的细节有了新的意义，不要硬加新信息
- 不要继续抛新谜团，不要用"她更加疑惑/不安/不知道真相"收尾
- 出乎意料但回头看觉得必然
- 有收束感，情绪落地
- 用户已经写入的专有设定、角色、地点或道具可以继续承接，不能否定或无视
- 但不要在结局主动新增用户没提过的知名作品专有设定、角色、地点或道具
- 直接写结局内容，不要加"结局："前缀""" + style_line
    else:
        prompt = f"""你是故事游戏的主持人，目前是第{round_num}轮。
用一句话抛出一个新元素让下一个人能接，不要总结，不要评论。
这个新元素必须提供一个具体线索，让结局能解释"是谁/为什么/怎么发生"。
不要只写催促、等待、脚步声、又一张纸条这类空推进。
只写那一句新元素，10-24字。"""

    resp = await client.chat.completions.create(
        model=ai_model(),
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": f"故事：\n{story_so_far}"}
        ],
        max_tokens=200,
        temperature=0.9,
    )
    return resp.choices[0].message.content.strip()

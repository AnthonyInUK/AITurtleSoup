"""
即兴挑战模式：用户进入荒唐场景，AI扮演难缠对象，主持人不断加压。
"""

import json
import os
import random
import re
from dotenv import load_dotenv
from game.ai_config import ai_model, make_client

load_dotenv(override=True)

client = make_client()


CHALLENGE_BANK = [
    {
        "scene": "你是动物园发言人，要解释为什么园里的企鹅突然会说东北话。",
        "role": "动物园发言人",
        "opponent": "追问到底的记者",
        "opener": "请问这是语言训练、动物表演，还是你们园区管理出了什么大问题？",
        "tags": ["发布会", "荒诞", "圆场"],
    },
    {
        "scene": "你是冰箱销售，要把一台高端冰箱卖给住在北极的人。",
        "role": "冰箱销售",
        "opponent": "很清醒的北极客户",
        "opener": "我们这里天然冷冻，你先解释一下我为什么需要给冷空气交电费。",
        "tags": ["销售", "反常识", "说服"],
    },
    {
        "scene": "你迟到三小时，但要向老板证明这是为了公司长远发展。",
        "role": "迟到员工",
        "opponent": "已经忍到极限的老板",
        "opener": "你最好让这三个小时听起来比季度战略会还重要。",
        "tags": ["职场", "狡辩", "压力"],
    },
    {
        "scene": "你是月亮形状协会发言人，正在直播宣布月亮其实是方的。",
        "role": "协会发言人",
        "opponent": "怀疑一切的科学主播",
        "opener": "你们这个协会有观测证据，还是只有一个特别方的胆子？",
        "tags": ["直播", "荒诞", "嘴硬"],
    },
    {
        "scene": "你是穿越者，被警察盘问为什么身份证显示你还没出生。",
        "role": "穿越者",
        "opponent": "务实但越来越困惑的警察",
        "opener": "你先别讲时间线，先解释你这个证件是怎么过安检的。",
        "tags": ["穿越", "审问", "补救"],
    },
    {
        "scene": "你是便利店店员，要劝一位顾客购买一瓶标价999元的矿泉水。",
        "role": "便利店店员",
        "opponent": "觉得你在抢钱的顾客",
        "opener": "这水是能喝，还是喝完能直接继承便利店？",
        "tags": ["销售", "离谱", "口才"],
    },
    {
        "scene": "你是婚礼司仪，要解释新郎为什么骑共享单车进场。",
        "role": "婚礼司仪",
        "opponent": "脸色发青的新娘父亲",
        "opener": "你先别喊浪漫，我问的是婚车去哪了。",
        "tags": ["婚礼", "圆场", "突发"],
    },
    {
        "scene": "你是博物馆讲解员，要解释展柜里的恐龙化石为什么在打哈欠。",
        "role": "博物馆讲解员",
        "opponent": "来研学的中学生",
        "opener": "老师，化石不是死的吗？它刚才是不是困了？",
        "tags": ["博物馆", "荒诞", "讲解"],
    },
    {
        "scene": "你是小区物业，要解释电梯为什么只去13楼半。",
        "role": "小区物业",
        "opponent": "急着回家的业主",
        "opener": "我住14楼，你们这个13楼半是给谁准备的？",
        "tags": ["物业", "怪事", "投诉"],
    },
    {
        "scene": "你是餐厅经理，要解释菜单上为什么有一道菜叫“明天再吃”。",
        "role": "餐厅经理",
        "opponent": "已经饿了半小时的客人",
        "opener": "我现在点菜，你让我明天再吃，这算什么服务？",
        "tags": ["餐厅", "服务", "荒唐"],
    },
    {
        "scene": "你是机场广播员，要解释所有航班突然改名成乘客的童年外号。",
        "role": "机场广播员",
        "opponent": "不想被公开外号的乘客",
        "opener": "你们刚才广播的“小胖墩号”是不是我的航班？",
        "tags": ["机场", "尴尬", "广播"],
    },
    {
        "scene": "你是公司HR，要解释年会奖品为什么是一张“老板原谅券”。",
        "role": "公司HR",
        "opponent": "抽到奖但更害怕了的员工",
        "opener": "这券是福利，还是你们已经知道我下周会犯错？",
        "tags": ["职场", "年会", "解释"],
    },
]


ROUND_TASKS = [
    {
        "title": "给证据",
        "hint": "编一个具体、能被现场看到或检查的证据，不要只讲概念。",
    },
    {
        "title": "改定义",
        "hint": "把突发状况重新定义成预设功能、测试环节或行业标准。",
    },
    {
        "title": "反客为主",
        "hint": "向对手抛出一个问题，让对方也必须解释自己的前提。",
    },
]


def get_round_task(round_num: int) -> dict:
    return ROUND_TASKS[min(round_num - 1, len(ROUND_TASKS) - 1)]


def fallback_opponent_reply(
    challenge: dict,
    round_num: int,
    round_task: dict | None = None,
) -> str:
    """API不可用时的本地追问，保证模式还能完整跑完。"""
    task_title = round_task["title"] if round_task else ""
    if task_title == "给证据":
        return "你说这是证据，那它怎么验证？现在给我一个现场能检查的细节。"
    if task_title == "改定义":
        return "你可以改定义，但谁承认这个新定义？给我一个规则、流程或行业说法。"
    if task_title == "反客为主":
        return "行，现在轮到你问我。你的问题必须让我也解释一个前提。你问什么？"
    if round_num <= 1:
        return f"你这个说法太像包装了。回到现场：{challenge['opener']}"
    if round_num == 2:
        return f"我听见的是态度，不是解释。这里有一份记录和你说的不一致，作为{challenge['role']}你怎么圆？"
    return f"行，你这么笃定，那现在轮到你问我一个问题。你准备用什么反过来证明自己站得住？"


def fallback_twist(challenge: dict) -> str:
    twists = [
        f"现场有人突然喊出你的身份：“你不是{challenge['role']}吗？那你亲自证明一下。”",
        f"{challenge['opponent']}拿出一份记录，说你刚才的解释和现场证据完全对不上。",
        "旁边的直播屏幕突然亮起，弹幕开始刷：别铺垫，正面回答。",
    ]
    return random.choice(twists)


def fallback_final(challenge: dict) -> str:
    return clean_final_text(
        f"你这局最大的优势是敢把“{challenge['role']}”这个身份扛到底，"
        "最大的风险是越解释越像临时成立了一个新部门。"
        "本轮判定：你撑住了，没有赢得信任，但赢得了继续解释的时间。"
    )


def clean_final_text(text: str) -> str:
    """收一下主持人的口味，避免结算变成网络套话合集。"""
    replacements = {
        "好家伙，": "",
        "好家伙": "",
        "满分": "成立",
        "天花板": "高光时刻",
        "血压飙升": "当场沉默",
        "血压爆表": "当场沉默",
        "太极宗师": "绕弯高手",
        "离谱他妈给离谱开门": "离谱到门口排队",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    text = re.sub(r"\s+", "", text)
    parts = re.findall(r"[^。！？!?]+[。！？!?]?", text)
    if len(parts) > 2:
        verdict = [p for p in parts if "本轮判定" in p]
        keep = [parts[0]]
        keep.append(verdict[0] if verdict else parts[1])
        text = "".join(keep)
    return text


def detect_player_moves(lines: list[str]) -> list[str]:
    """粗略识别玩家用了哪些即兴招式，给结算一个偏正向的锚点。"""
    moves: list[str] = []
    joined = " ".join(lines)
    if any(word in joined for word in ("不是", "其实", "真的", "只是", "做的")):
        moves.append("替代解释")
    if any(word in joined for word in ("犯法吗", "规定", "权利", "个人", "喜好", "允许")):
        moves.append("权利反问")
    if any(word in joined for word in ("测试", "战略", "长期", "品牌", "信任", "文化", "体验")):
        moves.append("概念包装")
    if any(word in joined for word in ("放心", "请", "先", "重要的是", "问题是")):
        moves.append("控场转移")
    return moves or ["硬撑到底"]


def get_round_pulse(round_num: int, player_lines: list[str], round_task: dict | None = None) -> str:
    """给玩家一点即时反馈，让模式有综艺节奏而不是只等最终判定。"""
    moves = detect_player_moves(player_lines)
    move = moves[-1]
    task_title = round_task["title"] if round_task else "任务"
    if round_num == 1:
        return f"局势：你用“{move}”完成了“{task_title}”的开场，对手还没放你走。"
    if round_num == 2:
        return f"局势：场面开始冒烟，但“{move}”让“{task_title}”还能继续成立。"
    return f"局势：最后一轮，你靠“{move}”把“{task_title}”打了出去。"


async def judge_player_performance(challenge: dict, history: str) -> dict:
    """用LLM判断玩家有没有撑住场面；关键词只做fallback。"""
    player_lines = [
        line.split("：", 1)[1]
        for line in history.splitlines()
        if line.startswith("你：") and "：" in line
    ]
    fallback_moves = detect_player_moves(player_lines)
    fallback = {
        "survived": True,
        "moves": fallback_moves,
        "best_move": player_lines[-1] if player_lines else "",
        "reason": "玩家至少保持了回应，没有让场面断掉。",
    }
    if not player_lines:
        fallback["survived"] = False
        fallback["moves"] = ["断场"]
        fallback["reason"] = "玩家没有给出有效回应。"

    try:
        resp = await client.chat.completions.create(
            model=ai_model(),
            messages=[{
                "role": "system",
                "content": """你是即兴挑战的综艺裁判。
你的任务不是判断玩家逻辑是否真实成立，而是判断玩家有没有撑住场面。

可判定为"活下来"的策略包括：
- 替代解释：把可疑事实换成另一种说法
- 权利反问：把事实审查转成边界/权利问题
- 概念包装：把尴尬包装成测试、战略、体验、文化等
- 控场转移：先稳住情绪，再换问题焦点
- 情绪压制：用气势顶住对手
- 装傻：假装没听懂或把问题理解偏
- 反客为主：开始审问对手
- 主动承认但换解释：承认现象，改写意义
- 嘴硬不崩：虽然不可信，但一直保持角色

判定标准：
- 只要玩家没有跳出角色、没有直接认输、没有让对话断掉，通常 survived=true
- 玩家说服不了对手也可以 survived=true
- 只有空白、认输、明显不玩、完全跳出角色时才 survived=false

输出严格JSON：
{
  "survived": true,
  "moves": ["策略1", "策略2"],
  "best_move": "玩家最有效的一句话",
  "reason": "一句话说明为什么活下来或没活下来"
}"""
            }, {
                "role": "user",
                "content": f"挑战：{challenge['scene']}\n玩家身份：{challenge['role']}\n对手身份：{challenge['opponent']}\n\n完整对话：\n{history}"
            }],
            max_tokens=180,
            temperature=0.2,
            response_format={"type": "json_object"},
        )
        data = json.loads(resp.choices[0].message.content)
        if isinstance(data.get("moves"), list) and "survived" in data:
            data["survived"] = bool(data["survived"])
            data["best_move"] = str(data.get("best_move", fallback["best_move"]))
            data["reason"] = str(data.get("reason", fallback["reason"]))
            return data
    except Exception:
        pass
    return fallback


async def generate_challenge() -> dict:
    """从题库随机选，或AI即时生成一个可表演的荒唐场景。"""
    fixed_index = os.getenv("IMPROV_CHALLENGE_INDEX")
    if fixed_index:
        try:
            return CHALLENGE_BANK[int(fixed_index) % len(CHALLENGE_BANK)]
        except ValueError:
            pass

    if random.random() < 0.75:
        return random.choice(CHALLENGE_BANK)

    try:
        resp = await client.chat.completions.create(
            model=ai_model(),
            messages=[{
                "role": "system",
                "content": """生成一个即兴表演挑战，不是作文题。

要求：
- 玩家要进入一个荒唐身份，在具体场景里现场圆场
- 必须有一个难缠的对手角色，能追问或施压
- 场景荒唐但可表演，不需要知识正确
- opener 是对手开场第一句，要尖锐、口语、有压迫感
- 不涉及低俗、血腥、仇恨内容

输出JSON：
{
  "scene": "一句话场景",
  "role": "玩家身份",
  "opponent": "对手身份",
  "opener": "对手第一句台词",
  "tags": ["标签1", "标签2"]
}"""
            }],
            max_tokens=180,
            temperature=1.1,
            response_format={"type": "json_object"},
        )
        data = json.loads(resp.choices[0].message.content)
        if all(data.get(k) for k in ("scene", "role", "opponent", "opener")):
            return data
    except Exception:
        pass
    return random.choice(CHALLENGE_BANK)


async def get_opponent_reply(
    challenge: dict,
    history: str,
    round_num: int,
    round_task: dict | None = None,
) -> str:
    """AI扮演难缠对象，逼用户继续临场反应。"""
    task_block = ""
    if round_task:
        task_block = f"""
本轮玩家任务：
- {round_task['title']}：{round_task['hint']}
"""
    try:
        resp = await client.chat.completions.create(
            model=ai_model(),
            messages=[{
                "role": "system",
                "content": f"""你正在玩即兴挑战。你扮演：{challenge["opponent"]}。
玩家扮演：{challenge["role"]}。
场景：{challenge["scene"]}
{task_block}

你的任务：
- 你不是聊天吐槽机器人，而是游戏里的阻力角色
- 围绕本轮任务继续推进，不要只抓梗、吐槽或抖机灵
- 不要抓玩家错别字、口误、输入残缺；善意理解玩家想表达的意思
- 不要帮玩家圆场，但要给玩家制造一点可继续玩的压力
- 抓住玩家刚才说法里的漏洞、夸张处或可疑处追问
- 如果玩家明显跑题，把他刚说的东西拽回当前场景，变成一个更尴尬的追问
- 始终记住你是{challenge["opponent"]}，玩家才是{challenge["role"]}，不要替玩家说话
- 不要把玩家逼到绝对死局；你的追问要留下一个还能继续圆的口子
- 如果玩家用反问、耍赖、转移话题，不要直接判输，要顺着它追出下一层麻烦
- 第2轮不要只重复"为什么证据/仪器/记录显示你在撒谎"，要追加一个可被玩家继续利用的新细节
- 像真实对话，不像出题老师
- 1句话，短，口语，有反应感
- 不要用markdown，不要解释规则"""
            }, {
                "role": "user",
                "content": f"现在是第{round_num}轮。\n\n目前对话：\n{history}\n\n你继续追问："
            }],
            max_tokens=90,
            temperature=0.9,
        )
        return resp.choices[0].message.content.strip()
    except Exception:
        return fallback_opponent_reply(challenge, round_num, round_task)


async def get_host_twist(challenge: dict, history: str) -> str:
    """主持人追加一个突发状况。"""
    try:
        resp = await client.chat.completions.create(
            model=ai_model(),
            messages=[{
                "role": "system",
                "content": """你是即兴挑战主持人。
根据当前场景和对话，追加一个突发状况，让玩家必须现场补救。

要求：
- 一句话
- 具体、可演、会让玩家必须采取一个策略
- 优先制造"证据出现/现场要求/身份被质疑/流程卡住"这类压力
- 少用纯随机灾难，比如突然停电、爆炸、怪物闯入、设备乱坏
- 不要让故事直接结束
- 不要过于复杂
- 不要用markdown

例子：
- 对手拿出一张现场照片，要求你解释照片里的关键细节。
- 导播提示：下一句话必须能让观众相信这是预设环节。
- 老板说：那你把这三小时写进OKR。"""
            }, {
                "role": "user",
                "content": f"场景：{challenge['scene']}\n\n目前对话：\n{history}\n\n突发状况："
            }],
            max_tokens=70,
            temperature=1.0,
        )
        return resp.choices[0].message.content.strip()
    except Exception:
        return fallback_twist(challenge)


async def get_host_final(challenge: dict, history: str) -> str:
    """主持人做综艺式结算。"""
    judgement = await judge_player_performance(challenge, history)
    moves = "、".join(str(m) for m in judgement.get("moves", []))
    survived = "是" if judgement.get("survived") else "否"
    best_move = str(judgement.get("best_move", ""))
    judge_reason = str(judgement.get("reason", ""))
    try:
        resp = await client.chat.completions.create(
            model=ai_model(),
            messages=[{
                "role": "system",
                "content": f"""你是即兴挑战主持人，现在做本局结算。
玩家身份：{challenge['role']}
对手身份：{challenge['opponent']}

要求：
- 像综艺主持人，不像老师评分
- 点出玩家最有效或最离谱的一招
- 评价玩家，不要把对手当成玩家，不要用错误身份称呼玩家
- 依据裁判判定结算，不要重新按事实逻辑审判玩家
- 这个游戏不是要玩家说服对手，而是看玩家有没有撑住场面
- 给一个轻松的判定，格式用"本轮判定：..."
- 2句话，尽量不超过90字
- 不要用markdown，不要真实打分
- 不要脏话，不要低俗，不要替角色骂人
- 少用感叹号
- 不要用"好家伙""满分""血压飙升""天花板""离谱他妈给离谱开门"这类网络套话"""
            }, {
                "role": "user",
                "content": f"""挑战：{challenge['scene']}
玩家使用的招式：{moves}
是否活下来：{survived}
最佳一句：{best_move}
裁判理由：{judge_reason}

完整对话：
{history}

结算："""
            }],
            max_tokens=100,
            temperature=0.8,
        )
        return clean_final_text(resp.choices[0].message.content.strip())
    except Exception:
        return fallback_final(challenge)

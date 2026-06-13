"""
用户创作房间：先做一个最轻的「谁在撒谎」模板。
"""

import json
import random
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from game.ai_config import ai_model, make_client
from game.mock import use_mock

load_dotenv(override=True)

client = make_client()
ROOM_STORE = Path("data/created_rooms.jsonl")


def _mock_room(theme: str) -> dict:
    theme = theme.strip() or "温哥华合租屋，谁偷吃了泡面"
    if "奶茶" in theme:
        return {
            "title": "谁偷喝了新品奶茶",
            "scene": "打烊后的奶茶店里，冰箱少了一杯还没上架的新品。三个人都说自己只是路过后厨。",
            "public_goal": "找出偷偷喝掉新品的人。",
            "user_role": {
                "identity": "兼职店员",
                "secret": "你提前知道新品配方，但不想承认自己看过店长手机。",
            },
            "ai_players": [
                {
                    "name": "林晓",
                    "identity": "来等朋友的常客",
                    "is_liar": False,
                    "secret": "她其实进过后厨，只是为了拿落下的围巾。",
                    "first_statement": "我一直坐在靠窗的位置，最多只是去后厨门口看了一眼。",
                    "defensive_answer": "我知道后厨在哪，是因为我以前也在这家店打过短工，不代表我碰过那杯奶茶。",
                    "accuse": "陈远一直强调自己不喝甜的，这种提前堵嘴的话反而很奇怪。",
                    "questions": [
                        "你说最多只是到后厨门口，那你为什么要靠近后厨？",
                        "你说自己只是常客，为什么会知道后厨的位置？",
                    ],
                },
                {
                    "name": "陈远",
                    "identity": "维修冰箱的师傅",
                    "is_liar": True,
                    "secret": "他喝掉了新品，还把空杯塞进了制冰机下面。",
                    "first_statement": "我只检查了冰箱温度，饮料我一杯都没碰，店里太甜的东西我不喝。",
                    "defensive_answer": "我知道后厨细节，是因为我要修冰箱。倒是林晓，她一个客人为什么会知道后厨门从里面也能开？",
                    "accuse": "林晓说只是看了一眼，可她连后厨门锁坏了都知道，这不像普通常客。",
                    "questions": [
                        "你为什么一上来就强调自己不喝甜的？有人问你口味了吗？",
                        "你检查冰箱时有没有打开过装新品的那一层？",
                    ],
                },
            ],
            "clues": ["制冰机下面有一只空杯", "维修单上有一块奶盖渍", "监控只拍到陈远蹲下过一次"],
            "clue_options": {
                "1": {
                    "name": "查监控",
                    "text": "监控只拍到一个人蹲到制冰机旁边，但画面被冰箱门挡住，能看见维修工具箱。",
                    "points_to": "陈远",
                },
                "2": {
                    "name": "翻垃圾桶",
                    "text": "垃圾桶里没有杯子，只有一张被揉皱的围巾吊牌，这会让林晓变得很可疑。",
                    "points_to": "林晓",
                },
                "3": {
                    "name": "公开你的小秘密",
                    "text": "你承认自己看过店长手机，发现新品配方里有一项只有维修单背面沾到了：海盐奶盖粉。",
                    "points_to": "陈远",
                },
            },
            "culprit_name": "陈远",
            "truth": "陈远趁检查冰箱时偷喝了新品，发现太甜后把空杯藏到制冰机下面。",
        }

    return {
        "title": "凌晨一点的空泡面碗",
        "scene": f"{theme}。厨房桌上只剩一个空碗，三个人都说自己没碰过那包泡面。",
        "public_goal": "找出偷吃泡面的人。",
        "user_role": {
            "identity": "合租屋住户",
            "secret": "你半夜也来过厨房，但只是倒水，不想被人发现自己失眠。",
        },
        "ai_players": [
            {
                "name": "林晓",
                "identity": "刚从图书馆回来的室友",
                "is_liar": False,
                "secret": "她借用了厨房剪刀，所以指纹会出现在抽屉上。",
                "first_statement": "我回来时厨房灯已经关了，我只拿了剪刀，没有碰桌上的东西。",
                "defensive_answer": "我的指纹在抽屉上很正常，我拿剪刀拆快递。你要问泡面，应该问谁用过微波炉。",
                "accuse": "陈远说自己健身回来，可他鞋底是干的，外面刚下过雨。",
                "questions": [
                    "你半夜一点为什么要在厨房拿剪刀？",
                    "你说没碰桌上的东西，那你有没有看到微波炉亮过？",
                ],
            },
            {
                "name": "陈远",
                "identity": "说自己刚健身回来的室友",
                "is_liar": True,
                "secret": "他偷吃了泡面，还假装自己刚健身回来。",
                "first_statement": "我一直在楼下健身房，回来就看见碗在桌上了，我还以为是你们谁吃的。",
                "defensive_answer": "健身 App 没记录，是因为手机没电了。再说了，半夜饿的人又不止我一个。",
                "accuse": "林晓手上有厨房剪刀的痕迹，她说拆快递，谁半夜一点拆快递？",
                "questions": [
                    "你说你在健身房，那为什么健身 App 没有记录？",
                    "你回来就看见空碗，为什么第一反应不是问大家，而是替自己解释？",
                ],
            },
        ],
        "clues": ["微波炉记录显示 00:58 加热过 3 分钟", "垃圾桶里有调料包", "陈远的健身 App 当晚没有运动记录"],
        "clue_options": {
            "1": {
                "name": "查微波炉",
                "text": "微波炉 00:58 加热过 3 分钟，这个时间正好卡在陈远说自己健身结束前。",
                "points_to": "陈远",
            },
            "2": {
                "name": "查垃圾桶",
                "text": "垃圾桶里有调料包，但上面沾着剪刀刮痕，这会让林晓看起来更可疑。",
                "points_to": "林晓",
            },
            "3": {
                "name": "公开你的小秘密",
                "text": "你承认自己半夜来过厨房倒水，顺便看见陈远穿着拖鞋从微波炉旁边离开。",
                "points_to": "陈远",
            },
        },
        "culprit_name": "陈远",
        "truth": "陈远没有去健身房，他半夜偷吃了泡面，又用健身当借口解释自己为什么满头汗。",
    }


async def generate_liar_room(theme: str) -> dict:
    """根据用户的一句主题生成一个可玩的轻量房间。"""
    if use_mock():
        return _mock_room(theme)

    resp = await client.chat.completions.create(
        model=ai_model(),
        messages=[{
            "role": "system",
            "content": """你是 AI 社交小游戏设计师。根据用户主题，生成一个 5 分钟「谁在撒谎」房间。

这个游戏有 1 个真人玩家和 2 个 AI 玩家。2 个 AI 玩家里必须有且只有 1 个人做了错事，并且为了掩盖这件事在撒谎。
玩家要通过发言、质询和线索找出真正做错事的人。

要求：
- 主题要日常、有梗、容易让人代入
- 每个角色都要有小秘密，但只有一个人做了核心事件里的错事
- 真凶/犯事的人不能太明显
- 线索要具体，能支持最后复盘
- 不要生成血腥暴力、色情、仇恨内容
- 输出必须是 JSON，不要 markdown

JSON 格式：
{
  "title": "房间名",
  "scene": "一句话场景",
  "public_goal": "公开目标，例如找出偷吃/偷喝/破坏东西的人",
  "user_role": {"identity": "你的身份", "secret": "你的小秘密"},
  "ai_players": [
    {"name": "林晓", "identity": "公开身份", "is_liar": false, "secret": "隐藏秘密", "first_statement": "第一轮发言", "defensive_answer": "被质询时的回答", "accuse": "投票前甩锅给另一个人的一句话", "questions": ["针对这个角色发言的质询1", "针对这个角色发言的质询2"]},
    {"name": "陈远", "identity": "公开身份", "is_liar": true, "secret": "隐藏秘密", "first_statement": "第一轮发言", "defensive_answer": "被质询时的回答", "accuse": "投票前甩锅给另一个人的一句话", "questions": ["针对这个角色发言的质询1", "针对这个角色发言的质询2"]}
  ],
  "clues": ["线索1", "线索2", "线索3"],
  "clue_options": {
    "1": {"name": "调查动作1", "text": "查到的线索，其中可以有误导", "points_to": "角色名"},
    "2": {"name": "调查动作2", "text": "查到的线索，其中可以有误导", "points_to": "角色名"},
    "3": {"name": "公开你的小秘密", "text": "玩家暴露小秘密换来的强线索", "points_to": "角色名"}
  },
  "culprit_name": "真凶/犯事的人名字",
  "truth": "完整真相，要说明这个人做了什么、又撒了什么谎来掩盖"
}"""
        }, {
            "role": "user",
            "content": f"主题：{theme}",
        }],
        max_tokens=900,
        temperature=0.9,
        response_format={"type": "json_object"},
    )
    try:
        room = json.loads(resp.choices[0].message.content)
    except Exception:
        return _mock_room(theme)

    players = room.get("ai_players", [])
    if len(players) != 2 or not room.get("culprit_name"):
        return _mock_room(theme)
    return room


async def answer_question(room: dict, target: dict, question: str) -> str:
    if use_mock():
        return target.get("defensive_answer", "我说的都是真的，你应该去问另一个人。")

    resp = await client.chat.completions.create(
        model=ai_model(),
        messages=[{
            "role": "system",
            "content": """你正在扮演「谁在撒谎」小游戏里的嫌疑人。
你要用角色口吻回答玩家质询。
如果你是说谎者，可以狡辩、转移重点，但不要直接承认。
如果你不是说谎者，也可以隐瞒自己的小秘密，但不要帮玩家剧透真相。
回答 1-2 句，像真人说话。"""
        }, {
            "role": "user",
            "content": json.dumps({
                "room": room,
                "your_role": target,
                "player_question": question,
            }, ensure_ascii=False),
        }],
        max_tokens=140,
        temperature=0.8,
    )
    return resp.choices[0].message.content.strip()


def room_quality_note(room: dict) -> str:
    clues = room.get("clues", [])
    return (
        f"可玩性：轻量局 / 预计 5 分钟 / 线索 {len(clues)} 条。"
        f" 记忆点：{room.get('title', '这个房间')}。"
    )


def clue_option(room: dict, raw: str) -> dict:
    options = room.get("clue_options") or {}
    choice = raw.strip() if raw.strip() in options else "1"
    if choice in options:
        return options[choice]
    clues = room.get("clues", [])
    return {
        "name": "查线索",
        "text": clues[0] if clues else "你没有找到决定性线索，只能靠发言判断。",
        "points_to": "",
    }


def suggested_questions(target: dict) -> list[str]:
    questions = target.get("questions") or []
    if len(questions) >= 2:
        return questions[:2]

    statement = target.get("first_statement", "")
    return [
        f"你刚才说“{statement[:18]}”，这句话具体是什么意思？",
        "你能把刚才那段时间从头到尾说一遍吗？",
    ]


def save_room(theme: str, room: dict) -> None:
    ROOM_STORE.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "theme": theme,
        "room": room,
    }
    with ROOM_STORE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def load_saved_rooms(limit: int = 6) -> list[dict]:
    if not ROOM_STORE.exists():
        return []
    records: list[dict] = []
    with ROOM_STORE.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return records[-limit:]


def pick_player(room: dict, raw: str) -> dict | None:
    players = room.get("ai_players", [])
    if raw.strip() in ("1", "A", "a"):
        return players[0]
    if raw.strip() in ("2", "B", "b"):
        return players[1]
    for player in players:
        if player.get("name") in raw:
            return player
    return None

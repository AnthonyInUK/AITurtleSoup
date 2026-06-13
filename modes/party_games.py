"""
派对游戏模式
1. run_casual_dilemma     — Casual Rules：你+林晓+陈远各选A/B，看谁是少数派，积分5轮
2. run_devils_advocate    — Devil's Advocate：轮流当被审判者，其他人猜你会选哪个
3. run_death_by_ai        — Death by AI：AI出生存场景，你提交方案，AI判生死
4. run_imposter           — Imposter：AI生成密词，有人是卧底，大家给提示互相找卧底
"""

import asyncio
import json
import random
from game.ai_config import ai_model, make_client
from game.mock import use_mock
from modes.characters import LIN_XIAO, CHEN_YUAN

client = make_client()

# ── 题库：A/B二选一道德两难 ──────────────────────────────────────────────────

DILEMMA_BANK = [
    {
        "question": "你发现好友的伴侣在出轨。你告诉好友吗？",
        "option_a": "告诉Ta，知情权比舒适更重要",
        "option_b": "不告诉，这是他们的事，插手只会更乱",
    },
    {
        "question": "父母要求你放弃梦想的工作回老家陪他们。你怎么选？",
        "option_a": "回去，家人比事业优先",
        "option_b": "不回，自己的人生自己负责",
    },
    {
        "question": "你能用一个善意的谎言让临终的人平静离去。你说谎吗？",
        "option_a": "说谎，减少痛苦是对的",
        "option_b": "不说谎，Ta有权利知道真相",
    },
    {
        "question": "公司要裁员，你意外知道了名单。你提前告诉那个人吗？",
        "option_a": "告诉他，他需要时间准备",
        "option_b": "不告诉，这不是你该做的事",
    },
    {
        "question": "你的朋友酒后开车，劝了不听。你报警吗？",
        "option_a": "报警，安全大过面子",
        "option_b": "不报警，这会毁掉你们的友谊",
    },
    {
        "question": "有人给你一大笔钱，条件是代言一个你不信任的产品。你接吗？",
        "option_a": "接，钱是真实的，产品不是你的问题",
        "option_b": "不接，用名誉换钱是自我出卖",
    },
    {
        "question": "你知道好友做过一件事，说出来会伤害很多人。你说吗？",
        "option_a": "说，隐瞒是共谋",
        "option_b": "不说，那是过去的事了",
    },
    {
        "question": "你可以通过轻微违规让一个无辜的人免于更大伤害。你违规吗？",
        "option_a": "违规，结果比规则更重要",
        "option_b": "不违规，规则是有原因的",
    },
]

# ── 生存场景库（Death by AI）──────────────────────────────────────────────────

SURVIVAL_BANK = [
    "你被困在一栋着火的大楼20楼，电梯停了，楼梯浓烟滚滚，你只有一条毛巾和一部手机，电量15%。",
    "僵尸爆发，你一个人在超市二楼，出口被堵，能看到收银台、货架和一扇锁上的天窗。",
    "你被关在一间密室里，门锁只能从外面开。房间里有：一张椅子、一根电线、一块镜子、半瓶水。",
    "一艘宇宙飞船上的AI系统叛变，正在把你锁在气密舱外。你有一套工具和3分钟氧气。",
    "你在野外被一头熊追。你跑了100米，精疲力竭。前方是一条河，左边是树林，右边是悬崖。",
    "你和两个陌生人被困在地下矿井，氧气够8小时，救援需要12小时。矿井里有一个旧氧气瓶，但有裂缝。",
    "你驾驶的汽车刹车失灵，前方是交叉路口，左边是商店玻璃橱窗，右边是公园草坪，直行是红灯。",
    "地震了，你在一栋楼的地下停车场，出口被混凝土堵住，旁边有一辆完好的车和一些建筑工具。",
]

# ── AI工具函数 ───────────────────────────────────────────────────────────────


async def _ai_pick_ab(partner, question: str, option_a: str, option_b: str) -> tuple[str, str]:
    """AI角色选A或B，返回 (选择, 一句理由)。"""
    resp = await client.chat.completions.create(
        model=ai_model(),
        messages=[{
            "role": "system",
            "content": f"""你是{partner.name}，{partner.identity}。
{partner.worldview}
现在面对一个道德两难题，必须选一个，不能回避。
输出JSON：{{"choice": "A或B", "reason": "一句话理由，说话风格要符合你的个性"}}"""
        }, {
            "role": "user",
            "content": f"""题目：{question}
A：{option_a}
B：{option_b}
你选哪个？"""
        }],
        max_tokens=100,
        temperature=0.9,
        response_format={"type": "json_object"},
    )
    try:
        data = json.loads(resp.choices[0].message.content)
        choice = data.get("choice", "A").strip().upper()
        if choice not in ("A", "B"):
            choice = "A"
        return choice, data.get("reason", "")
    except Exception:
        return "A", ""


async def _ai_predict(predictor, target_name: str, target_profile: str,
                      question: str, option_a: str, option_b: str) -> tuple[str, str]:
    """AI角色预测另一个人会选A还是B，返回 (预测, 理由)。"""
    resp = await client.chat.completions.create(
        model=ai_model(),
        messages=[{
            "role": "system",
            "content": f"""你是{predictor.name}，{predictor.identity}。
你在猜{target_name}会选哪个答案，基于你对他/她的了解。
输出JSON：{{"prediction": "A或B", "reason": "一句话说为什么你这么判断"}}"""
        }, {
            "role": "user",
            "content": f"""{target_name}的背景：{target_profile}

题目：{question}
A：{option_a}
B：{option_b}

{target_name}会选哪个？"""
        }],
        max_tokens=100,
        temperature=0.7,
        response_format={"type": "json_object"},
    )
    try:
        data = json.loads(resp.choices[0].message.content)
        pred = data.get("prediction", "A").strip().upper()
        if pred not in ("A", "B"):
            pred = "A"
        return pred, data.get("reason", "")
    except Exception:
        return "A", ""


async def _judge_survival(scenario: str, plan: str) -> tuple[str, str]:
    """AI判断生存方案是否成功，返回 (SURVIVED/PERISHED, 判决理由)。"""
    resp = await client.chat.completions.create(
        model=ai_model(),
        messages=[{
            "role": "system",
            "content": """你是一个冷静而略带幽默的生存裁判。
评估这个方案能否在给定情景中活下来。
判断要有逻辑，但也可以带点戏剧性。
输出JSON：{"result": "SURVIVED或PERISHED", "verdict": "2-3句判决理由，说清楚为什么活了或死了"}"""
        }, {
            "role": "user",
            "content": f"情景：{scenario}\n\n方案：{plan}",
        }],
        max_tokens=150,
        temperature=0.85,
        response_format={"type": "json_object"},
    )
    try:
        data = json.loads(resp.choices[0].message.content)
        result = data.get("result", "PERISHED").strip().upper()
        if result not in ("SURVIVED", "PERISHED"):
            result = "PERISHED"
        return result, data.get("verdict", "")
    except Exception:
        return "PERISHED", "裁判系统故障，默认判你死。"


async def _ai_give_clue(partner, secret_word: str, category: str) -> str:
    """AI知道密词，给出一个提示词。"""
    resp = await client.chat.completions.create(
        model=ai_model(),
        messages=[{
            "role": "system",
            "content": f"""你是{partner.name}，正在玩卧底游戏。
你知道密词，要给一个提示词让其他知情者能确认你知道，
但不要说得太明显让卧底猜到。
只输出一个词，不要解释。"""
        }, {
            "role": "user",
            "content": f"类别：{category}\n密词：{secret_word}\n你的提示词："
        }],
        max_tokens=10,
        temperature=1.0,
    )
    return resp.choices[0].message.content.strip().split()[0]


async def _ai_bluff_clue(partner, category: str) -> str:
    """AI是卧底，不知道密词，试图用类别信息给出听起来合理的提示词。"""
    resp = await client.chat.completions.create(
        model=ai_model(),
        messages=[{
            "role": "system",
            "content": f"""你是{partner.name}，正在玩卧底游戏。
你不知道密词是什么，只知道类别。
给一个听起来符合这个类别的提示词，不要太具体（你不知道具体是什么），
但也不要太空泛（会暴露你不知道）。
只输出一个词，不要解释。"""
        }, {
            "role": "user",
            "content": f"类别：{category}\n你的提示词（要听起来自然）："
        }],
        max_tokens=10,
        temperature=1.1,
    )
    return resp.choices[0].message.content.strip().split()[0]


async def _generate_imposter_word(category: str) -> tuple[str, list[str]]:
    """生成一个密词和同类别的干扰词。"""
    resp = await client.chat.completions.create(
        model=ai_model(),
        messages=[{
            "role": "system",
            "content": """生成一个卧底游戏用的密词。
输出JSON：{"secret_word": "密词", "decoys": ["同类别词1", "同类别词2", "同类别词3"]}
密词要具体、有辨识度，不要太生僻。"""
        }, {
            "role": "user",
            "content": f"类别：{category}，生成一个密词："
        }],
        max_tokens=80,
        temperature=1.0,
        response_format={"type": "json_object"},
    )
    try:
        data = json.loads(resp.choices[0].message.content)
        return data["secret_word"], data.get("decoys", [])
    except Exception:
        return category + "相关词", []


# ── 颜色常量 ─────────────────────────────────────────────────────────────────

BOLD = "\033[1m"
R    = "\033[0m"
CYAN = "\033[96m"
YEL  = "\033[93m"
GRN  = "\033[92m"
GRAY = "\033[90m"
MAG  = "\033[95m"
RED  = "\033[91m"


def _div(n=50):
    print(f"\n{GRAY}{'─' * n}{R}\n")


def _host(text):
    print(f"\n  {CYAN}{BOLD}主持人：{R}{CYAN}{text}{R}\n")


def _say(name, text, color=YEL):
    print(f"\n  {color}{BOLD}{name}：{R}{color}{text}{R}\n")


# ═══════════════════════════════════════════════════════════════════════
# 模式一：Casual Rules
# ═══════════════════════════════════════════════════════════════════════

async def run_casual_dilemma(user_id: str):
    """
    Casual Rules — 积分模式
    你 + 林晓 + 陈远 各选A或B，揭示，看谁是少数派，讨论，积分。
    5轮结束，积分最高者胜。
    """
    scores = {"你": 0, LIN_XIAO.name: 0, CHEN_YUAN.name: 0}
    total_rounds = 5

    print(f"\n  {BOLD}◆ Casual Rules — 积分模式{R}")
    print(f"  {GRAY}5道题，你和林晓、陈远各选A或B，和多数人一致得1分。{R}\n")

    for rnd in range(1, total_rounds + 1):
        _div()
        dilemma = random.choice(DILEMMA_BANK)
        q  = dilemma["question"]
        oa = dilemma["option_a"]
        ob = dilemma["option_b"]

        print(f"  {BOLD}第 {rnd} 题 / {total_rounds}{R}")
        print(f"\n  {BOLD}{q}{R}")
        print(f"  {GRN}A{R}  {oa}")
        print(f"  {YEL}B{R}  {ob}\n")

        # 人类选择
        while True:
            human_input = input("  你的选择（A/B）：").strip().upper()
            if human_input in ("A", "B"):
                break

        # AI并行作答
        (lin_choice, lin_reason), (chen_choice, chen_reason) = await asyncio.gather(
            _ai_pick_ab(LIN_XIAO, q, oa, ob),
            _ai_pick_ab(CHEN_YUAN, q, oa, ob),
        )

        # 揭示
        _div(30)
        choices = {
            "你": human_input,
            LIN_XIAO.name: lin_choice,
            CHEN_YUAN.name: chen_choice,
        }
        for name, choice in choices.items():
            opt_text = oa if choice == "A" else ob
            color = GRN if name == "你" else YEL
            print(f"  {color}{BOLD}{name}{R}{color} → {choice}  {GRAY}{opt_text}{R}")

        # 统计多数
        vote_a = sum(1 for c in choices.values() if c == "A")
        vote_b = 3 - vote_a
        majority = "A" if vote_a >= 2 else "B"
        minority = [n for n, c in choices.items() if c != majority]

        print()
        if len(minority) == 0:
            _host("三人全选了同一个。世界和平，没人得分。")
        else:
            minority_str = "、".join(minority)
            majority_opt = oa if majority == "A" else ob
            _host(f"少数派是 {minority_str}，选了少数那边。\n  多数人选的是 {majority}：{majority_opt}")
            # 得分
            for name, choice in choices.items():
                if choice == majority:
                    scores[name] += 1

        # AI说理由
        _say(LIN_XIAO.name, lin_reason)
        _say(CHEN_YUAN.name, chen_reason, color=MAG)

        # 当前积分
        score_str = "  ".join(f"{n} {s}分" for n, s in scores.items())
        print(f"  {GRAY}积分：{score_str}{R}\n")

    # 最终结果
    _div()
    winner = max(scores, key=scores.get)
    print(f"\n  {BOLD}◆ 最终积分{R}")
    for name, s in scores.items():
        tag = f"  {GRN}← 赢了{R}" if name == winner else ""
        print(f"    {name}：{s} 分{tag}")
    print()


# ═══════════════════════════════════════════════════════════════════════
# 模式二：Devil's Advocate Rules
# ═══════════════════════════════════════════════════════════════════════

async def run_devils_advocate(user_id: str):
    """
    Devil's Advocate — 预测模式
    轮流当"被审判者"，其他两人猜Ta会选哪个。
    猜中得1分，被猜中不得分。
    3轮（每人当一次被审判者），积分最高者最了解别人。
    """
    scores = {"你": 0, LIN_XIAO.name: 0, CHEN_YUAN.name: 0}
    order = ["你", LIN_XIAO.name, CHEN_YUAN.name]
    random.shuffle(order)

    print(f"\n  {BOLD}◆ Devil's Advocate — 预测模式{R}")
    print(f"  {GRAY}每人轮流当被审判者，其他两人猜你会选哪个。猜中得分。{R}\n")

    for rnd, judged in enumerate(order, 1):
        _div()
        dilemma = random.choice(DILEMMA_BANK)
        q  = dilemma["question"]
        oa = dilemma["option_a"]
        ob = dilemma["option_b"]

        print(f"  {BOLD}第 {rnd} 轮 — 被审判者：{judged}{R}")
        print(f"\n  {BOLD}{q}{R}")
        print(f"  {GRN}A{R}  {oa}")
        print(f"  {YEL}B{R}  {ob}\n")

        predictors = [p for p in order if p != judged]

        if judged == "你":
            # 人类选择（秘密）
            while True:
                judged_choice = input("  你的选择（A/B，其他人要来猜）：").strip().upper()
                if judged_choice in ("A", "B"):
                    break

            # AI猜你
            p1, p2 = (LIN_XIAO, CHEN_YUAN) if predictors[0] == LIN_XIAO.name else (CHEN_YUAN, LIN_XIAO)
            (pred1, reason1), (pred2, reason2) = await asyncio.gather(
                _ai_predict(p1, "你", "一个参与这个游戏的人类玩家", q, oa, ob),
                _ai_predict(p2, "你", "一个参与这个游戏的人类玩家", q, oa, ob),
            )

            _div(30)
            print(f"  {YEL}{BOLD}{p1.name}{R}{YEL} 猜你选 → {pred1}  {GRAY}{reason1}{R}")
            print(f"  {MAG}{BOLD}{p2.name}{R}{MAG} 猜你选 → {pred2}  {GRAY}{reason2}{R}")
            print(f"\n  {GRN}{BOLD}你实际选的{R}{GRN} → {judged_choice}{R}\n")

            for partner, pred in [(p1.name, pred1), (p2.name, pred2)]:
                if pred == judged_choice:
                    scores[partner] += 1
                    print(f"  {GRN}{partner} 猜中了！+1分{R}")
                else:
                    print(f"  {GRAY}{partner} 没猜中{R}")

        else:
            # AI是被审判者
            judged_partner = LIN_XIAO if judged == LIN_XIAO.name else CHEN_YUAN
            other_partner  = CHEN_YUAN if judged == LIN_XIAO.name else LIN_XIAO

            # 被审判者AI作答（秘密）
            judged_choice, _ = await _ai_pick_ab(judged_partner, q, oa, ob)

            # 人类猜
            print(f"  {GRAY}根据你对 {judged} 的了解，Ta会选哪个？{R}\n")
            while True:
                human_pred = input(f"  你猜 {judged} 选（A/B）：").strip().upper()
                if human_pred in ("A", "B"):
                    break

            # 另一个AI猜
            other_pred, other_reason = await _ai_predict(
                other_partner, judged, judged_partner.worldview[:100], q, oa, ob
            )

            _div(30)
            print(f"  {GRN}{BOLD}你{R}{GRN} 猜 {judged} 选 → {human_pred}{R}")
            print(f"  {MAG}{BOLD}{other_partner.name}{R}{MAG} 猜 {judged} 选 → {other_pred}  {GRAY}{other_reason}{R}")
            print(f"\n  {YEL}{BOLD}{judged} 实际选的{R}{YEL} → {judged_choice}  ({oa if judged_choice == 'A' else ob}){R}\n")

            for predictor_name, pred in [("你", human_pred), (other_partner.name, other_pred)]:
                if pred == judged_choice:
                    scores[predictor_name] += 1
                    print(f"  {GRN}{predictor_name} 猜中了！+1分{R}")
                else:
                    print(f"  {GRAY}{predictor_name} 没猜中{R}")

        score_str = "  ".join(f"{n} {s}分" for n, s in scores.items())
        print(f"\n  {GRAY}积分：{score_str}{R}\n")

    # 最终结果
    _div()
    winner = max(scores, key=scores.get)
    print(f"\n  {BOLD}◆ 最终积分{R}")
    for name, s in scores.items():
        tag = f"  {GRN}← 最了解别人{R}" if name == winner else ""
        print(f"    {name}：{s} 分{tag}")
    print()


# ═══════════════════════════════════════════════════════════════════════
# 模式三：Death by AI
# ═══════════════════════════════════════════════════════════════════════

async def run_death_by_ai(user_id: str):
    """
    Death by AI — 生存模式
    AI出生存场景，你提交方案，AI裁判判生死。5轮，看存活率。
    """
    survived = 0
    total_rounds = 5

    print(f"\n  {BOLD}◆ Death by AI — 生存模式{R}")
    print(f"  {GRAY}5个场景，每次提交你的生存方案，AI裁判决定你的命运。{R}\n")

    scenarios = random.sample(SURVIVAL_BANK, min(total_rounds, len(SURVIVAL_BANK)))
    if len(scenarios) < total_rounds:
        scenarios += random.choices(SURVIVAL_BANK, k=total_rounds - len(scenarios))

    for rnd, scenario in enumerate(scenarios, 1):
        _div()
        print(f"  {BOLD}场景 {rnd} / {total_rounds}{R}\n")
        print(f"  {RED}{scenario}{R}\n")

        plan = input("  你的方案：").strip()
        if not plan:
            plan = "什么都不做，等待奇迹。"

        print(f"\n  {GRAY}裁判评估中……{R}")
        result, verdict = await _judge_survival(scenario, plan)

        _div(30)
        if result == "SURVIVED":
            survived += 1
            print(f"\n  {GRN}{BOLD}✓ SURVIVED{R}\n")
        else:
            print(f"\n  {RED}{BOLD}✗ PERISHED{R}\n")

        print(f"  {CYAN}{verdict}{R}\n")
        print(f"  {GRAY}存活：{survived}/{rnd}{R}")

    # 最终结果
    _div()
    rate = survived / total_rounds
    print(f"\n  {BOLD}◆ 最终存活率：{survived}/{total_rounds}{R}")
    if rate == 1.0:
        comment = "你是天生的生存主义者。"
    elif rate >= 0.8:
        comment = "很强，绝大多数人活不了这么久。"
    elif rate >= 0.6:
        comment = "中等水平，至少你活过了大多数场景。"
    elif rate >= 0.4:
        comment = "你死得很有创意。"
    else:
        comment = "AI建议你不要独自去野外。"
    print(f"  {GRAY}{comment}{R}\n")


# ═══════════════════════════════════════════════════════════════════════
# 模式四：Imposter
# ═══════════════════════════════════════════════════════════════════════

IMPOSTER_CATEGORIES = [
    "东京美食", "科幻电影", "运动项目", "常见动物", "中国城市",
    "家用电器", "编程语言", "世界名山", "社交媒体平台", "颜色",
]


async def run_imposter(user_id: str):
    """
    Imposter — 卧底游戏
    AI生成密词，三人中随机一人是卧底（不知道密词），
    大家轮流给一个提示词，最后投票找卧底。
    3局，卧底成功混过去得2分，找出卧底的人得1分。
    """
    scores = {"你": 0, LIN_XIAO.name: 0, CHEN_YUAN.name: 0}
    total_rounds = 3

    print(f"\n  {BOLD}◆ Imposter — 卧底游戏{R}")
    print(f"  {GRAY}三人中有一个卧底不知道密词。大家给提示，投票找出卧底。{R}\n")

    for rnd in range(1, total_rounds + 1):
        _div()
        category = random.choice(IMPOSTER_CATEGORIES)
        secret_word, _ = await _generate_imposter_word(category)

        # 随机指定卧底
        imposter = random.choice(["你", LIN_XIAO.name, CHEN_YUAN.name])
        players = ["你", LIN_XIAO.name, CHEN_YUAN.name]
        random.shuffle(players)

        print(f"  {BOLD}第 {rnd} 局 / {total_rounds}{R}")
        print(f"  类别：{BOLD}{category}{R}\n")

        if imposter == "你":
            print(f"  {RED}{BOLD}你是卧底！{R}{RED} 你不知道密词，试着混进去。{R}\n")
        else:
            print(f"  {GRN}密词：{BOLD}{secret_word}{R}{GRN}（不要说出来）{R}\n")

        # 收集提示词
        clues = {}
        print("  每人给一个提示词：\n")

        for player in players:
            if player == "你":
                if imposter == "你":
                    hint = input(f"  你的提示词（你不知道密词，试着蒙）：").strip()
                else:
                    hint = input(f"  你的提示词（暗示密词但不说出来）：").strip()
                clues["你"] = hint if hint else "..."
            elif player == LIN_XIAO.name:
                if imposter == LIN_XIAO.name:
                    clues[LIN_XIAO.name] = await _ai_bluff_clue(LIN_XIAO, category)
                else:
                    clues[LIN_XIAO.name] = await _ai_give_clue(LIN_XIAO, secret_word, category)
                print(f"  {YEL}{LIN_XIAO.name}：{clues[LIN_XIAO.name]}{R}")
            else:
                if imposter == CHEN_YUAN.name:
                    clues[CHEN_YUAN.name] = await _ai_bluff_clue(CHEN_YUAN, category)
                else:
                    clues[CHEN_YUAN.name] = await _ai_give_clue(CHEN_YUAN, secret_word, category)
                print(f"  {MAG}{CHEN_YUAN.name}：{clues[CHEN_YUAN.name]}{R}")

        # 显示所有提示
        _div(30)
        print(f"  所有提示词：")
        for p, c in clues.items():
            print(f"    {p}：{BOLD}{c}{R}")
        print()

        # 投票
        if imposter != "你":
            # 人类投票
            print(f"  谁是卧底？")
            for i, p in enumerate([LIN_XIAO.name, CHEN_YUAN.name], 1):
                print(f"  {i}  {p}")
            while True:
                vote = input("\n  你投（1/2）：").strip()
                if vote in ("1", "2"):
                    voted = [LIN_XIAO.name, CHEN_YUAN.name][int(vote) - 1]
                    break

            # 揭示
            _div(30)
            print(f"  {GRAY}密词是：{BOLD}{secret_word}{R}")
            print(f"  {GRAY}卧底是：{BOLD}{imposter}{R}\n")

            if voted == imposter:
                scores["你"] += 1
                print(f"  {GRN}你找到卧底了！+1分{R}")
            else:
                scores[imposter] += 2
                print(f"  {RED}没找到。{imposter} 成功混过去了！{imposter}+2分{R}")
        else:
            # AI投票找你
            votes_against_you = 0
            for partner in [LIN_XIAO, CHEN_YUAN]:
                # AI判断谁是卧底
                resp = await client.chat.completions.create(
                    model=ai_model(),
                    messages=[{
                        "role": "user",
                        "content": f"""密词：{secret_word}，类别：{category}
三个提示词：{dict(clues)}
哪个提示词最不像真的知道密词的人给的？
只输出名字：{"你" if clues["你"] else "？"}、{LIN_XIAO.name}、{CHEN_YUAN.name}"""
                    }],
                    max_tokens=10,
                    temperature=0,
                )
                voted_by_ai = resp.choices[0].message.content.strip()
                if "你" in voted_by_ai:
                    votes_against_you += 1

            _div(30)
            print(f"  {GRAY}密词是：{BOLD}{secret_word}{R}")
            print(f"  {GRAY}你是卧底！{R}\n")
            if votes_against_you >= 1:
                print(f"  {RED}AI发现你了（{votes_against_you}/2票投给你）。你没混过去。{R}")
            else:
                scores["你"] += 2
                print(f"  {GRN}你成功混过去了！AI没有找到你。你+2分{R}")

        score_str = "  ".join(f"{n} {s}分" for n, s in scores.items())
        print(f"\n  {GRAY}积分：{score_str}{R}\n")

    # 最终
    _div()
    winner = max(scores, key=scores.get)
    print(f"\n  {BOLD}◆ 最终积分{R}")
    for name, s in scores.items():
        tag = f"  {GRN}← 赢了{R}" if name == winner else ""
        print(f"    {name}：{s} 分{tag}")
    print()

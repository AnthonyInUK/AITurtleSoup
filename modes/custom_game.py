"""
自定义游戏模式
玩家用自然语言描述规则 → AI验证可行性并结构化 → 配置参与者（AI角色或真人）→ AI裁判主持游戏
"""

import asyncio
import json
import random
from dataclasses import dataclass, field
from game.ai_config import ai_model, make_client
from modes.characters import LIN_XIAO, CHEN_YUAN

client = make_client()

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
    print(f"\n  {CYAN}{BOLD}裁判：{R}{CYAN}{text}{R}\n")


def _say(name, text, color=YEL):
    print(f"\n  {color}{BOLD}{name}：{R}{color}{text}{R}\n")


# ── 玩家数据结构 ─────────────────────────────────────────────────────────────

@dataclass
class Player:
    name: str
    is_human: bool
    personality: str = ""      # AI角色的性格描述
    is_preset: bool = False    # 是否是林晓/陈远这样的预设角色


PRESET_AI = {
    LIN_XIAO.name: LIN_XIAO,
    CHEN_YUAN.name: CHEN_YUAN,
}


# ── 规则验证 ─────────────────────────────────────────────────────────────────

async def validate_rules(rule_text: str) -> dict:
    """
    AI分析用户输入的规则，判断可行性，返回结构化规则定义。
    返回：
    {
        "viable": bool,
        "issues": ["问题1"],          # 如果不可行，指出哪里有问题
        "suggestions": ["建议1"],     # 可行但可以优化
        "game": {
            "name": "游戏名",
            "description": "一句话",
            "turn_structure": "轮流/同时/自由",
            "player_action": "每轮玩家需要做什么（一句话）",
            "judge_criteria": "裁判用什么标准评判每个动作",
            "win_condition": "怎么判断游戏结束和胜负",
            "state_to_track": ["需要记录的状态，如已用过的词、当前分数"]
        }
    }
    """
    resp = await client.chat.completions.create(
        model=ai_model(),
        messages=[{
            "role": "system",
            "content": """你是一个游戏设计分析师，专门评估玩家自定义的游戏规则是否可行。

判断标准：
1. 有明确的玩家行动（每轮每人做什么）
2. 有可判断的胜负或结束条件
3. AI能担任裁判（判断动作是否符合规则）
4. 不需要物理道具或复杂外部条件

输出JSON：
{
  "viable": true或false,
  "issues": ["不可行的原因（如果viable=false）"],
  "suggestions": ["可行但建议改进的地方"],
  "game": {
    "name": "游戏名",
    "description": "一句话描述玩法",
    "turn_structure": "轮流/同时/自由",
    "player_action": "每轮玩家具体做什么",
    "judge_criteria": "裁判评判每个动作的标准",
    "win_condition": "游戏结束条件和胜负判断",
    "state_to_track": ["需要记录哪些状态"]
  }
}"""
        }, {
            "role": "user",
            "content": f"玩家描述的规则：\n{rule_text}",
        }],
        max_tokens=400,
        temperature=0.3,
        response_format={"type": "json_object"},
    )
    try:
        return json.loads(resp.choices[0].message.content)
    except Exception:
        return {"viable": False, "issues": ["规则解析失败，请重新描述。"], "suggestions": [], "game": {}}


# ── AI玩家生成动作 ────────────────────────────────────────────────────────────

async def ai_player_act(player: Player, game_def: dict, game_state: dict, history: list[str]) -> str:
    """
    AI玩家根据规则和当前游戏状态生成一个动作。
    """
    if player.is_preset and player.name in PRESET_AI:
        partner = PRESET_AI[player.name]
        persona = f"你是{partner.name}，{partner.identity}。\n{partner.worldview[:200]}"
    else:
        persona = f"你是{player.name}。{player.personality}"

    history_text = "\n".join(history[-6:]) if history else "游戏刚开始"

    resp = await client.chat.completions.create(
        model=ai_model(),
        messages=[{
            "role": "system",
            "content": f"""{persona}

你正在参与一个游戏：{game_def.get('name', '自定义游戏')}
规则：{game_def.get('player_action', '')}
当前状态：{json.dumps(game_state, ensure_ascii=False)}

根据你的个性和游戏规则，给出你这一轮的行动。
直接说你的行动内容，不要解释，不要说"我选择"。
行动要简洁（1-2句话），要符合你的性格。"""
        }, {
            "role": "user",
            "content": f"最近的对话记录：\n{history_text}\n\n现在轮到你了，你的行动：",
        }],
        max_tokens=150,
        temperature=0.9,
    )
    return resp.choices[0].message.content.strip()


# ── AI裁判评判 ───────────────────────────────────────────────────────────────

async def referee_judge(game_def: dict, game_state: dict,
                        player_name: str, action: str,
                        history: list[str]) -> dict:
    """
    AI裁判评判一个玩家的动作，返回：
    {
        "valid": bool,
        "commentary": "裁判点评",
        "state_updates": {"key": "value"},   # 需要更新的状态
        "game_over": bool,
        "winner": "赢家名字或null",
        "reason": "游戏结束原因"
    }
    """
    history_text = "\n".join(history[-8:]) if history else "无"

    resp = await client.chat.completions.create(
        model=ai_model(),
        messages=[{
            "role": "system",
            "content": f"""你是游戏裁判，负责判断玩家动作是否符合规则。

游戏：{game_def.get('name', '')}
玩家每轮做什么：{game_def.get('player_action', '')}
评判标准：{game_def.get('judge_criteria', '')}
胜负条件：{game_def.get('win_condition', '')}
需要追踪的状态：{game_def.get('state_to_track', [])}

输出JSON：
{{
  "valid": true或false,
  "commentary": "裁判点评（1-2句，有点意思，不要太严肃）",
  "state_updates": {{}},
  "game_over": true或false,
  "winner": "赢家名字或null",
  "reason": "游戏结束原因（如果game_over=true）"
}}"""
        }, {
            "role": "user",
            "content": f"""当前状态：{json.dumps(game_state, ensure_ascii=False)}
历史记录：{history_text}

{player_name}的行动：{action}

裁判判决：""",
        }],
        max_tokens=200,
        temperature=0.6,
        response_format={"type": "json_object"},
    )
    try:
        return json.loads(resp.choices[0].message.content)
    except Exception:
        return {
            "valid": True, "commentary": "裁判沉默了一下，允许这个行动。",
            "state_updates": {}, "game_over": False, "winner": None, "reason": ""
        }


# ── 配置参与者 ───────────────────────────────────────────────────────────────

def setup_players(user_name: str) -> list[Player]:
    """引导玩家配置参与者列表。"""
    players = [Player(name=user_name, is_human=True)]

    print(f"\n  {BOLD}配置参与者{R}")
    print(f"  {GRAY}可以添加：预设AI角色（林晓/陈远）、自定义AI角色、真人玩家{R}")
    print(f"  {GRAY}至少再加1个参与者，最多8人。输入空行结束。{R}\n")

    while len(players) < 8:
        print(f"  已有参与者：{', '.join(p.name for p in players)}")
        raw = input("  添加参与者（输入名字，或直接回车结束）：").strip()
        if not raw:
            if len(players) >= 2:
                break
            print(f"  {RED}至少需要2个参与者。{R}")
            continue

        name = raw

        # 检查是否是预设角色
        if name in PRESET_AI:
            players.append(Player(name=name, is_human=False, is_preset=True))
            print(f"  {GRN}已添加预设AI角色：{name}{R}\n")
            continue

        # 判断是AI还是真人
        kind = input(f"  {name} 是AI还是真人？（ai/人）：").strip().lower()
        if kind in ("ai", "a", "机器人", "机"):
            personality = input(f"  {name} 的性格（一句话，可空）：").strip()
            players.append(Player(name=name, is_human=False, personality=personality or "普通玩家"))
            print(f"  {GRN}已添加AI角色：{name}{R}\n")
        else:
            players.append(Player(name=name, is_human=True))
            print(f"  {GRN}已添加真人玩家：{name}（轮到Ta时由Ta输入）{R}\n")

    return players


# ── 主流程 ───────────────────────────────────────────────────────────────────

async def run_custom_game(user_id: str):
    """自定义游戏主流程。"""

    print(f"\n  {BOLD}◆ 自定义游戏{R}")
    print(f"  {GRAY}用自然语言描述你的游戏规则，AI来判断能不能玩，然后帮你主持。{R}\n")
    print(f"  {GRAY}示例规则：{R}")
    print(f"  {GRAY}  - 每人说一个词，不能和前面任何词重复，重复的人输{R}")
    print(f"  {GRAY}  - 每人讲一个两句话恐怖故事，大家投票谁的最吓人{R}")
    print(f"  {GRAY}  - 轮流加一句话接故事，谁让故事合理结束谁输{R}\n")

    # ── 第一步：输入规则 ────────────────────────────────────────────────────
    while True:
        print("  描述你的游戏规则（可以多行，输入空行结束）：")
        lines = []
        while True:
            line = input("  ").strip()
            if not line:
                break
            lines.append(line)
        rule_text = "\n".join(lines).strip()

        if not rule_text:
            print(f"  {RED}请输入规则。{R}\n")
            continue

        # ── 第二步：AI验证 ───────────────────────────────────────────────────
        print(f"\n  {GRAY}分析规则可行性……{R}")
        result = await validate_rules(rule_text)

        if not result.get("viable", False):
            _div(30)
            print(f"  {RED}{BOLD}规则不可行{R}\n")
            for issue in result.get("issues", []):
                print(f"  {RED}• {issue}{R}")
            print()
            retry = input("  重新描述规则？（y/n）：").strip().lower()
            if retry == "n":
                return
            print()
            continue

        # 可行，显示解析结果
        game_def = result.get("game", {})
        _div()
        print(f"  {GRN}{BOLD}规则可行 ✓{R}\n")
        print(f"  {BOLD}游戏名：{R}{game_def.get('name', '自定义游戏')}")
        print(f"  {BOLD}玩法：{R}{game_def.get('description', '')}")
        print(f"  {BOLD}每轮动作：{R}{game_def.get('player_action', '')}")
        print(f"  {BOLD}胜负条件：{R}{game_def.get('win_condition', '')}")

        if result.get("suggestions"):
            print(f"\n  {GRAY}建议：{R}")
            for s in result["suggestions"]:
                print(f"  {GRAY}• {s}{R}")

        print()
        confirm = input("  用这个规则开始？（y/修改规则输入n）：").strip().lower()
        if confirm != "n":
            break
        print()

    # ── 第三步：配置参与者 ─────────────────────────────────────────────────
    _div()
    players = setup_players(user_id)

    turn_structure = game_def.get("turn_structure", "轮流")
    max_rounds = 20  # 防止无限循环

    # ── 第四步：游戏开始 ──────────────────────────────────────────────────
    _div()
    game_state: dict = {"round": 0, "scores": {p.name: 0 for p in players}, "history_summary": ""}
    history: list[str] = []
    player_order = players[:]

    _host(f"游戏开始！{game_def.get('name', '自定义游戏')}\n  规则：{game_def.get('player_action', '')}\n  {game_def.get('win_condition', '')}")

    round_num = 0
    while round_num < max_rounds:
        round_num += 1
        game_state["round"] = round_num

        if turn_structure == "同时":
            # 所有人同时行动
            _div(30)
            print(f"  {BOLD}第 {round_num} 轮 — 同时行动{R}\n")
            actions = {}

            # 收集所有人行动
            human_inputs = {}
            ai_tasks = {}

            for player in player_order:
                if player.is_human:
                    action = input(f"  {GRN}{player.name}，你的行动：{R}").strip()
                    human_inputs[player.name] = action or "（沉默）"
                else:
                    ai_tasks[player.name] = player

            # 并行AI行动
            if ai_tasks:
                ai_results = await asyncio.gather(*[
                    ai_player_act(p, game_def, game_state, history)
                    for p in ai_tasks.values()
                ])
                for name, result in zip(ai_tasks.keys(), ai_results):
                    actions[name] = result

            actions.update(human_inputs)

            # 显示所有人的行动
            for player in player_order:
                color = GRN if player.is_human else (YEL if player.name == LIN_XIAO.name else MAG)
                _say(player.name, actions[player.name], color=color)
                history.append(f"{player.name}：{actions[player.name]}")

            # 裁判对整轮评判
            combined_action = "；".join(f"{n}：{a}" for n, a in actions.items())
            judgment = await referee_judge(game_def, game_state, "所有玩家", combined_action, history)

        else:
            # 轮流行动
            for player in player_order:
                _div(30)
                print(f"  {BOLD}第 {round_num} 轮 — {player.name} 的回合{R}\n")

                if player.is_human:
                    action = input(f"  {GRN}{player.name}，你的行动：{R}").strip()
                    action = action or "（跳过）"
                else:
                    print(f"  {GRAY}{player.name} 思考中……{R}")
                    action = await ai_player_act(player, game_def, game_state, history)
                    color = YEL if player.name == LIN_XIAO.name else MAG
                    _say(player.name, action, color=color)

                history.append(f"{player.name}：{action}")

                # 裁判判决
                judgment = await referee_judge(game_def, game_state, player.name, action, history)
                _host(judgment.get("commentary", ""))

                # 更新状态
                updates = judgment.get("state_updates", {})
                game_state.update(updates)

                if judgment.get("game_over"):
                    break

            if judgment.get("game_over"):
                break

        # 同时模式的状态更新
        if turn_structure == "同时":
            _host(judgment.get("commentary", ""))
            game_state.update(judgment.get("state_updates", {}))
            if judgment.get("game_over"):
                break

        # 询问是否继续
        if round_num % 3 == 0 and not judgment.get("game_over"):
            cont = input(f"\n  {GRAY}继续？（Enter继续 / q退出）：{R}").strip().lower()
            if cont == "q":
                break

    # ── 游戏结束 ──────────────────────────────────────────────────────────
    _div()
    if judgment.get("game_over") and judgment.get("winner"):
        winner = judgment["winner"]
        reason = judgment.get("reason", "")
        print(f"\n  {BOLD}{GRN}游戏结束！{R}")
        print(f"  {BOLD}赢家：{winner}{R}")
        if reason:
            print(f"  {GRAY}{reason}{R}")
    else:
        print(f"\n  {BOLD}游戏结束。{R}")
        scores = game_state.get("scores", {})
        if any(v != 0 for v in scores.values()):
            print(f"\n  最终积分：")
            for name, s in sorted(scores.items(), key=lambda x: -x[1]):
                print(f"    {name}：{s}")
    print()

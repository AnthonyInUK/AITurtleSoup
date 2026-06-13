"""
游戏引擎 — 纯调度层，不含任何模式逻辑。
所有模式逻辑在 web/modes/ 下各自的文件里。
"""

from web.modes import get_mode, list_modes, REGISTRY

# 供 app.py 直接导入
__all__ = ["MODES", "get_mode", "init_game_state", "apply_move",
           "round_complete", "process_round"]

# 供 app.py 直接导入
MODES = {k: {"key": k, "name": cls.name, "rounds": cls.rounds, "desc": cls.desc}
         for k, cls in REGISTRY.items()}


# ── 初始化 ────────────────────────────────────────────────────────────────────

async def init_game_state(mode_key: str) -> dict:
    """创建房间时调用：生成第 1 轮 + 模式专属初始状态。"""
    mode = get_mode(mode_key)
    first_round = await mode.gen_first_round()

    # 卧底需要异步生成词对
    extra = {}
    if hasattr(mode, "setup"):
        extra = await mode.setup()

    return {
        "mode": mode_key,
        "rounds": [first_round],
        "current_round": 0,
        "max_rounds": mode.rounds,
        "scores": {"p1": 0, "p2": 0},
        "status": "playing",
        **extra,
    }


# ── 提交动作 ──────────────────────────────────────────────────────────────────

def apply_move(game_state: dict, user_role: str, move: str) -> dict:
    """将玩家的动作写入当前轮，返回更新后的 game_state。"""
    ri = game_state["current_round"]
    r = game_state["rounds"][ri]
    mode_key = game_state["mode"]

    if mode_key == "casual":
        r[f"{user_role}_choice"] = move
    elif mode_key == "predict":
        r[f"{user_role}_choice"] = move
    elif mode_key == "death_by_ai":
        if isinstance(move, dict):
            r[f"{user_role}_choice"] = move.get("choice")
            r[f"{user_role}_answer"] = move.get("answer", "")
        else:
            r[f"{user_role}_answer"] = move
    elif mode_key == "imposter":
        if r["type"] == "imposter_clue":
            r[f"{user_role}_clue"] = move
        else:
            r[f"{user_role}_guess"] = move
    elif mode_key == "turtle_soup":
        if r["type"] == "turtle_question":
            r[f"{user_role}_q"] = move
        else:
            r[f"{user_role}_guess"] = move

    game_state["rounds"][ri] = r
    return game_state


def round_complete(game_state: dict) -> bool:
    """判断当前轮双方是否都已提交。"""
    ri = game_state["current_round"]
    r = game_state["rounds"][ri]
    mode_key = game_state["mode"]

    if mode_key == "casual":
        return r["p1_choice"] is not None and r["p2_choice"] is not None
    elif mode_key == "predict":
        return r["p1_choice"] is not None and r["p2_choice"] is not None
    elif mode_key == "death_by_ai":
        return (r.get("p1_answer") is not None and r.get("p1_choice") is not None and
                r.get("p2_answer") is not None and r.get("p2_choice") is not None)
    elif mode_key == "imposter":
        if r["type"] == "imposter_clue":
            return r["p1_clue"] is not None and r["p2_clue"] is not None
        else:
            return r["p1_guess"] is not None and r["p2_guess"] is not None
    elif mode_key == "turtle_soup":
        if r["type"] == "turtle_question":
            return r.get("p1_q") is not None and r.get("p2_q") is not None
        else:
            return r.get("p1_guess") is not None and r.get("p2_guess") is not None
    return False


# ── 结算 + 推进 ───────────────────────────────────────────────────────────────

async def process_round(game_state: dict, p1_name: str, p2_name: str) -> dict:
    """
    1. 结算当前轮
    2. 更新分数
    3. 判断游戏是否结束
    4. 如果还有下一轮，动态生成下一轮题目
    """
    mode = get_mode(game_state["mode"])
    ri = game_state["current_round"]
    r = game_state["rounds"][ri]

    # 结算
    r = await mode.process_round(r, p1_name, p2_name)
    game_state["rounds"][ri] = r
    game_state["scores"] = mode.update_scores(game_state["scores"], r)

    # 卧底最终轮：额外裁判
    if game_state["mode"] == "imposter" and r["type"] == "imposter_guess":
        verdict = await mode.judge_final(game_state, p1_name, p2_name)
        game_state["final_verdict"] = verdict
        winner = "p2" if verdict["imposter_role"] == "p1" else "p1"
        if verdict["imposter_wins"]:
            winner = verdict["imposter_role"]
        game_state["scores"][winner] += 1

    # 推进
    next_ri = ri + 1
    if next_ri >= game_state["max_rounds"]:
        game_state["status"] = "done"
    else:
        game_state["current_round"] = next_ri
        # 把历史题目/场景注入 prev，供各模式避免重复
        r_ctx = dict(r)
        r_ctx["_past_questions"] = [
            rd.get("question") or rd.get("scenario", "")
            for rd in game_state["rounds"]
            if rd.get("question") or rd.get("scenario")
        ]
        next_round = await mode.gen_next_round(r_ctx, p1_name, p2_name)
        game_state["rounds"].append(next_round)

    return game_state

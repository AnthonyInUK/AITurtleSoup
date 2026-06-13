"""
结果卡生成器 — 分析游戏数据，判定关系类型，模版生成个性化点评（无 AI 调用，即时返回）。
"""

ARCHETYPES: dict[str, dict] = {
    "mirror": {
        "name": "镜中人",
        "emoji": "🪞",
        "color": "#4a9eff",
        "tagline": "你们像是同一个人的两面",
        "share_hook": "想法惊人地一致——是同类人才有的默契",
        # {matches} {total} {diffs} {p1} {p2}
        "comment_tpl": "{matches}/{total} 道想法一样，剩下那 {diffs} 道才是真正有意思的地方",
    },
    "dangerous": {
        "name": "危险的默契",
        "emoji": "⚡",
        "color": "#f59e0b",
        "tagline": "想法相似，却会在关键时刻算计对方",
        "share_hook": "了解对方，所以才更敢背刺",
        # {defections} {coops} {p1} {p2}
        "comment_tpl": "{defections} 次选择了背刺，说明对对方了解得足够深",
    },
    "complement": {
        "name": "互补磁场",
        "emoji": "🧲",
        "color": "#10b981",
        "tagline": "不是同一种人，却选择相互托付",
        "share_hook": "差异刚好能补上彼此的盲区",
        # {matches} {total} {diffs}
        "comment_tpl": "分歧有 {diffs} 道，但差异刚好能互补",
    },
    "independent": {
        "name": "独立星球",
        "emoji": "🌑",
        "color": "#94a3b8",
        "tagline": "各有轨道，偶尔交汇，刚刚好",
        "share_hook": "不需要一致，也能相处",
        # {diffs} {total}
        "comment_tpl": "{diffs}/{total} 道立场相反，各有各的轨道",
    },
    "reader": {
        "name": "读心者",
        "emoji": "🔮",
        "color": "#9b59ff",
        "tagline": "你看得懂 ta，ta 看不透你",
        "share_hook": "一方永远比另一方更懂对方",
        # {better} {worse} {better_score} {worse_score}
        "comment_tpl": "{better} 猜对了 {better_score} 次，{worse} 只猜对了 {worse_score} 次",
    },
    "mystery": {
        "name": "永远的谜",
        "emoji": "🌫️",
        "color": "#64748b",
        "tagline": "了解越深，对方越像一个谜",
        "share_hook": "每次都以为猜到了，其实没有",
        # {p1_score} {p2_score} {total}
        "comment_tpl": "双方都没猜准，{p1} {p1_score} 分 · {p2} {p2_score} 分",
    },
    "strategist": {
        "name": "博弈知己",
        "emoji": "♟️",
        "color": "#ef4444",
        "tagline": "知道对方在想什么，才敢下这步棋",
        "share_hook": "你们之间有种清醒的博弈感",
        # {defections}
        "comment_tpl": "{defections} 次背刺——不是不信任，是算得太清楚",
    },
    "survivor": {
        "name": "共生体",
        "emoji": "🫂",
        "color": "#06b6d4",
        "tagline": "危机来临时，你们选择站在一起",
        "share_hook": "真正的信任在压力下才看得见",
        # {coops} {total}
        "comment_tpl": "{coops} 轮都选了合作，压力下还是信任对方",
    },
    "detective": {
        "name": "侦探搭档",
        "emoji": "🔍",
        "color": "#f59e0b",
        "tagline": "你们用不同的问题，拼出了同一个答案",
        "share_hook": "思路不同，却能互相补充盲区",
        # {p1_score} {p2_score} {p1} {p2}
        "comment_tpl": "{p1} 猜中 {p1_score} 分，{p2} 猜中 {p2_score} 分",
    },
    "lone_thinker": {
        "name": "独行侦探",
        "emoji": "🕵️",
        "color": "#94a3b8",
        "tagline": "一个人看透了，另一个还在迷雾里",
        "share_hook": "同样的信息，判断力差距很大",
        # {better} {better_score} {worse} {worse_score}
        "comment_tpl": "{better} 猜中 {better_score} 分，{worse} 只有 {worse_score} 分",
    },
}


def _determine_archetype(game_state: dict) -> str:
    mode = game_state["mode"]
    rounds = game_state["rounds"]
    scores = game_state["scores"]
    max_rounds = max(game_state["max_rounds"], 1)

    if mode == "casual":
        matches = sum(1 for r in rounds if r.get("result") == "match")
        rate = matches / max_rounds
        if rate >= 0.71:
            return "mirror"
        elif rate >= 0.43:
            return "complement"
        else:
            return "independent"

    elif mode == "predict":
        best = max(scores["p1"], scores["p2"])
        if best / max_rounds >= 0.6:
            return "reader"
        else:
            return "mystery"

    elif mode == "death_by_ai":
        defections = sum(
            1 for r in rounds
            if r.get("outcome") in ("p1_defect", "p2_defect")
        )
        survived_coops = sum(
            1 for r in rounds
            if r.get("outcome") == "both_cooperate"
            and r.get("coop_result") == "survived"
        )
        if defections >= 2:
            return "strategist"
        elif survived_coops >= 2:
            return "survivor"
        elif defections == 1:
            return "dangerous"
        else:
            return "complement"  # 全部竞争但没有背刺

    elif mode == "imposter":
        fv = game_state.get("final_verdict", {})
        if fv.get("imposter_wins"):
            return "dangerous"
        else:
            return "reader"

    elif mode == "turtle_soup":
        guess_round = next((r for r in rounds if r.get("type") == "turtle_guess"), None)
        if not guess_round:
            return "detective"
        p1s = guess_round.get("p1_score", 0) or 0
        p2s = guess_round.get("p2_score", 0) or 0
        if abs(p1s - p2s) <= 15:
            return "detective"
        else:
            return "lone_thinker"

    return "complement"


def _build_stats(game_state: dict, p1_name: str, p2_name: str) -> dict:
    mode = game_state["mode"]
    rounds = game_state["rounds"]
    scores = game_state["scores"]
    max_rounds = game_state["max_rounds"]

    if mode == "casual":
        matches = sum(1 for r in rounds if r.get("result") == "match")
        return {
            "label": "价值观共鸣",
            "value": f"{matches}/{max_rounds}",
            "sub": "道题想法一致",
        }

    elif mode == "predict":
        p1, p2 = scores["p1"], scores["p2"]
        if p1 > p2:
            who = f"{p1_name} 更懂对方"
        elif p2 > p1:
            who = f"{p2_name} 更懂对方"
        else:
            who = "势均力敌"
        return {
            "label": "理解深度",
            "value": f"{p1}:{p2}",
            "sub": who,
        }

    elif mode == "death_by_ai":
        defections = sum(
            1 for r in rounds
            if r.get("outcome") in ("p1_defect", "p2_defect")
        )
        coops = sum(
            1 for r in rounds if r.get("outcome") == "both_cooperate"
        )
        return {
            "label": "信任指数",
            "value": f"{coops}/{max_rounds}",
            "sub": f"轮合作 · {defections} 次背刺",
        }

    elif mode == "imposter":
        fv = game_state.get("final_verdict", {})
        return {
            "label": "隐藏能力",
            "value": "成功" if fv.get("imposter_wins") else "失败",
            "sub": f"卧底 {fv.get('imposter_name', '?')} 最终",
        }

    elif mode == "turtle_soup":
        guess_round = next((r for r in rounds if r.get("type") == "turtle_guess"), None)
        if guess_round:
            p1s = guess_round.get("p1_score", 0) or 0
            p2s = guess_round.get("p2_score", 0) or 0
            return {
                "label": "推理准确度",
                "value": f"{p1s}:{p2s}",
                "sub": "猜题得分",
            }

    return {}


def _build_comment(archetype_key: str, game_state: dict, p1_name: str, p2_name: str) -> str:
    """模版填字，无 AI 调用，即时返回。"""
    tpl = ARCHETYPES[archetype_key]["comment_tpl"]
    mode = game_state["mode"]
    rounds = game_state["rounds"]
    scores = game_state["scores"]
    total = game_state["max_rounds"]

    if mode == "casual":
        matches = sum(1 for r in rounds if r.get("result") == "match")
        diffs = total - matches
        return tpl.format(matches=matches, total=total, diffs=diffs, p1=p1_name, p2=p2_name)

    elif mode == "predict":
        p1s, p2s = scores["p1"], scores["p2"]
        if p1s >= p2s:
            better, worse, bs, ws = p1_name, p2_name, p1s, p2s
        else:
            better, worse, bs, ws = p2_name, p1_name, p2s, p1s
        return tpl.format(better=better, worse=worse, better_score=bs, worse_score=ws,
                          p1=p1_name, p2=p2_name, p1_score=p1s, p2_score=p2s, total=total)

    elif mode == "death_by_ai":
        defections = sum(1 for r in rounds if r.get("outcome") in ("p1_defect", "p2_defect"))
        coops = sum(1 for r in rounds if r.get("outcome") == "both_cooperate")
        return tpl.format(defections=defections, coops=coops, total=total, p1=p1_name, p2=p2_name)

    elif mode == "imposter":
        fv = game_state.get("final_verdict", {})
        imposter = fv.get("imposter_name", "?")
        result = "成功欺骗" if fv.get("imposter_wins") else "被看穿了"
        return f"卧底 {imposter} 最终{result}"

    elif mode == "turtle_soup":
        guess_round = next((r for r in rounds if r.get("type") == "turtle_guess"), None)
        if guess_round:
            p1s = guess_round.get("p1_score", 0) or 0
            p2s = guess_round.get("p2_score", 0) or 0
            if abs(p1s - p2s) <= 15:
                return tpl.format(p1=p1_name, p2=p2_name, p1_score=p1s, p2_score=p2s)
            better, bs = (p1_name, p1s) if p1s >= p2s else (p2_name, p2s)
            worse, ws  = (p2_name, p2s) if p1s >= p2s else (p1_name, p1s)
            return tpl.format(better=better, better_score=bs, worse=worse, worse_score=ws)

    return ""


def generate_card(game_state: dict, p1_name: str, p2_name: str) -> dict:
    archetype_key = _determine_archetype(game_state)
    archetype = ARCHETYPES[archetype_key]
    stats = _build_stats(game_state, p1_name, p2_name)
    comment = _build_comment(archetype_key, game_state, p1_name, p2_name)

    mode = game_state["mode"]
    mode_display = {
        "casual":      "道德积分",
        "predict":     "预测对方",
        "death_by_ai": "Death by AI",
        "imposter":    "卧底",
        "turtle_soup": "海龟汤",
    }.get(mode, mode)

    return {
        "archetype_key": archetype_key,
        "archetype_name": archetype["name"],
        "archetype_emoji": archetype["emoji"],
        "archetype_color": archetype["color"],
        "tagline": archetype["tagline"],
        "share_hook": archetype["share_hook"],
        "ai_comment": comment,
        "stats": stats,
        "p1_name": p1_name,
        "p2_name": p2_name,
        "mode": mode,
        "mode_display": mode_display,
    }

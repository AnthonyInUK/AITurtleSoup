"""
海龟汤 — 横向思维生存游戏，6 轮。
- 轮 0-4：双方同时提问，AI 回答「是 / 否 / 与题无关」
- 轮 5：双方提交对完整真相的猜测，AI 评分 0-100
"""

import re
from .base import BaseMode, get_ai, MODEL


QUESTION_ROUNDS = 5   # 提问轮数
TOTAL_ROUNDS    = 6   # 含最终猜题轮


class TurtleSoupMode(BaseMode):
    key    = "turtle_soup"
    name   = "海龟汤"
    rounds = TOTAL_ROUNDS
    desc   = "一个奇怪的故事，5 次提问，猜出背后的真相"

    # ── 初始化 ────────────────────────────────────────────────────────────────

    async def gen_first_round(self) -> dict:
        ai = get_ai()
        resp = await ai.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content":
                "生成一道经典「海龟汤」横向思维题。\n"
                "严格按照以下格式输出（不加任何标题之外的内容）：\n"
                "表面故事：[2-3 句，描述一个奇怪、令人费解的情境，不解释原因]\n"
                "完整真相：[4-6 句，解释所有细节，逻辑自洽，出人意料但合理]\n"
                "要求：真相要有反转感，适合两个人一起猜，中文。"}],
            max_tokens=300, temperature=0.95,
        )
        text = resp.choices[0].message.content.strip()
        scenario, full_story = self._parse_puzzle(text)
        return self._make_question_round(scenario, full_story, 0, [])

    async def gen_next_round(self, prev: dict, p1_name: str, p2_name: str) -> dict:
        scenario   = prev["scenario"]
        full_story = prev["full_story"]
        qa_log     = prev.get("qa_log", [])

        # 最后一轮提问 → 生成猜题轮
        if prev.get("round_num", 0) >= QUESTION_ROUNDS - 1:
            return self._make_guess_round(scenario, full_story, qa_log)

        # 继续提问
        return self._make_question_round(
            scenario, full_story,
            prev.get("round_num", 0) + 1,
            qa_log,
        )

    # ── 结算 ──────────────────────────────────────────────────────────────────

    async def process_round(self, r: dict, p1_name: str, p2_name: str) -> dict:
        if r["type"] == "turtle_question":
            return await self._process_question(r, p1_name, p2_name)
        else:
            return await self._process_guess(r, p1_name, p2_name)

    async def _process_question(self, r: dict, p1_name: str, p2_name: str) -> dict:
        scenario   = r["scenario"]
        full_story = r["full_story"]
        qa_log     = r.get("qa_log", [])

        history_str = self._format_history(qa_log, p1_name, p2_name)

        ai = get_ai()

        async def answer_one(question: str, asker: str) -> str:
            resp = await ai.chat.completions.create(
                model=MODEL,
                messages=[{"role": "user", "content":
                    f"这是一道海龟汤题目。\n"
                    f"表面故事：{scenario}\n"
                    f"完整真相（你知道，玩家不知道）：{full_story}\n\n"
                    f"{history_str}"
                    f"{asker} 的提问：{question}\n\n"
                    "根据完整真相回答这个提问。\n"
                    "只能回答三种之一：是 / 否 / 与题无关\n"
                    "只输出这三个字之一，不加任何其他内容。"}],
                max_tokens=8, temperature=0.2,
            )
            raw = resp.choices[0].message.content.strip()
            if "无关" in raw:
                return "与题无关"
            if "是" in raw:
                return "是"
            return "否"

        import asyncio
        p1_a, p2_a = await asyncio.gather(
            answer_one(r["p1_q"], p1_name),
            answer_one(r["p2_q"], p2_name),
        )

        r["p1_a"] = p1_a
        r["p2_a"] = p2_a

        # 把这轮追加进 qa_log
        r["qa_log"] = qa_log + [{
            "p1_q": r["p1_q"], "p1_a": p1_a,
            "p2_q": r["p2_q"], "p2_a": p2_a,
        }]
        return r

    async def _process_guess(self, r: dict, p1_name: str, p2_name: str) -> dict:
        full_story = r["full_story"]
        qa_log     = r.get("qa_log", [])
        history_str = self._format_history(qa_log, p1_name, p2_name)

        ai = get_ai()

        async def score_one(guess: str, guesser: str) -> tuple[int, str]:
            resp = await ai.chat.completions.create(
                model=MODEL,
                messages=[{"role": "user", "content":
                    f"完整真相：{full_story}\n\n"
                    f"问答历史：\n{history_str}\n"
                    f"{guesser} 的猜测：{guess}\n\n"
                    "评估猜测与完整真相的吻合程度。\n"
                    "格式（严格两行）：\n"
                    "分数：[0-100 整数]\n"
                    "反馈：[10 字以内的点评]"}],
                max_tokens=60, temperature=0.5,
            )
            text = resp.choices[0].message.content.strip()
            score = 50
            feedback = ""
            for line in text.split("\n"):
                if line.startswith("分数"):
                    m = re.search(r"\d+", line)
                    if m:
                        score = min(100, max(0, int(m.group())))
                elif line.startswith("反馈"):
                    feedback = line.split("：", 1)[-1].strip()
            return score, feedback

        import asyncio
        (p1_score, p1_fb), (p2_score, p2_fb) = await asyncio.gather(
            score_one(r["p1_guess"], p1_name),
            score_one(r["p2_guess"], p2_name),
        )

        r["p1_score"]    = p1_score
        r["p2_score"]    = p2_score
        r["p1_feedback"] = p1_fb
        r["p2_feedback"] = p2_fb

        # 揭晓真相
        r["reveal"] = True
        return r

    def update_scores(self, scores: dict, r: dict) -> dict:
        if r["type"] != "turtle_guess":
            return scores
        if (r.get("p1_score") or 0) >= 60:
            scores["p1"] += 1
        if (r.get("p2_score") or 0) >= 60:
            scores["p2"] += 1
        return scores

    async def gen_ai_move(self, game_state: dict, ai_role: str) -> str:
        ri = game_state["current_round"]
        r  = game_state["rounds"][ri]
        scenario   = r["scenario"]
        full_story = r["full_story"]
        qa_log     = r.get("qa_log", [])

        human_role = "p1" if ai_role == "p2" else "p2"
        ai = get_ai()

        if r["type"] == "turtle_question":
            # AI 提一个还没问过的 yes/no 问题
            history_str = self._format_history(qa_log, "玩家1", "玩家2")
            resp = await ai.chat.completions.create(
                model=MODEL,
                messages=[{"role": "user", "content":
                    f"表面故事：{scenario}\n"
                    f"问答历史：\n{history_str}\n"
                    "根据已有线索，提一个「是 / 否」封闭式问题，帮助推理真相。\n"
                    "10 字以内，只输出问题本身。"}],
                max_tokens=40, temperature=0.9,
            )
            return resp.choices[0].message.content.strip()

        else:  # turtle_guess
            history_str = self._format_history(qa_log, "玩家1", "玩家2")
            resp = await ai.chat.completions.create(
                model=MODEL,
                messages=[{"role": "user", "content":
                    f"表面故事：{scenario}\n"
                    f"问答历史：\n{history_str}\n"
                    "根据所有线索，写下你对完整真相的猜测（3-5 句话）。"}],
                max_tokens=200, temperature=0.8,
            )
            return resp.choices[0].message.content.strip()

    # ── 工具方法 ──────────────────────────────────────────────────────────────

    @staticmethod
    def _parse_puzzle(text: str) -> tuple[str, str]:
        scenario = full_story = ""
        for line in text.split("\n"):
            if line.startswith("表面故事"):
                scenario = line.split("：", 1)[-1].strip()
            elif line.startswith("完整真相"):
                full_story = line.split("：", 1)[-1].strip()
        if not scenario:
            # 降级：把前半段当 scenario
            parts = text.split("\n\n", 1)
            scenario   = parts[0].strip()
            full_story = parts[1].strip() if len(parts) > 1 else "真相不明"
        return scenario, full_story

    @staticmethod
    def _format_history(qa_log: list, p1_name: str, p2_name: str) -> str:
        if not qa_log:
            return "（暂无问答记录）\n"
        lines = []
        for i, qa in enumerate(qa_log, 1):
            lines.append(f"第{i}轮：")
            lines.append(f"  {p1_name}：{qa['p1_q']} → {qa['p1_a']}")
            lines.append(f"  {p2_name}：{qa['p2_q']} → {qa['p2_a']}")
        return "\n".join(lines) + "\n"

    @staticmethod
    def _make_question_round(scenario: str, full_story: str,
                              round_num: int, qa_log: list) -> dict:
        return {
            "type":       "turtle_question",
            "scenario":   scenario,
            "full_story": full_story,
            "round_num":  round_num,
            "qa_log":     qa_log,
            "p1_q": None, "p2_q": None,
            "p1_a": None, "p2_a": None,
        }

    @staticmethod
    def _make_guess_round(scenario: str, full_story: str, qa_log: list) -> dict:
        return {
            "type":       "turtle_guess",
            "scenario":   scenario,
            "full_story": full_story,
            "qa_log":     qa_log,
            "p1_guess": None, "p2_guess": None,
            "p1_score": None, "p2_score": None,
            "p1_feedback": None, "p2_feedback": None,
            "reveal":     False,
        }

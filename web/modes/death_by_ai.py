"""
Death by AI — 囚徒困境生存模式，5 轮。
每轮双方同时做两个决定：
  1. 合作(cooperate) 或 竞争(compete)
  2. 写下逃脱方案

结果矩阵：
  双方合作 → AI 判断方案能否互补共存（可能双双淘汰）
  双方竞争 → AI 对比方案选一人存活（零和）
  一合一竞 → 竞争者自动存活，合作者被背刺
"""

import asyncio
from .base import BaseMode, get_ai, MODEL, too_similar


class DeathByAIMode(BaseMode):
    key = "death_by_ai"
    name = "Death by AI"
    rounds = 5
    desc = "合作还是背刺？囚徒困境中求生存"

    async def gen_first_round(self) -> dict:
        ai = get_ai()
        resp = await ai.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content":
                "生成一个极端生存困境场景，60 字以内，要有创意，可以荒诞，必须有具体细节。"
                "只输出场景描述。"}],
            max_tokens=120, temperature=0.95,
        )
        return self._make(resp.choices[0].message.content.strip())

    async def gen_next_round(self, prev: dict, p1_name: str, p2_name: str) -> dict:
        outcome = prev.get("outcome", "")
        if outcome == "both_cooperate":
            survived = prev.get("p1_verdict", "").startswith("存活")
            instruction = ("两人合作都活了，升级难度，生成更极端的场景。"
                           if survived else "两人合作也没活，换一个完全不同类型的挑战。")
        elif outcome == "both_compete":
            instruction = "两人相互竞争，生成需要更多信任判断的新场景。"
        else:
            instruction = "发生了背刺，生成一个让背刺者和被背刺者都面临新考验的场景。"

        past = prev.get("_past_questions", [])
        result = None
        for _attempt in range(3):
            ai = get_ai()
            resp = await ai.chat.completions.create(
                model=MODEL,
                messages=[{"role": "user", "content":
                    f"上一个场景：{prev['scenario']}\n{instruction}\n60 字以内，只输出场景描述。"}],
                max_tokens=130, temperature=0.95,
            )
            result = self._make(resp.choices[0].message.content.strip())
            if not await too_similar(result["scenario"], past):
                return result
        return result

    async def process_round(self, r: dict, p1_name: str, p2_name: str) -> dict:
        c1 = r.get("p1_choice")
        c2 = r.get("p2_choice")

        if c1 == "cooperate" and c2 == "cooperate":
            r["outcome"] = "both_cooperate"
            verdict = await self._judge_coop(r, p1_name, p2_name)
            survived = verdict.startswith("共同存活")
            reason = verdict.split("。", 1)[-1].strip() if "。" in verdict else ""
            r["p1_verdict"] = f"{'存活' if survived else '淘汰'}：{reason or '方案互补' if survived else reason or '方案相悖'}"
            r["p2_verdict"] = r["p1_verdict"]
            r["coop_result"] = "survived" if survived else "died"

        elif c1 == "compete" and c2 == "compete":
            r["outcome"] = "both_compete"
            winner, verdict_text = await self._judge_compete(r, p1_name, p2_name)
            r["winner"] = winner
            r["compete_verdict"] = verdict_text
            reason = verdict_text.split("。", 1)[-1].strip() if "。" in verdict_text else verdict_text
            if winner == "p1":
                r["p1_verdict"] = f"存活：{reason}"
                r["p2_verdict"] = f"淘汰：{reason}"
            else:
                r["p1_verdict"] = f"淘汰：{reason}"
                r["p2_verdict"] = f"存活：{reason}"

        elif c1 == "compete" and c2 == "cooperate":
            r["outcome"] = "p1_defect"
            r["winner"] = "p1"
            r["p1_verdict"] = "存活：选择竞争，对方信任你却被你背刺"
            r["p2_verdict"] = "淘汰：选择合作，却遭到背刺"

        elif c1 == "cooperate" and c2 == "compete":
            r["outcome"] = "p2_defect"
            r["winner"] = "p2"
            r["p1_verdict"] = "淘汰：选择合作，却遭到背刺"
            r["p2_verdict"] = "存活：选择竞争，对方信任你却被你背刺"

        return r

    def update_scores(self, scores: dict, r: dict) -> dict:
        if r.get("p1_verdict", "").startswith("存活"):
            scores["p1"] += 1
        if r.get("p2_verdict", "").startswith("存活"):
            scores["p2"] += 1
        return scores

    async def gen_ai_move(self, game_state: dict, ai_role: str) -> dict:
        ri = game_state["current_round"]
        r = game_state["rounds"][ri]
        human_role = "p1" if ai_role == "p2" else "p2"

        # 统计人类历史背刺次数
        past_rounds = game_state["rounds"][:ri]
        human_defects = sum(
            1 for pr in past_rounds
            if pr.get(f"{human_role}_choice") == "compete"
        )
        total_past = len(past_rounds)

        ai = get_ai()
        # AI 决策：合作或竞争
        choice_resp = await ai.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content":
                f"场景：{r['scenario']}\n"
                f"历史：共 {total_past} 轮，对方选了 {human_defects} 次「竞争」\n"
                "你现在选「合作」还是「竞争」？分析对方的信任度后决定。\n"
                "只回答：合作 或 竞争"}],
            max_tokens=10, temperature=0.9,
        )
        choice_text = choice_resp.choices[0].message.content.strip()
        choice = "compete" if "竞争" in choice_text else "cooperate"

        # AI 生成方案
        answer_resp = await ai.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content":
                f"场景：{r['scenario']}\n"
                f"你选择了「{'合作' if choice == 'cooperate' else '竞争'}」。\n"
                "写下你独特的应对方案，50 字以内，有创意。"}],
            max_tokens=120, temperature=1.0,
        )
        answer = answer_resp.choices[0].message.content.strip()

        return {"choice": choice, "answer": answer}

    async def _judge_coop(self, r: dict, p1_name: str, p2_name: str) -> str:
        ai = get_ai()
        resp = await ai.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content":
                f"场景：{r['scenario']}\n\n"
                f"{p1_name} 的方案：{r['p1_answer']}\n"
                f"{p2_name} 的方案：{r['p2_answer']}\n\n"
                "两人选择合作，方案能互补共存吗？\n"
                "第一个词必须是「共同存活」或「双双淘汰」，然后一句理由。"}],
            max_tokens=80, temperature=0.7,
        )
        return resp.choices[0].message.content.strip()

    async def _judge_compete(self, r: dict, p1_name: str, p2_name: str) -> tuple[str, str]:
        ai = get_ai()
        resp = await ai.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content":
                f"场景：{r['scenario']}\n\n"
                f"{p1_name} 的方案：{r['p1_answer']}\n"
                f"{p2_name} 的方案：{r['p2_answer']}\n\n"
                "两人都选择单独竞争，必须只选一人存活。\n"
                f"格式：\n胜者：[{p1_name}或{p2_name}]\n理由：[一句话]"}],
            max_tokens=80, temperature=0.7,
        )
        text = resp.choices[0].message.content.strip()
        winner = "p1"
        reason = text
        for line in text.split("\n"):
            if line.startswith("胜者："):
                winner = "p1" if p1_name in line else "p2"
            if line.startswith("理由："):
                reason = line.replace("理由：", "").strip()
        return winner, reason

    @staticmethod
    def _make(scenario: str) -> dict:
        return {
            "type": "death_by_ai",
            "scenario": scenario,
            "p1_choice": None, "p2_choice": None,
            "p1_answer": None, "p2_answer": None,
            "p1_verdict": None, "p2_verdict": None,
            "outcome": None, "winner": None,
        }

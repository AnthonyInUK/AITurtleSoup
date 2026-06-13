"""道德积分 — 同一道 A/B 题，7 轮，根据上一轮选择动态出题。"""

from .base import BaseMode, get_ai, MODEL, too_similar


class CasualMode(BaseMode):
    key = "casual"
    name = "道德积分"
    rounds = 7
    desc = "同一道 A/B 题各自投票，7 轮积分，看你们想法有多像"

    async def gen_first_round(self) -> dict:
        ai = get_ai()
        resp = await ai.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content":
                "生成一个道德两难 A/B 选择题，格式严格如下（每行一项）：\n"
                "题目：[问题本身]\nA：[选项A]\nB：[选项B]\n"
                "要求：有趣，没有明显正确答案，适合朋友争论。只输出这三行。"}],
            max_tokens=160, temperature=0.9,
        )
        return self._parse(resp.choices[0].message.content.strip())

    async def gen_next_round(self, prev: dict, p1_name: str, p2_name: str) -> dict:
        same = prev.get("result") == "match"
        context = (
            f"上一题：{prev['question']}\n两人都选了「{prev['p1_choice']}」。"
            if same else
            f"上一题：{prev['question']}\n一人选 A（{prev['A']}），另一人选 B（{prev['B']}），立场相反。"
        )
        follow = "生成一道深入探索这个分歧的新 A/B 题。" if not same else "换一个维度继续测试。"
        past = prev.get("_past_questions", [])
        past_str = ("已出过的题目（绝对不能重复，必须换主题）：\n" + "\n".join(f"- {q}" for q in past) + "\n\n") if past else ""
        result = None
        for _attempt in range(3):
            ai = get_ai()
            resp = await ai.chat.completions.create(
                model=MODEL,
                messages=[{"role": "user", "content":
                    f"{past_str}{context}\n\n{follow}\n"
                    "格式：题目：[问题]\nA：[选项A]\nB：[选项B]\n只输出这三行。"}],
                max_tokens=180, temperature=0.95,
            )
            result = self._parse(resp.choices[0].message.content.strip())
            if not await too_similar(result["question"], past):
                return result
        return result

    async def process_round(self, r: dict, p1_name: str, p2_name: str) -> dict:
        same = r["p1_choice"] == r["p2_choice"]
        r["result"] = "match" if same else "split"
        return r

    def update_scores(self, scores: dict, r: dict) -> dict:
        if r.get("result") == "match":
            scores["p1"] += 1
            scores["p2"] += 1
        return scores

    async def gen_ai_move(self, game_state: dict, ai_role: str) -> str:
        ri = game_state["current_round"]
        r = game_state["rounds"][ri]
        ai = get_ai()
        resp = await ai.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content":
                f"题目：{r['question']}\nA：{r['A']}\nB：{r['B']}\n"
                "你是一个有鲜明立场的玩家，直接回答 A 或 B，不要解释。"}],
            max_tokens=5, temperature=1.0,
        )
        text = resp.choices[0].message.content.strip().upper()
        return "A" if text.startswith("A") else "B"

    @staticmethod
    def _parse(text: str) -> dict:
        lines = {}
        for l in text.split("\n"):
            if "：" in l:
                k, v = l.split("：", 1)
                lines[k.strip()] = v.strip()
        return {
            "type": "casual",
            "question": lines.get("题目", "如果必须选一个，你会怎么做？"),
            "A": lines.get("A", "选A"),
            "B": lines.get("B", "选B"),
            "p1_choice": None, "p2_choice": None, "result": None,
        }

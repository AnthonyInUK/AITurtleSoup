"""
预测对方 — Devil's Advocate。
6 轮：交替担任「答题者」和「预测者」。
  奇数轮(0,2,4)：P1 答题，P2 预测
  偶数轮(1,3,5)：P2 答题，P1 预测
预测正确：预测者 +1 分。
"""

from .base import BaseMode, get_ai, MODEL, too_similar


class PredictMode(BaseMode):
    key = "predict"
    name = "预测对方"
    rounds = 6
    desc = "交替猜对方会怎么选，读懂对方的思维得分"

    async def gen_first_round(self) -> dict:
        ai = get_ai()
        resp = await ai.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content":
                "生成一个有争议的道德 A/B 选择题，格式：\n"
                "题目：[问题]\nA：[选项A]\nB：[选项B]\n"
                "选项要有明显的价值观区别，但没有对错。只输出三行。"}],
            max_tokens=160, temperature=0.9,
        )
        return self._make(resp.choices[0].message.content.strip(), round_idx=0)

    async def gen_next_round(self, prev: dict, p1_name: str, p2_name: str) -> dict:
        next_idx = prev["round_idx"] + 1
        correct = prev.get("result") == "correct"
        answerer = "p1" if next_idx % 2 == 0 else "p2"
        predictor_name = p2_name if answerer == "p1" else p1_name
        past = prev.get("_past_questions", [])
        past_str = ("已出过的题目（不能重复）：\n" + "\n".join(f"- {q}" for q in past) + "\n\n") if past else ""
        result = None
        for _attempt in range(3):
            ai = get_ai()
            resp = await ai.chat.completions.create(
                model=MODEL,
                messages=[{"role": "user", "content":
                    f"{past_str}"
                    f"上一题：{prev['question']}，{'预测正确' if correct else '预测失误'}。\n\n"
                    f"生成一道全新的 A/B 题，触及与上面完全不同的价值维度，"
                    f"帮助 {predictor_name} 更好地预测对方。\n"
                    "格式：题目：[问题]\nA：[选项]\nB：[选项]\n只输出三行。"}],
                max_tokens=180, temperature=0.95,
            )
            result = self._make(resp.choices[0].message.content.strip(), round_idx=next_idx)
            if not await too_similar(result["question"], past):
                return result
        return result

    async def process_round(self, r: dict, p1_name: str, p2_name: str) -> dict:
        answerer = r["answerer"]   # "p1" or "p2"
        if answerer == "p1":
            ans = r["p1_choice"]
            pred = r["p2_choice"]
        else:
            ans = r["p2_choice"]
            pred = r["p1_choice"]
        r["result"] = "correct" if ans == pred else "wrong"
        r["answer_revealed"] = ans
        return r

    def update_scores(self, scores: dict, r: dict) -> dict:
        if r.get("result") == "correct":
            # 预测者得分
            predictor = "p2" if r["answerer"] == "p1" else "p1"
            scores[predictor] += 1
        return scores

    async def gen_ai_move(self, game_state: dict, ai_role: str) -> str:
        ri = game_state["current_round"]
        r = game_state["rounds"][ri]
        ai = get_ai()
        if r["answerer"] == ai_role:
            # AI 是答题者：如实作答
            prompt = (f"题目：{r['question']}\nA：{r['A']}\nB：{r['B']}\n"
                      "你是一个有个性的玩家，如实选出你的答案。只回答 A 或 B。")
        else:
            # AI 是预测者：猜对方会选哪个
            prompt = (f"题目：{r['question']}\nA：{r['A']}\nB：{r['B']}\n"
                      "你要猜测对方（真实用户）会选哪个。只回答 A 或 B。")
        resp = await ai.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=5, temperature=0.9,
        )
        text = resp.choices[0].message.content.strip().upper()
        return "A" if text.startswith("A") else "B"

    @staticmethod
    def _make(text: str, round_idx: int) -> dict:
        lines = {}
        for l in text.split("\n"):
            if "：" in l:
                k, v = l.split("：", 1)
                lines[k.strip()] = v.strip()
        answerer = "p1" if round_idx % 2 == 0 else "p2"
        return {
            "type": "predict",
            "round_idx": round_idx,
            "answerer": answerer,
            "question": lines.get("题目", "如果必须选，你会怎么做？"),
            "A": lines.get("A", "选A"),
            "B": lines.get("B", "选B"),
            "p1_choice": None, "p2_choice": None,
            "result": None, "answer_revealed": None,
        }

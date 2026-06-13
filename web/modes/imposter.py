"""
卧底 — 4 轮：3 轮暗语 + 1 轮猜词。
AI 生成一对近义词，随机指定卧底。
每轮双方各提交一个线索词。
第 4 轮：双方猜"真正的词"是什么——卧底需要从对手线索中反推。
"""

import random
from .base import BaseMode, get_ai, MODEL


class ImposterMode(BaseMode):
    key = "imposter"
    name = "卧底"
    rounds = 4           # 3 clue rounds + 1 guess round
    desc = "3 轮暗语锁定嫌疑人，最后一轮猜出真正的词"

    # ── 额外初始化状态 ────────────────────────────────────────────────────────

    def init_extra_state(self) -> dict:
        """words 和 imposter_role 在创建房间时异步生成后填入。"""
        return {
            "real_word": None,
            "fake_word": None,
            "imposter_role": None,   # "p1" or "p2"
            "p1_word": None,
            "p2_word": None,
        }

    async def setup(self) -> dict:
        """异步生成词对 + 分配卧底角色，返回 extra_state dict。"""
        real, fake = await self._gen_word_pair()
        imposter = random.choice(["p1", "p2"])
        return {
            "real_word": real,
            "fake_word": fake,
            "imposter_role": imposter,
            "p1_word": real if imposter == "p2" else fake,
            "p2_word": real if imposter == "p1" else fake,
        }

    # ── 轮次生成 ─────────────────────────────────────────────────────────────

    async def gen_first_round(self) -> dict:
        return self._make_clue_round(round_idx=0)

    async def gen_next_round(self, prev: dict, p1_name: str, p2_name: str) -> dict:
        next_idx = prev["round_idx"] + 1
        if next_idx < 3:
            return self._make_clue_round(round_idx=next_idx)
        else:
            return self._make_guess_round()

    # ── 结算 ─────────────────────────────────────────────────────────────────

    async def process_round(self, r: dict, p1_name: str, p2_name: str) -> dict:
        # 线索轮：无需 AI 处理，直接返回
        if r["type"] == "imposter_clue":
            return r
        # 猜词轮：AI 裁判
        return r   # 结果在 game_engine 里由 process_game_end 处理

    async def judge_final(self, game_state: dict, p1_name: str, p2_name: str) -> dict:
        """猜词轮结束后，AI 综合所有线索给出评语并揭晓结果。"""
        real = game_state["real_word"]
        fake = game_state["fake_word"]
        imposter = game_state["imposter_role"]
        imposter_name = p1_name if imposter == "p1" else p2_name
        normal_name = p2_name if imposter == "p1" else p1_name

        # 提取猜词轮数据
        guess_round = game_state["rounds"][-1]
        imposter_guess = guess_round["p1_guess"] if imposter == "p1" else guess_round["p2_guess"]
        imposter_wins = imposter_guess and imposter_guess.strip() == real

        # 汇总所有线索
        clues = []
        for i, r in enumerate(game_state["rounds"][:-1]):
            clues.append(f"第{i+1}轮：{p1_name}说「{r['p1_clue']}」，{p2_name}说「{r['p2_clue']}」")
        clues_text = "\n".join(clues)

        ai = get_ai()
        resp = await ai.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content":
                f"这是一局卧底游戏。\n"
                f"真正的词：{real}，卧底的词：{fake}\n"
                f"卧底是：{imposter_name}（拿的是「{fake}」）\n\n"
                f"三轮线索：\n{clues_text}\n\n"
                f"卧底最后猜真正的词是「{imposter_guess or '未猜'}」，"
                f"{'猜对了' if imposter_wins else '猜错了'}。\n\n"
                "用 2-3 句话点评这局游戏，指出最暴露卧底的那条线索，语气犀利有趣。"}],
            max_tokens=200, temperature=0.8,
        )
        return {
            "imposter_wins": imposter_wins,
            "imposter_role": imposter,
            "imposter_name": imposter_name,
            "normal_name": normal_name,
            "real_word": real,
            "fake_word": fake,
            "ai_comment": resp.choices[0].message.content.strip(),
        }

    def update_scores(self, scores: dict, r: dict) -> dict:
        # 分数在 judge_final 后由 game_engine 统一处理
        return scores

    # ── 工具 ─────────────────────────────────────────────────────────────────

    async def gen_ai_move(self, game_state: dict, ai_role: str) -> str:
        ri = game_state["current_round"]
        r = game_state["rounds"][ri]
        ai_word = game_state["p1_word"] if ai_role == "p1" else game_state["p2_word"]
        ai = get_ai()

        if r["type"] == "imposter_clue":
            resp = await ai.chat.completions.create(
                model=MODEL,
                messages=[{"role": "user", "content":
                    f"你的词是「{ai_word}」，给出一个相关线索词（一个词），"
                    "让有同类词的人能感受到关联，但不要太直白。只输出这一个词。"}],
                max_tokens=15, temperature=0.9,
            )
            return resp.choices[0].message.content.strip()
        else:
            # 猜词轮：根据对方线索推断真词
            human_role = "p2" if ai_role == "p1" else "p1"
            clues = [f"第{i+1}轮对方线索：「{r_[f'{human_role}_clue']}」"
                     for i, r_ in enumerate(game_state["rounds"][:-1])]
            resp = await ai.chat.completions.create(
                model=MODEL,
                messages=[{"role": "user", "content":
                    f"你的词是「{ai_word}」。对方给的线索：{' / '.join(clues)}\n"
                    "根据对方线索推断对方真正的词，只输出这个词。"}],
                max_tokens=15, temperature=0.7,
            )
            return resp.choices[0].message.content.strip()

    @staticmethod
    def _make_clue_round(round_idx: int) -> dict:
        return {
            "type": "imposter_clue",
            "round_idx": round_idx,
            "p1_clue": None,
            "p2_clue": None,
        }

    @staticmethod
    def _make_guess_round() -> dict:
        return {
            "type": "imposter_guess",
            "round_idx": 3,
            "p1_guess": None,
            "p2_guess": None,
        }

    @staticmethod
    async def _gen_word_pair() -> tuple[str, str]:
        ai = get_ai()
        resp = await ai.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content":
                "生成一对卧底游戏用的「近义词组」：两词同类但不相同，"
                "难度适中，不能太明显也不能太难猜。"
                "只输出两个词，用「/」分隔，例如：苹果/梨子"}],
            max_tokens=30, temperature=0.9,
        )
        text = resp.choices[0].message.content.strip()
        parts = text.split("/")
        if len(parts) == 2:
            return parts[0].strip(), parts[1].strip()
        return "咖啡", "茶"

"""
智人海龟汤 · AI自动演示
用法：python demo.py
"""

import asyncio
import json
import os
from dotenv import load_dotenv
from game.ai_config import ai_model, make_client
from game.engine import generate_soup, judge_question
from game.agents import AgentConfig, run_agent_turn, pick_agents, ROSTER
from game import sounds
from game.mock import use_mock

load_dotenv(override=True)

# ── 终端颜色 ──────────────────────────────────
R    = "\033[0m"
BOLD = "\033[1m"
CYAN = "\033[96m"
YEL  = "\033[93m"
GRN  = "\033[92m"
GRAY = "\033[90m"
MAG  = "\033[95m"
RED  = "\033[91m"
WHT  = "\033[97m"

MAX_ROUNDS  = 12
SHOWDOWN_AT = 6


# ── 打印工具 ──────────────────────────────────

def bar(char="─", n=58):
    print(f"\n{GRAY}{char * n}{R}\n")

async def typewrite(text: str, delay: float = 0.06, color: str = WHT):
    """逐字打印，模拟台词节奏。"""
    for ch in text:
        print(f"{color}{ch}{R}", end="", flush=True)
        await asyncio.sleep(delay if ch not in "，。！？ \n" else delay * 3)
    print()

async def pause(s: float = 0.8):
    await asyncio.sleep(s)

def host_line(text: str):
    if "✅" in text or "猜对了" in text:
        print(f"  {BOLD}{CYAN}🎙️  Host：{text}{R}")
    elif "接近" in text:
        print(f"  {CYAN}🎙️  Host：{BOLD}🔥 {text}{R}")
    elif "是" in text and "否" not in text and "请用" not in text:
        print(f"  {CYAN}🎙️  Host：✅ {text}{R}")
    elif "否" in text:
        print(f"  {CYAN}🎙️  Host：❌ {text}{R}")
    elif "不相关" in text:
        print(f"  {CYAN}🎙️  Host：🔘 {text}{R}")
    else:
        print(f"  {CYAN}🎙️  Host：{text}{R}")

def agent_say(agent: AgentConfig, thought: str, comment: str, action: str, content: str):
    c = agent.color
    if comment:
        print(f"  {c}{agent.icon} {BOLD}{agent.name}：{R}{c}{comment}{R}")
    if action == "guess":
        print(f"  {c}{BOLD}{agent.name} → 我猜：{R}{c}{content}{R}")
    else:
        print(f"  {c}{BOLD}{agent.name} → {R}{c}「{content}」{R}")


# ── 开场白（完全模仿金广发×杨耍风格）─────────

async def opening(agents: list[AgentConfig]):
    """
    节目开场白。
    音乐节点：
      → play_intro()  开场白开始时淡入背景音乐
      → 自然结束后切 play_game() 进入游戏BGM
    """
    sounds.play_intro()   # 🎵 开场音乐淡入

    print(f"\n{BOLD}{MAG}{'█' * 58}{R}")
    print(f"{BOLD}{MAG}{'█' + ' ' * 56 + '█'}{R}")
    print(f"{BOLD}{MAG}{'█':1}{'智人海龟汤':^56}{'█':1}{R}")
    print(f"{BOLD}{MAG}{'█' + ' ' * 56 + '█'}{R}")
    print(f"{BOLD}{MAG}{'█' * 58}{R}\n")

    await pause(1.0)

    await typewrite("金广发：大家好。", delay=0.08, color=CYAN)
    await pause(1.2)

    await typewrite("今天两位选手——", delay=0.07, color=CYAN)
    await pause(0.8)
    for a in agents:
        await typewrite(f"  {a.color}{a.name}{R}{CYAN}，{a.identity}", delay=0.06, color=CYAN)
        await pause(0.8)

    await typewrite("规则：是非题。我只答：是、否、不相关。", delay=0.05, color=CYAN)
    await pause(1.2)

    await typewrite("好。", delay=0.15, color=f"{BOLD}{CYAN}")
    await pause(0.8)
    await typewrite("开始。", delay=0.12, color=f"{BOLD}{CYAN}")
    await pause(1.0)

    bar("═")
    sounds.stop_bg()
    sounds.play_game()    # 🎵 切换到游戏背景音乐


# ── 亮牌对决 ──────────────────────────────────

llm = make_client()

SHOWDOWN_PROMPT = """现在是海龟汤游戏的"亮牌环节"。
根据目前的对话记录，输出你当前的完整推断和对队友的一句怼。
风格：{style}
输出（严格JSON）：
{{"my_theory": "推断，15字以内", "jab": "怼队友，8字以内"}}
只输出JSON。"""

async def showdown(tang_mian: str, chat_history: list[dict]) -> tuple[dict, dict]:
    sounds.play_showdown()   # 🎵 亮牌 sting

    history_text = "\n".join(f"{m['speaker']}: {m['text']}" for m in chat_history[-8:])

    async def get_card(style: str) -> dict:
        resp = await llm.chat.completions.create(
            model=ai_model(),
            messages=[
                {"role": "system", "content": SHOWDOWN_PROMPT.format(style=style)},
                {"role": "user", "content": f"汤面：{tang_mian}\n\n对话：\n{history_text}"},
            ],
            max_tokens=80, temperature=1.1,
            response_format={"type": "json_object"},
        )
        try:
            return json.loads(resp.choices[0].message.content)
        except Exception:
            return {"my_theory": "背后有人。", "jab": "你想太少了。"}

    card_a, card_b = await asyncio.gather(
        get_card("金广发：短、笃定、阴谋论"),
        get_card("正常人：口语、无奈、直球"),
    )
    return card_a, card_b

async def print_showdown(card_a: dict, card_b: dict):
    bar()
    print(f"  {BOLD}{RED}⚡ 亮牌环节！{R}")
    await pause(0.8)
    print(f"\n  {YEL}{BOLD}🕵️ 马大聪：{R}{YEL}{card_a.get('my_theory', '')}   {GRAY}（对刘建平：{card_a.get('jab', '')}）{R}")
    await pause(0.5)
    print(f"  {GRN}{BOLD}🙋 刘建平：{R}{GRN}{card_b.get('my_theory', '')}   {GRAY}（对马大聪：{card_b.get('jab', '')}）{R}")
    await pause(1.0)
    bar()
    sounds.play_game()   # 🎵 亮牌后恢复游戏BGM


# ── 主游戏循环 ────────────────────────────────

async def run_demo(agent_names: list[str] | None = None):
    agents = pick_agents(n=2, names=agent_names)

    # await opening(agents)  # 开场白暂时关闭
    if use_mock():
        print(f"{GRAY}  当前：固定文本省钱模式（AI_MOCK=1）。需要真实模型时用 AI_MOCK=0 python3 demo.py{R}")

    print(f"{GRAY}  正在生成题目…{R}")
    soup = await generate_soup()
    tang_mian:    str  = soup["tang_mian"]
    tang_di:      str  = soup["tang_di"]
    core_insight: str  = soup.get("core_insight", "")

    print(f"\n  {BOLD}【汤面】{R}  {tang_mian}")
    print(f"\n  {GRAY}（汤底已封存，游戏结束后揭晓）{R}")
    bar()

    chat_history          : list[dict]  = []
    hot_clues             : int         = 0
    solved                : bool        = False
    winner                : str         = ""
    showdown_done         : bool        = False
    trigger_available     : bool        = False
    consecutive_irrelevant: int         = 0
    last_confirmed        : str         = ""
    # 每个agent的当前理论，key=agent.name
    agent_theories        : dict        = {a.name: "" for a in agents}

    for round_idx in range(MAX_ROUNDS):

        # 亮牌环节：直接用各agent积累的current_theory，不再单独调用LLM
        if round_idx == SHOWDOWN_AT and not showdown_done:
            showdown_done = True
            bar()
            print(f"  {BOLD}{RED}⚡ 亮牌环节！{R}")
            await pause(0.8)
            for a in agents:
                theory = agent_theories.get(a.name, "还没想好…")
                other = [x for x in agents if x.name != a.name][0]
                print(f"\n  {a.color}{a.icon} {BOLD}{a.name}：{R}{a.color}{theory}{R}")
                chat_history.append({"speaker": a.name, "text": f"我的推断：{theory}"})
            await pause(1.0)
            bar()
            sounds.play_game()

        # 问答轮
        agent = agents[round_idx % 2]
        turn = await run_agent_turn(
            agent=agent,
            tang_mian=tang_mian,
            chat_history=chat_history,
            hot_clues=hot_clues,
            last_confirmed=last_confirmed,
            own_theory=agent_theories.get(agent.name, ""),
        )
        thought        = turn.get("thought", "")
        current_theory = turn.get("current_theory", "")
        comment        = turn.get("comment", "")
        action         = turn.get("action", "question")
        content        = turn.get("content", "")

        # 更新该agent的理论
        if current_theory:
            agent_theories[agent.name] = current_theory

        agent_say(agent, thought, comment, action, content)
        chat_history.append({"speaker": agent.name,
                              "text": f"{comment} {'猜：' if action == 'guess' else ''}{content}".strip()})

        await asyncio.sleep(0.4)
        judge_text = await judge_question(
            tang_di, content,
            core_insight=core_insight,
            trigger_available=trigger_available,
            consecutive_irrelevant=consecutive_irrelevant,
        )
        host_line(judge_text)
        chat_history.append({"speaker": "Host", "text": judge_text})

        # 追踪连续不相关
        if "不相关" in judge_text:
            consecutive_irrelevant += 1
        else:
            consecutive_irrelevant = 0  # 只要不是不相关就重置

        if "接近" in judge_text:
            hot_clues += 1
            sounds.ding()
            if hot_clues == 1 and core_insight:
                trigger_available = True

        # 得到"是"时记录，供agent换档用
        if "是" in judge_text and "否" not in judge_text and "猜" not in judge_text and "请用" not in judge_text:
            last_confirmed = content

        if "猜对了" in judge_text or "✅" in judge_text:
            trigger_available = False
            solved = True
            winner = agent.name
            sounds.success()
            break

        print()
        await asyncio.sleep(0.3)

    sounds.play_reveal()
    bar("═")
    if solved:
        print(f"  {BOLD}🎉  {winner} 猜对了！{R}\n")
    else:
        print(f"  {BOLD}⏰  强制揭底。{R}\n")

    print(f"  {BOLD}【汤底】{R}  {tang_di}")
    print(f"\n{BOLD}{MAG}{'═' * 58}{R}\n")
    sounds.stop_bg()


if __name__ == "__main__":
    import sys
    # 支持命令行指定：python demo.py 马大聪 Kevin
    names = sys.argv[1:] if len(sys.argv) > 1 else None
    asyncio.run(run_demo(agent_names=names))

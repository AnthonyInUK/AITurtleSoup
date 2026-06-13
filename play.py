"""
AI小真 · 对话游戏
你 + AI搭档 + AI主持人

用法：python play.py
"""

import asyncio
import os
import random
import shutil
import sys
import termios
import tty
import unicodedata
from dotenv import load_dotenv
from game.ai_config import ai_model, make_client
from modes.characters import select_partner, PARTNERS
from modes.opinion_clash import generate_topic, get_host_summary, get_host_probe, get_host_three_way_summary
from modes.cocreation import ENDING_STYLES, generate_opening, get_ending_style, get_host_narration, extract_user_facts
from modes.room_creator import answer_question, clue_option, generate_liar_room, load_saved_rooms, pick_player, room_quality_note, save_room, suggested_questions
from game.memory import save_memory, recall_memories
from modes.party_games import run_casual_dilemma, run_devils_advocate, run_death_by_ai, run_imposter
from modes.custom_game import run_custom_game
from web.db import save_result, init_db, upsert_profile
from game.taste import extract_taste
from game.mock import (
    MOCK_COCREATION_PARTS,
    MOCK_PARTNER_DISCUSSION,
    MOCK_PARTNER_OPINIONS,
    use_mock,
)

load_dotenv(override=True)

client = make_client()

# ── 颜色 ──────────────────────────────────────
R    = "\033[0m"
BOLD = "\033[1m"
CYAN = "\033[96m"
YEL  = "\033[93m"
GRN  = "\033[92m"
GRAY = "\033[90m"
MAG  = "\033[95m"
RED  = "\033[91m"


def clean_output(text: str) -> str:
    """清理 AI 输出，去掉常见噪音。"""
    import re
    # markdown 加粗/斜体
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'__(.+?)__', r'\1', text)
    # 角色扮演动作 *xxx* 或 （xxx） 开头时去掉整行
    text = re.sub(r'^\*[^*\n]+\*\s*\n?', '', text, flags=re.MULTILINE)
    # 去掉 "作为X，我认为…" 这类自我标签开头
    text = re.sub(r'^作为[^，,。\n]{1,12}[，,]\s*', '', text)
    # 去掉 "我是X，…" 开头
    text = re.sub(r'^我是[^，,。\n]{1,10}[，,]\s*', '', text)
    # 去掉多余空行
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

# 向后兼容
strip_md = clean_output

def bar(n=56):
    print(f"\n{GRAY}{'─' * n}{R}\n")

def host(text: str):
    print(f"\n  {CYAN}{BOLD}主持人：{R}{CYAN}{strip_md(text)}{R}\n")

def partner_say(name: str, text: str):
    print(f"\n  {YEL}{BOLD}{name}：{R}{YEL}{strip_md(text)}{R}\n")

def you_say(text: str):
    print(f"\n  {GRN}{BOLD}你：{R}{GRN}{text}{R}\n")

def char_width(ch: str) -> int:
    if ch in "\r\n":
        return 0
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1

def prompt_input_tty(hint: str = "") -> str:
    if hint:
        print(f"  {GRAY}{hint}{R}")
    print(f"  {GRAY}（直接输入，Enter 提交；程序会自动提前换行，Backspace 可删）{R}")

    first_prefix = f"  {BOLD}你 → {R}"
    next_prefix = f"  {BOLD}     {R}"
    plain_first_prefix = "  你 → "
    plain_next_prefix = "       "
    terminal_width = max(40, shutil.get_terminal_size((88, 20)).columns)
    max_col = max(12, terminal_width - len(plain_first_prefix) - 4)

    buffer: list[str] = []
    visual_cols: list[int] = [0]

    sys.stdout.write(first_prefix)
    sys.stdout.flush()

    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        while True:
            ch = sys.stdin.read(1)
            if ch in ("\r", "\n"):
                sys.stdout.write("\n")
                sys.stdout.flush()
                return "".join(buffer).strip()
            if ch in ("\x03",):
                raise KeyboardInterrupt
            if ch in ("\x04",):
                sys.stdout.write("\n")
                return "".join(buffer).strip()
            if ch in ("\x7f", "\b"):
                if not buffer:
                    continue
                buffer.pop()
                col = visual_cols.pop()
                if col > 0:
                    sys.stdout.write("\b \b")
                    sys.stdout.flush()
                continue
            if ch == "\x1b":
                continue
            if not ch or ch < " ":
                continue

            w = char_width(ch)
            current_col = visual_cols[-1] if visual_cols else 0
            if current_col + w > max_col:
                sys.stdout.write("\n" + next_prefix)
                current_col = 0
            sys.stdout.write(ch)
            sys.stdout.flush()
            buffer.append(ch)
            visual_cols.append(current_col + w)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

def prompt_input(hint: str = "") -> str:
    if sys.stdin.isatty():
        return prompt_input_tty(hint)

    if hint:
        print(f"  {GRAY}{hint}{R}")
    print(f"  {GRAY}（输入一段后按 Enter 提交）{R}")
    lines = []
    while True:
        try:
            line = input(f"  {BOLD}{'你 → ' if not lines else '     '}{R}")
        except EOFError:
            break
        lines.append(line)
        break
    return " ".join(lines).strip()


# ── 观点碰撞 ──────────────────────────────────

async def run_opinion_clash(user_id: str = "匿名"):
    print(f"\n{BOLD}{MAG}  ⚡ 观点碰撞{R}")
    print(f"  {GRAY}没有正确答案，只有你的真实想法。{R}")
    bar()

    # 生成题目
    print(f"  {GRAY}正在出题…{R}")
    topic_data = await generate_topic()
    question = topic_data["question"]

    # 匹配搭档
    partner = await select_partner(question, "opinion_clash", client)
    print(f"  今天的搭档：{BOLD}{YEL}{partner.name}{R}，{partner.identity}\n")

    # 检索该用户的历史记忆
    memories = recall_memories(user_id, question)
    if memories:
        print(f"  {GRAY}（{partner.name} 记得你：{memories[:60]}…）{R}\n")

    host(f"【题目】{question}")

    discussion_history = []
    rounds = 3

    for round_num in range(1, rounds + 1):
        if round_num > 1:
            bar()
            print(f"  {GRAY}第 {round_num} 轮{R}")

        # 你先回答
        your_answer = prompt_input("说说你的想法（直接打，不用完整，几句话就行）：")
        if not your_answer:
            your_answer = "我还没想好，但直觉上觉得……"
        you_say(your_answer)

        # 搭档回答（注入记忆）
        print(f"  {GRAY}{partner.name} 正在思考…{R}")
        if use_mock():
            if round_num == 1:
                partner_answer = MOCK_PARTNER_OPINIONS.get(partner.name, MOCK_PARTNER_OPINIONS["林晓"])
            else:
                partner_answer = MOCK_PARTNER_DISCUSSION.get(partner.name, MOCK_PARTNER_DISCUSSION["林晓"])
        else:
            if round_num == 1:
                prompt = partner.opinion_prompt(question, your_answer, memories=memories)
            else:
                history_text = "\n".join(discussion_history)
                prompt = partner.discussion_prompt(question, history_text, memories=memories, round_num=round_num)

            resp = await client.chat.completions.create(
                model=ai_model(),
                messages=[{"role": "user", "content": prompt}],
                max_tokens=120,
                temperature=0.9,
            )
            partner_answer = resp.choices[0].message.content.strip()
        partner_say(partner.name, partner_answer)

        # 后台保存记忆（不阻塞）
        if not use_mock():
            asyncio.create_task(
                save_memory(user_id, your_answer, partner_answer, "opinion_clash", client)
            )

        # 记录历史
        discussion_history.append(f"你：{your_answer}")
        discussion_history.append(f"{partner.name}：{partner_answer}")

        # 第一轮后AI总结分歧
        if round_num == 1:
            summary = await get_host_summary(question, your_answer, partner.name, partner_answer)
            host(summary)

        # 中间轮次追问
        if round_num < rounds:
            history_text = "\n".join(discussion_history)
            probe = await get_host_probe(question, history_text)
            host(f"追问：{probe}")

    bar()
    print(f"  {BOLD}这局结束。{R}")
    print(f"  {GRAY}题目：{question}{R}")
    print(f"  {GRAY}搭档：{partner.name}{R}\n")

    # 保存结果到 Web 数据库
    if not use_mock() and discussion_history:
        first_your   = discussion_history[0].replace("你：", "", 1)
        first_ai     = discussion_history[1].replace(f"{partner.name}：", "", 1) if len(discussion_history) > 1 else ""
        last_ai      = discussion_history[-1].replace(f"{partner.name}：", "", 1)
        # 提取立场标签
        try:
            stance_resp = await client.chat.completions.create(
                model=ai_model(),
                messages=[{"role": "user", "content":
                    f'题目：{question}\n用户的回答：{first_your}\n用3个字以内概括用户的立场（如"告诉""不告诉""报警""不报警"），只输出这几个字：'}],
                max_tokens=10, temperature=0,
            )
            stance_tag = stance_resp.choices[0].message.content.strip()
        except Exception:
            stance_tag = ""
        # 构建完整对话 log
        full_log = []
        for line in discussion_history:
            if line.startswith("你："):
                full_log.append({"role": "user", "content": line[2:]})
            else:
                full_log.append({"role": "ai", "content": line.split("：", 1)[-1]})
        try:
            init_db()
            rid = save_result(
                user_id=user_id,
                nickname=user_id,
                topic=question,
                user_answer=first_your,
                stance_tag=stance_tag,
                ai_partner=partner.name,
                ai_response=first_ai,
                key_quote=last_ai[:80],
                full_log=full_log,
            )
            # 提取品味画像并更新用户档案
            user_answers = [line[2:] for line in discussion_history if line.startswith("你：")]
            taste = await extract_taste(question, user_answers)
            upsert_profile(user_id, user_id, taste)
            print(f"  {GRAY}对话已保存 → 打开 http://localhost:8000 查看匹配{R}\n")
        except Exception:
            pass


# ── 共同创作 ──────────────────────────────────

async def run_cocreation(user_id: str = "匿名"):
    print(f"\n{BOLD}{MAG}  📖 共同创作{R}")
    print(f"  {GRAY}我们一起写一个故事，你接，Ta接，看它往哪里走。{R}")
    bar()

    # 生成开头
    print(f"  {GRAY}正在生成开头…{R}")
    opening_data = await generate_opening()
    opening = opening_data["text"]

    # 匹配搭档
    partner = await select_partner(opening, "cocreation", client)
    print(f"  今天的搭档：{BOLD}{YEL}{partner.name}{R}，{partner.identity}\n")

    # 检索创作偏好记忆
    memories = recall_memories(user_id, opening)

    host(f"【故事开头】{opening}")

    story_parts = [f"开头：{opening}"]
    user_inputs: list[str] = []   # 只记录用户的输入，用于事实提取
    user_facts  = ""
    max_rounds  = 4

    for round_num in range(1, max_rounds + 1):
        # 你接
        your_part = prompt_input(f"第{round_num}轮，接着写1-2句：")
        if not your_part:
            your_part = "……什么都没发生。沉默持续着。"
        you_say(your_part)
        story_parts.append(f"你：{your_part}")
        user_inputs.append(your_part)

        # 提取用户事实（只看用户输入，后面的覆盖前面的）
        user_facts = await extract_user_facts(user_inputs)

        # 搭档接
        print(f"  {GRAY}{partner.name} 正在接…{R}")
        story_so_far = "\n".join(story_parts)
        if use_mock():
            mock_parts = MOCK_COCREATION_PARTS.get(partner.name, MOCK_COCREATION_PARTS["林晓"])
            partner_part = mock_parts[(round_num - 1) % len(mock_parts)]
        else:
            prompt = partner.cocreation_prompt(story_so_far, user_facts=user_facts, memories=memories)

            resp = await client.chat.completions.create(
                model=ai_model(),
                messages=[{"role": "user", "content": prompt}],
                max_tokens=70,
                temperature=1.0,
            )
            partner_part = resp.choices[0].message.content.strip()
        partner_say(partner.name, partner_part)
        story_parts.append(f"{partner.name}：{partner_part}")

        # 后台保存创作偏好记忆
        if not use_mock():
            asyncio.create_task(
                save_memory(user_id, your_part, partner_part, "cocreation", client)
            )

        # 中间轮：主持人给一个推进提示（不是结局）
        if round_num < max_rounds:
            story_so_far = "\n".join(story_parts)
            narration = await get_host_narration(story_so_far, round_num)
            host(narration)

    # 所有轮次结束后，主持人单独写结局
    bar()
    print(f"  {BOLD}选择结局走向：{R}")
    for key, style in ENDING_STYLES.items():
        print(f"  {BOLD}{key}{R}  {style['name']}")
    ending_choice = input(f"\n  你的选择（1-8，默认1）：").strip() or "1"
    ending_style = get_ending_style(ending_choice)
    print(f"  {GRAY}结局走向：{ending_style['name']}{R}")

    print(f"  {GRAY}正在写结局…{R}")
    story_so_far = "\n".join(story_parts)
    ending = await get_host_narration(
        story_so_far,
        round_num=99,
        ending_style=ending_style,
    )  # 99触发结局模式
    story_parts.append(f"结局：{ending}")
    host(f"【结局】\n\n  {ending}")

    # 完整故事
    bar()
    print(f"  {BOLD}完整故事{R}\n")
    print(f"  {GRAY}开头：{opening}{R}\n")
    for part in story_parts[1:]:
        speaker, _, content = part.partition("：")
        if speaker == "结局":
            print(f"\n  {BOLD}{content}{R}\n")
        elif "你" in speaker:
            print(f"  {GRN}{content}{R}")
        else:
            print(f"  {YEL}{content}{R}")
    print()


# ── 三人群聊观点碰撞 ──────────────────────────────

async def run_group_clash(user_id: str = "guest"):
    print(f"\n{BOLD}{MAG}  🔥 三人观点碰撞{R}")
    print(f"  {GRAY}你 + 林晓 + 陈远，同一道题，三种答案。{R}")
    bar()

    print(f"  {GRAY}正在出题…{R}")
    topic_data = await generate_topic()
    question = topic_data["question"]
    host(f"【题目】{question}")

    from modes.characters import LIN_XIAO, CHEN_YUAN
    p1, p2 = LIN_XIAO, CHEN_YUAN

    memories = recall_memories(user_id, question)

    # ── 第一轮：三人同时亮立场 ────────────────────
    your_answer = prompt_input("先说你的立场：")
    if not your_answer:
        your_answer = "我还没想好……"
    you_say(your_answer)

    print(f"  {GRAY}{p1.name} 和 {p2.name} 正在表态…{R}")

    # 并行调用两个 AI
    p1_prompt = p1.opinion_prompt(question, your_answer, memories=memories)
    p2_prompt = p2.opinion_prompt(question, your_answer, memories=memories)

    p1_resp, p2_resp = await asyncio.gather(
        client.chat.completions.create(
            model=ai_model(),
            messages=[{"role": "user", "content": p1_prompt}],
            max_tokens=120, temperature=0.9,
        ),
        client.chat.completions.create(
            model=ai_model(),
            messages=[{"role": "user", "content": p2_prompt}],
            max_tokens=120, temperature=0.9,
        ),
    )
    p1_answer = clean_output(p1_resp.choices[0].message.content.strip())
    p2_answer = clean_output(p2_resp.choices[0].message.content.strip())

    partner_say(p1.name, p1_answer)
    partner_say(p2.name, p2_answer)

    # 三方总结
    summary = await get_host_three_way_summary(
        question, your_answer, p1.name, p1_answer, p2.name, p2_answer
    )
    host(summary)

    # 记录历史
    history_lines = [
        f"你：{your_answer}",
        f"{p1.name}：{p1_answer}",
        f"{p2.name}：{p2_answer}",
    ]
    p1_position = p1_answer  # 用于另一方参考
    p2_position = p2_answer

    # ── 第二、三轮：用户追问 ──────────────────────
    for round_num in range(2, 4):
        bar()
        print(f"  {GRAY}第 {round_num} 轮——追问谁？{R}")
        print(f"  {BOLD}1{R}  追问 {p1.name}")
        print(f"  {BOLD}2{R}  追问 {p2.name}")
        print(f"  {BOLD}3{R}  同时问两人\n")

        target_raw = input("  你的选择（1/2/3）：").strip() or "3"

        question_to = prompt_input("你的追问：")
        if not question_to:
            question_to = "你能再解释一下你的理由吗？"
        you_say(question_to)

        history_text = "\n".join(history_lines)

        async def ask_one(partner, their_position, other_name, other_position):
            prompt = partner.group_followup_prompt(
                question, history_text, question_to, other_name, other_position
            )
            resp = await client.chat.completions.create(
                model=ai_model(),
                messages=[{"role": "user", "content": prompt}],
                max_tokens=120, temperature=0.9,
            )
            return clean_output(resp.choices[0].message.content.strip())

        if target_raw == "1":
            ans1 = await ask_one(p1, p1_position, p2.name, p2_position)
            partner_say(p1.name, ans1)
            history_lines += [f"你（问{p1.name}）：{question_to}", f"{p1.name}：{ans1}"]
            p1_position = ans1
        elif target_raw == "2":
            ans2 = await ask_one(p2, p2_position, p1.name, p1_position)
            partner_say(p2.name, ans2)
            history_lines += [f"你（问{p2.name}）：{question_to}", f"{p2.name}：{ans2}"]
            p2_position = ans2
        else:
            ans1, ans2 = await asyncio.gather(
                ask_one(p1, p1_position, p2.name, p2_position),
                ask_one(p2, p2_position, p1.name, p1_position),
            )
            partner_say(p1.name, ans1)
            partner_say(p2.name, ans2)
            history_lines += [
                f"你（问所有人）：{question_to}",
                f"{p1.name}：{ans1}",
                f"{p2.name}：{ans2}",
            ]
            p1_position, p2_position = ans1, ans2

        # 保存记忆
        asyncio.create_task(
            save_memory(user_id, question_to, f"{p1.name}:{p1_position} {p2.name}:{p2_position}",
                        "group_clash", client)
        )

    bar()
    print(f"  {BOLD}这局结束。{R}")
    print(f"  {GRAY}题目：{question}{R}\n")


# ── 用户创作房间 ────────────────────────────────

async def run_room_creator():
    print(f"\n{BOLD}{MAG}  🧩 创作房间：谁在撒谎{R}")
    print(f"  {GRAY}你给一个主题，AI 把它变成 5 分钟可玩的社交小局。{R}")
    bar()

    theme = input("  你想做什么主题？例：温哥华合租屋谁偷吃泡面\n  主题 → ").strip()
    if not theme:
        theme = "温哥华合租屋谁偷吃泡面"

    print(f"\n  {GRAY}正在生成房间…{R}")
    room = await generate_liar_room(theme)
    players = room.get("ai_players", [])

    host(f"【房间】{room.get('title', '谁在撒谎')}\n\n  {room.get('scene', '')}\n  目标：{room.get('public_goal', '找出谁在撒谎。')}")
    print(f"  {BOLD}你的身份：{R}{room.get('user_role', {}).get('identity', '普通参与者')}")
    print(f"  {GRAY}你的小秘密：{room.get('user_role', {}).get('secret', '你也有一点不想说的事。')}{R}\n")
    print(f"  {GRAY}{room_quality_note(room)}{R}")

    save_room(theme, room)
    print(f"  {GRAY}已发布到本地房间广场：data/created_rooms.jsonl{R}")

    start = input("\n  直接试玩这个房间？（Enter 开始 / n 退出）：").strip().lower()
    if start == "n":
        print(f"  {GRAY}已退出。你可以从【房间广场】再次进入它。{R}")
        return

    await play_liar_room(room)


async def play_liar_room(room: dict):
    players = room.get("ai_players", [])
    if len(players) < 2:
        print(f"  {GRAY}这个房间缺少玩家，暂时不能试玩。{R}")
        return

    bar()
    host("第一轮，每个人说一句自己为什么在这里。你可以藏住自己的小秘密，但别太空。")

    your_statement = prompt_input("先说你的第一轮发言：")
    if not your_statement:
        your_statement = "我只是路过，事情发生时我也很意外。"
    you_say(your_statement)

    for player in players:
        partner_say(f"{player.get('name', 'AI玩家')}（{player.get('identity', '身份不明')}）", player.get("first_statement", "我没什么好隐瞒的。"))

    bar()
    host("现在质询一个人。重点不要问【是不是你】，而是问时间线、细节或动机。")
    for index, player in enumerate(players, start=1):
        print(f"  {BOLD}{index}{R}  {player.get('name')} — {player.get('identity')}")

    target_raw = input("\n  你要问谁？（1/2）：").strip()
    target = pick_player(room, target_raw) or random.choice(players)

    questions = suggested_questions(target)
    print(f"\n  你想怎么问 {target.get('name')}？")
    print(f"  {BOLD}1{R}  {questions[0]}")
    print(f"  {BOLD}2{R}  {questions[1]}")
    print(f"  {BOLD}3{R}  自己输入一句")
    q_choice = input("  选择（1/2/3）：").strip()
    if q_choice == "1":
        question = questions[0]
    elif q_choice == "2":
        question = questions[1]
    else:
        question = prompt_input("输入你的质询：") or "你刚才的话哪里不对劲？"

    you_say(f"问 {target.get('name')}：{question}")
    print(f"  {GRAY}{target.get('name')} 正在圆…{R}")
    reply = await answer_question(room, target, question)
    partner_say(target.get("name", "AI玩家"), reply)

    bar()
    host("局势开始变脏。两个人都发现自己可能要背锅，开始互咬。")
    for player in players:
        partner_say(player.get("name", "AI玩家"), player.get("accuse", "我觉得另一个人的说法更奇怪。"))

    print(f"  {BOLD}你现在只能做一个调查动作：{R}")
    clue_options = room.get("clue_options", {})
    if clue_options:
        for key in ("1", "2", "3"):
            option = clue_options.get(key)
            if option:
                risk = "（会暴露你的小秘密）" if key == "3" else ""
                print(f"  {BOLD}{key}{R}  {option.get('name', '查线索')} {GRAY}{risk}{R}")
    else:
        print(f"  {BOLD}1{R}  查现场")
        print(f"  {BOLD}2{R}  翻记录")
        print(f"  {BOLD}3{R}  公开你的小秘密")
    clue_raw = input("  选择调查动作（1/2/3）：").strip() or "1"
    found_clue = clue_option(room, clue_raw)

    print(f"\n  {BOLD}你查到：{R}{found_clue.get('text', '')}")
    if found_clue.get("points_to"):
        print(f"  {GRAY}这条线索让 {found_clue['points_to']} 看起来更可疑。{R}")

    print("\n  现在投票：")
    for index, player in enumerate(players, start=1):
        print(f"  {BOLD}{index}{R}  {player.get('name')} — {player.get('identity')}")
    vote_raw = input("  你觉得谁是真凶/犯事的人？（1/2）：").strip()
    vote = pick_player(room, vote_raw) or players[0]

    culprit = room.get("culprit_name", "")
    is_right = vote.get("name") == culprit

    bar()
    if is_right:
        host(
            f"你抓对了，真凶是 {culprit}。\n\n"
            f"关键点：你没有只看谁最慌，而是把线索和发言对上了。\n"
            f"真相：{room.get('truth', '')}"
        )
    else:
        bait = ""
        if found_clue.get("points_to") == vote.get("name"):
            bait = f"你被【{found_clue.get('text', '')}】这条线索带偏了。\n"
        host(
            f"你投错了。你投的是 {vote.get('name')}，真凶是 {culprit}。\n\n"
            f"{bait}"
            f"真正的问题不是谁有小秘密，而是谁在用谎言掩盖自己做过的事。\n"
            f"真相：{room.get('truth', '')}"
        )

    print(f"  {BOLD}房间反馈：{R}")
    print(f"  {GRAY}这局已经有【互咬】和【误导线索】了。下一步可以记录玩家被哪条线索骗到，反过来反馈给创作者优化房间。{R}\n")


async def run_room_gallery():
    print(f"\n{BOLD}{MAG}  🏠 房间广场{R}")
    print(f"  {GRAY}这里会列出你刚刚创建过的本地房间，模拟别人来玩你的局。{R}")
    bar()

    records = load_saved_rooms()
    if not records:
        print(f"  {GRAY}还没有保存过的房间。先去【创作房间】做一个。{R}")
        return

    for index, record in enumerate(records, start=1):
        room = record.get("room", {})
        print(f"  {BOLD}{index}{R}  {room.get('title', '未命名房间')}")
        print(f"     {GRAY}{record.get('theme', '')} / {record.get('created_at', '')}{R}")

    raw = input("\n  选择一个房间试玩（数字，默认最新）：").strip()
    try:
        selected = records[int(raw) - 1] if raw else records[-1]
    except (ValueError, IndexError):
        selected = records[-1]

    room = selected.get("room", {})
    host(f"【房间】{room.get('title', '谁在撒谎')}\n\n  {room.get('scene', '')}\n  目标：{room.get('public_goal', '找出谁在撒谎。')}")
    print(f"  {BOLD}你的身份：{R}{room.get('user_role', {}).get('identity', '普通参与者')}")
    print(f"  {GRAY}你的小秘密：{room.get('user_role', {}).get('secret', '你也有一点不想说的事。')}{R}\n")
    await play_liar_room(room)


# ── 主入口 ────────────────────────────────────

async def main():
    print(f"\n{BOLD}{MAG}{'═' * 56}{R}")
    print(f"{BOLD}{MAG}     AI小真 · 对话游戏{R}")
    print(f"{BOLD}{MAG}{'═' * 56}{R}\n")
    if use_mock():
        print(f"  {GRAY}当前：固定文本省钱模式。真实本地模型：AI_PROVIDER=ollama python3 play.py{R}\n")

    # 用户身份（用于记忆隔离）
    raw_id = input(f"  {GRAY}你的名字（Enter 跳过）：{R}").strip()
    user_id = raw_id if raw_id else "guest"
    print(f"  {GRAY}你好，{user_id}。{R}\n")

    print("  选择模式：")
    print(f"  {BOLD}1{R}  观点碰撞      — 你 vs 一个搭档，两难题，看分歧")
    print(f"  {BOLD}2{R}  共同创作      — 接力写故事，看它往哪里走")
    print(f"  {BOLD}3{R}  三人碰撞      — 你 + 林晓 + 陈远，同题三种答案")
    print(f"  {BOLD}4{R}  道德积分      — Casual Rules，三人各选A/B，多数派得分")
    print(f"  {BOLD}5{R}  预测对方      — Devil's Advocate，猜别人会怎么选")
    print(f"  {BOLD}6{R}  Death by AI  — 生存场景，AI判你活还是死")
    print(f"  {BOLD}7{R}  卧底          — AI生成密词，找出不知道密词的人")
    print(f"  {BOLD}8{R}  自定义游戏    — 自己写规则，AI验证并主持，支持真人/AI混玩")
    print(f"  {BOLD}9{R}  创作房间      — 用一句主题生成谁在撒谎小局")
    print(f"  {BOLD}0{R}  房间广场      — 玩你保存过的用户房间\n")

    choice = input("  你的选择（0-9）：").strip()

    if choice == "1":
        await run_opinion_clash(user_id)
    elif choice == "2":
        await run_cocreation(user_id)
    elif choice == "3":
        await run_group_clash(user_id)
    elif choice == "4":
        await run_casual_dilemma(user_id)
    elif choice == "5":
        await run_devils_advocate(user_id)
    elif choice == "6":
        await run_death_by_ai(user_id)
    elif choice == "7":
        await run_imposter(user_id)
    elif choice == "8":
        await run_custom_game(user_id)
    elif choice == "9":
        await run_room_creator()
    elif choice == "0":
        await run_room_gallery()
    else:
        print(f"  {GRAY}无效选择，默认进观点碰撞。{R}")
        await run_opinion_clash(user_id)


if __name__ == "__main__":
    asyncio.run(main())

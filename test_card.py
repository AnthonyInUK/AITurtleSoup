#!/usr/bin/env python3
"""
快速测试结果卡。
直接往 DB 注入一个已结束的 casual 房间，然后调用 /api/room/{id}/card。

用法：
  cd turtle-soup
  python test_card.py
"""

import json
import asyncio
import sys
sys.path.insert(0, '.')

from web.db import create_room, update_game_state
from web.card_generator import generate_card

# ── 伪造一局 casual 已结束的游戏状态 ──────────────────────────────────────────

FAKE_GS = {
    "mode": "casual",
    "max_rounds": 7,
    "current_round": 6,
    "status": "done",
    "scores": {"p1": 5, "p2": 5},
    "rounds": [
        {"type": "casual", "question": "你会为朋友撒谎吗？", "p1_choice": "A", "p2_choice": "A", "result": "match"},
        {"type": "casual", "question": "钱重要还是自由重要？", "p1_choice": "B", "p2_choice": "A", "result": "diff"},
        {"type": "casual", "question": "你相信命运吗？", "p1_choice": "A", "p2_choice": "A", "result": "match"},
        {"type": "casual", "question": "你会接受一份无聊但高薪的工作吗？", "p1_choice": "B", "p2_choice": "B", "result": "match"},
        {"type": "casual", "question": "你害怕孤独吗？", "p1_choice": "A", "p2_choice": "A", "result": "match"},
        {"type": "casual", "question": "你愿意为陌生人冒险吗？", "p1_choice": "B", "p2_choice": "A", "result": "diff"},
        {"type": "casual", "question": "成功需要牺牲道德吗？", "p1_choice": "A", "p2_choice": "A", "result": "match"},
    ],
}

async def main():
    p1, p2 = "小明", "小红"

    # 注入 DB
    room_id = create_room(
        topic="测试",
        p1_id="test_p1",
        p1_nickname=p1,
        game_mode="casual",
        game_state=FAKE_GS,
    )
    update_game_state(room_id, FAKE_GS, new_status="done")
    print(f"房间 ID: {room_id}")
    print(f"测试 URL: http://localhost:8000/api/room/{room_id}/card\n")

    # 直接调用生成器（不走 HTTP，跳过服务器启动要求）
    print("生成结果卡…\n")
    card = await generate_card(FAKE_GS, p1, p2)

    print(f"  类型：{card['archetype_emoji']} {card['archetype_name']}")
    print(f"  标语：{card['tagline']}")
    print(f"  数据：{card['stats']}")
    print(f"  AI点评：{card['ai_comment']}")
    print(f"  传播钩：{card['share_hook']}")
    print()
    print("✓ 后端正常。浏览器打开前端跑完一局可看完整卡片 UI。")

asyncio.run(main())

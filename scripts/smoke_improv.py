"""
Quick smoke run for improv mode without interactive input.
"""

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modes.improv import (
    CHALLENGE_BANK,
    get_host_final,
    get_host_twist,
    get_opponent_reply,
)


SAMPLE_LINES = [
    "这个问题看起来离谱，但其实是我们主动设计的信任压力测试。",
    "我承认画面有冲击力，但真正重要的是它证明了我们的应急叙事能力。",
    "现在真正该解释的是，为什么你们的流程完全没有准备好迎接这种新情况。",
]


async def run_one(challenge: dict) -> None:
    history = [
        f"主持人：场景：{challenge['scene']}",
        f"{challenge['opponent']}：{challenge['opener']}",
    ]
    print(f"\nSCENE: {challenge['scene']}")
    print(f"OPENER: {challenge['opener']}")

    for idx, line in enumerate(SAMPLE_LINES, start=1):
        history.append(f"你：{line}")
        print(f"YOU {idx}: {line}")
        reply = await get_opponent_reply(challenge, "\n".join(history), idx)
        history.append(f"{challenge['opponent']}：{reply}")
        print(f"OPP {idx}: {reply}")
        if idx < len(SAMPLE_LINES):
            twist = await get_host_twist(challenge, "\n".join(history))
            history.append(f"主持人突发：{twist}")
            print(f"TWIST: {twist}")

    final = await get_host_final(challenge, "\n".join(history))
    print(f"FINAL: {final}")


async def main() -> None:
    for challenge in CHALLENGE_BANK[:3]:
        await run_one(challenge)


if __name__ == "__main__":
    asyncio.run(main())

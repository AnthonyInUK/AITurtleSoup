"""
FastAPI Web 服务
启动：cd turtle-soup && python -m uvicorn web.app:app --reload --port 8000
"""

import json
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.background import BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from web.db import (
    get_my_results, get_result, find_match, get_recent_results, get_profile,
    create_room, get_room, join_room, submit_answer, set_room_reaction,
    update_game_state,
)
from web.game_engine import (
    MODES, init_game_state, apply_move, round_complete, process_round, get_mode,
)
from web.card_generator import generate_card

AI_USER_ID = "__ai__"
AI_NICKNAME = "AI"

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5742", "http://127.0.0.1:5742"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
HTML_PATH = Path(__file__).parent / "index.html"


# ── 页面 ──────────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def index():
    return HTML_PATH.read_text(encoding="utf-8")


# ── 游戏结果 ──────────────────────────────────────────────────────────────────

@app.get("/api/my/{user_id}")
async def my_results(user_id: str):
    results = get_my_results(user_id)
    for r in results:
        if r.get("full_log"):
            try: r["full_log"] = json.loads(r["full_log"])
            except: r["full_log"] = []
    return results


@app.get("/api/result/{result_id}")
async def view_result(result_id: int):
    r = get_result(result_id)
    if not r: raise HTTPException(status_code=404, detail="Not found")
    if r.get("full_log"):
        try: r["full_log"] = json.loads(r["full_log"])
        except: r["full_log"] = []
    return r


@app.get("/api/match/{result_id}")
async def match_result(result_id: int):
    matched = find_match(result_id)
    if not matched: return JSONResponse(content=None)
    if matched.get("full_log"):
        try: matched["full_log"] = json.loads(matched["full_log"])
        except: matched["full_log"] = []
    return matched


@app.get("/api/recent")
async def recent():
    return get_recent_results(30)


@app.get("/api/profile/{user_id}")
async def profile(user_id: str):
    p = get_profile(user_id)
    if not p: return JSONResponse(content=None)
    return p


# ── 游戏模式列表 ──────────────────────────────────────────────────────────────

@app.get("/api/modes")
async def list_modes():
    return MODES


# ── 对战房间 ──────────────────────────────────────────────────────────────────

class CreateRoomBody(BaseModel):
    user_id: str
    nickname: str
    topic: str
    game_mode: str = "casual"
    vs_ai: bool = False

class JoinRoomBody(BaseModel):
    user_id: str
    nickname: str

class MoveBody(BaseModel):
    user_id: str
    move: dict | str | None = None  # dict for death_by_ai {choice, answer}, str for others


@app.post("/api/room/create")
async def api_create_room(body: CreateRoomBody):
    if body.game_mode not in MODES:
        raise HTTPException(status_code=400, detail=f"Unknown game_mode: {body.game_mode}")
    game_state = await init_game_state(body.game_mode)
    room_id = create_room(
        topic=body.topic,
        p1_id=body.user_id,
        p1_nickname=body.nickname,
        game_mode=body.game_mode,
        game_state=game_state,
    )
    if body.vs_ai:
        join_room(room_id, AI_USER_ID, AI_NICKNAME)
    return {"room_id": room_id}


@app.get("/api/room/{room_id}")
async def api_get_room(room_id: str, user_id: str = ""):
    room = get_room(room_id)
    if not room: raise HTTPException(status_code=404, detail="Room not found")
    if room.get("game_state"):
        try:
            gs = json.loads(room["game_state"])
            # 海龟汤：隐藏完整真相（揭晓前）
            if gs.get("mode") == "turtle_soup":
                for rd in gs.get("rounds", []):
                    if not rd.get("reveal"):
                        rd.pop("full_story", None)
            # 卧底模式：隐藏对方密词
            if gs.get("mode") == "imposter" and user_id:
                if user_id == room["p1_id"]:
                    gs.pop("p2_word", None)
                elif user_id == room["p2_id"]:
                    gs.pop("p1_word", None)
                gs.pop("imposter_role", None)   # 也隐藏谁是卧底
            room["game_state"] = gs
        except:
            room["game_state"] = None
    return room


@app.post("/api/room/{room_id}/join")
async def api_join_room(room_id: str, body: JoinRoomBody):
    room = join_room(room_id, body.user_id, body.nickname)
    if room is None:
        raise HTTPException(status_code=400, detail="无法加入：房间已满或不存在")
    if room.get("game_state"):
        try: room["game_state"] = json.loads(room["game_state"])
        except: room["game_state"] = None
    return room


@app.post("/api/room/{room_id}/move")
async def api_move(room_id: str, body: MoveBody, bg: BackgroundTasks):
    room = get_room(room_id)
    if not room: raise HTTPException(status_code=404, detail="Room not found")

    gs_raw = room.get("game_state")
    if not gs_raw: raise HTTPException(status_code=400, detail="游戏状态未初始化")
    game_state = json.loads(gs_raw) if isinstance(gs_raw, str) else gs_raw

    # 判断用户角色
    if body.user_id == room["p1_id"]:
        role = "p1"
    elif body.user_id == room["p2_id"]:
        role = "p2"
    else:
        raise HTTPException(status_code=403, detail="你不在这个房间里")

    # 规范化动作：前端发 {type, value}，引擎只需要 value
    raw_move = body.move
    if isinstance(raw_move, dict):
        raw_move = raw_move.get("value", "")

    # 应用动作
    game_state = apply_move(game_state, role, raw_move)
    update_game_state(room_id, game_state)

    # 检测对手是否是 AI，如果是则调度 AI 动作
    ai_role = None
    if room["p2_id"] == AI_USER_ID and role == "p1":
        ai_role = "p2"
    elif room["p1_id"] == AI_USER_ID and role == "p2":
        ai_role = "p1"

    if ai_role and not round_complete(game_state):
        bg.add_task(
            _ai_move, room_id, game_state, ai_role,
            room["p1_nickname"], room["p2_nickname"] or AI_NICKNAME,
        )
    elif round_complete(game_state):
        # 本轮结束（双人同时完成或 AI 和人都完成）
        update_game_state(room_id, game_state, new_status="judging")
        bg.add_task(
            _advance_round, room_id, game_state,
            room["p1_nickname"], room["p2_nickname"] or AI_NICKNAME,
        )

    return {"ok": True}


async def _ai_move(room_id: str, game_state: dict, ai_role: str,
                   p1_nickname: str, p2_nickname: str):
    """后台：AI 思考片刻后提交动作，若本轮完成则推进。"""
    import asyncio
    await asyncio.sleep(1.5)   # 模拟 AI 思考延迟

    # 重新从 DB 读取最新状态，避免竞态
    room = get_room(room_id)
    if not room:
        return
    gs_raw = room.get("game_state")
    if not gs_raw:
        return
    game_state = json.loads(gs_raw) if isinstance(gs_raw, str) else gs_raw

    mode = get_mode(game_state["mode"])
    move_value = await mode.gen_ai_move(game_state, ai_role)
    game_state = apply_move(game_state, ai_role, move_value)
    update_game_state(room_id, game_state)

    if round_complete(game_state):
        update_game_state(room_id, game_state, new_status="judging")
        await _advance_round(room_id, game_state, p1_nickname, p2_nickname)


async def _advance_round(room_id: str, game_state: dict,
                          p1_nickname: str, p2_nickname: str):
    """后台：处理本轮结果，推进轮次或结束游戏。"""
    game_state = await process_round(game_state, p1_nickname, p2_nickname)
    new_status = "done" if game_state["status"] == "done" else "active"
    update_game_state(room_id, game_state, new_status=new_status)


# ── 结果卡 ────────────────────────────────────────────────────────────────────

_card_cache: dict[str, dict] = {}

@app.get("/api/room/{room_id}/card")
async def api_get_card(room_id: str):
    if room_id in _card_cache:
        return _card_cache[room_id]
    room = get_room(room_id)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    gs_raw = room.get("game_state")
    if not gs_raw:
        raise HTTPException(status_code=400, detail="无游戏数据")
    gs = json.loads(gs_raw) if isinstance(gs_raw, str) else gs_raw
    if gs.get("status") != "done":
        raise HTTPException(status_code=400, detail="游戏未结束")

    p1_name = room.get("p1_nickname") or "玩家1"
    p2_name = room.get("p2_nickname") or "AI"
    card = generate_card(gs, p1_name, p2_name)
    _card_cache[room_id] = card
    return card


# ── 兼容旧的 /answer 端点（转发给 /move）────────────────────────────────────

class AnswerBody(BaseModel):
    user_id: str
    answer: str

@app.post("/api/room/{room_id}/answer")
async def api_answer_compat(room_id: str, body: AnswerBody, bg: BackgroundTasks):
    return await api_move(room_id, MoveBody(user_id=body.user_id, move=body.answer), bg)

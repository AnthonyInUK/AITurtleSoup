"""
SQLite 数据层
存储游戏结果 + 用户品味画像，按画像相似度匹配玩家。
"""

import sqlite3
import json
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "social.db")


def _conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    return sqlite3.connect(os.path.abspath(DB_PATH))


def init_db():
    with _conn() as c:
        c.execute("""
        CREATE TABLE IF NOT EXISTS clash_results (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     TEXT NOT NULL,
            nickname    TEXT NOT NULL,
            topic       TEXT NOT NULL,
            user_answer TEXT NOT NULL,
            stance_tag  TEXT,
            ai_partner  TEXT NOT NULL,
            ai_response TEXT NOT NULL,
            key_quote   TEXT,
            full_log    TEXT,
            created_at  TEXT NOT NULL
        )
        """)
        c.execute("""
        CREATE TABLE IF NOT EXISTS user_profiles (
            user_id          TEXT PRIMARY KEY,
            nickname         TEXT NOT NULL,
            topic_interests  TEXT,   -- JSON list，如 ["亲密关系","知情权"]
            thinking_style   TEXT,   -- 如 "后果分析"
            expression       TEXT,   -- 如 "直接对抗"
            depth            TEXT,   -- "浅层" / "深度"
            game_count       INTEGER DEFAULT 0,
            updated_at       TEXT NOT NULL
        )
        """)
        c.execute("""
        CREATE TABLE IF NOT EXISTS game_rooms (
            id          TEXT PRIMARY KEY,
            topic       TEXT NOT NULL,
            status      TEXT NOT NULL DEFAULT 'waiting',
            p1_id       TEXT NOT NULL,
            p1_nickname TEXT NOT NULL,
            p2_id       TEXT,
            p2_nickname TEXT,
            p1_answer   TEXT,
            p2_answer   TEXT,
            ai_reaction TEXT,
            game_mode   TEXT NOT NULL DEFAULT 'opinion_clash',
            game_state  TEXT,
            created_at  TEXT NOT NULL,
            updated_at  TEXT NOT NULL
        )
        """)
        # 迁移：旧库没有 game_mode/game_state 列时自动补加
        for col, typedef in [("game_mode", "TEXT NOT NULL DEFAULT 'opinion_clash'"),
                              ("game_state", "TEXT")]:
            try:
                c.execute(f"ALTER TABLE game_rooms ADD COLUMN {col} {typedef}")
            except Exception:
                pass


# ── 游戏结果 ──────────────────────────────────────────────────────────────────

def save_result(
    user_id: str,
    nickname: str,
    topic: str,
    user_answer: str,
    stance_tag: str,
    ai_partner: str,
    ai_response: str,
    key_quote: str,
    full_log: list[dict],
) -> int:
    init_db()
    with _conn() as c:
        cur = c.execute("""
        INSERT INTO clash_results
            (user_id, nickname, topic, user_answer, stance_tag,
             ai_partner, ai_response, key_quote, full_log, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id, nickname, topic, user_answer, stance_tag,
            ai_partner, ai_response, key_quote,
            json.dumps(full_log, ensure_ascii=False),
            datetime.now().isoformat(timespec="seconds"),
        ))
        return cur.lastrowid


def get_my_results(user_id: str) -> list[dict]:
    init_db()
    with _conn() as c:
        c.row_factory = sqlite3.Row
        rows = c.execute("""
        SELECT * FROM clash_results WHERE user_id = ?
        ORDER BY created_at DESC
        """, (user_id,)).fetchall()
    return [dict(r) for r in rows]


def get_result(result_id: int) -> dict | None:
    init_db()
    with _conn() as c:
        c.row_factory = sqlite3.Row
        row = c.execute("SELECT * FROM clash_results WHERE id = ?", (result_id,)).fetchone()
    return dict(row) if row else None


def get_recent_results(limit: int = 20) -> list[dict]:
    init_db()
    with _conn() as c:
        c.row_factory = sqlite3.Row
        rows = c.execute("""
        SELECT r.id, r.nickname, r.topic, r.stance_tag, r.ai_partner, r.key_quote, r.created_at,
               p.topic_interests, p.thinking_style, p.expression
        FROM clash_results r
        LEFT JOIN user_profiles p ON r.user_id = p.user_id
        ORDER BY r.created_at DESC
        LIMIT ?
        """, (limit,)).fetchall()
    results = []
    for row in rows:
        d = dict(row)
        if d.get("topic_interests"):
            try:
                d["topic_interests"] = json.loads(d["topic_interests"])
            except Exception:
                d["topic_interests"] = []
        results.append(d)
    return results


# ── 用户画像 ──────────────────────────────────────────────────────────────────

def upsert_profile(user_id: str, nickname: str, taste: dict):
    """
    更新用户品味画像。
    topic_interests 取历史标签的并集（累积），其他字段取最新值。
    """
    init_db()
    with _conn() as c:
        c.row_factory = sqlite3.Row
        existing = c.execute(
            "SELECT * FROM user_profiles WHERE user_id = ?", (user_id,)
        ).fetchone()

        new_topics = set(taste.get("topic_interests", []))

        if existing:
            old_topics = set(json.loads(existing["topic_interests"] or "[]"))
            merged_topics = list(old_topics | new_topics)
            game_count = (existing["game_count"] or 0) + 1
            c.execute("""
            UPDATE user_profiles SET
                nickname        = ?,
                topic_interests = ?,
                thinking_style  = ?,
                expression      = ?,
                depth           = ?,
                game_count      = ?,
                updated_at      = ?
            WHERE user_id = ?
            """, (
                nickname,
                json.dumps(merged_topics, ensure_ascii=False),
                taste.get("thinking_style", ""),
                taste.get("expression", ""),
                taste.get("depth", "深度"),
                game_count,
                datetime.now().isoformat(timespec="seconds"),
                user_id,
            ))
        else:
            c.execute("""
            INSERT INTO user_profiles
                (user_id, nickname, topic_interests, thinking_style, expression, depth, game_count, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 1, ?)
            """, (
                user_id, nickname,
                json.dumps(list(new_topics), ensure_ascii=False),
                taste.get("thinking_style", ""),
                taste.get("expression", ""),
                taste.get("depth", "深度"),
                datetime.now().isoformat(timespec="seconds"),
            ))


def get_profile(user_id: str) -> dict | None:
    init_db()
    with _conn() as c:
        c.row_factory = sqlite3.Row
        row = c.execute(
            "SELECT * FROM user_profiles WHERE user_id = ?", (user_id,)
        ).fetchone()
    if not row:
        return None
    d = dict(row)
    try:
        d["topic_interests"] = json.loads(d["topic_interests"] or "[]")
    except Exception:
        d["topic_interests"] = []
    return d


# ── 匹配：按品味画像相似度 ────────────────────────────────────────────────────

def _profile_score(a: dict, b: dict) -> int:
    """两个画像的相似度分数。"""
    from game.taste import taste_score
    return taste_score(a, b)


def find_match(result_id: int) -> dict | None:
    """
    按品味画像匹配：
    1. 取发起者的用户画像
    2. 找所有其他用户的画像，按相似度排序
    3. 返回相似度最高的那个用户最近一条结果
    没有画像数据时退回到"同题不同人"
    """
    init_db()
    me_result = get_result(result_id)
    if not me_result:
        return None

    my_profile = get_profile(me_result["user_id"])

    if my_profile and my_profile.get("topic_interests"):
        with _conn() as c:
            c.row_factory = sqlite3.Row
            other_profiles = c.execute("""
            SELECT * FROM user_profiles WHERE user_id != ?
            """, (me_result["user_id"],)).fetchall()

        if other_profiles:
            # 按相似度评分
            scored = []
            for row in other_profiles:
                p = dict(row)
                try:
                    p["topic_interests"] = json.loads(p["topic_interests"] or "[]")
                except Exception:
                    p["topic_interests"] = []
                score = _profile_score(my_profile, p)
                scored.append((score, p))

            scored.sort(key=lambda x: -x[0])
            best_score, best_profile = scored[0]

            if best_score > 0:
                # 取这个用户最近的一条结果
                with _conn() as c:
                    c.row_factory = sqlite3.Row
                    row = c.execute("""
                    SELECT * FROM clash_results
                    WHERE user_id = ?
                    ORDER BY created_at DESC
                    LIMIT 1
                    """, (best_profile["user_id"],)).fetchone()
                if row:
                    result = dict(row)
                    result["_match_score"] = best_score
                    result["_match_reason"] = _match_reason(my_profile, best_profile)
                    if result.get("full_log"):
                        try:
                            result["full_log"] = json.loads(result["full_log"])
                        except Exception:
                            result["full_log"] = []
                    return result

    # fallback：同题不同人
    with _conn() as c:
        c.row_factory = sqlite3.Row
        row = c.execute("""
        SELECT * FROM clash_results
        WHERE topic = ? AND user_id != ?
        ORDER BY RANDOM() LIMIT 1
        """, (me_result["topic"], me_result["user_id"])).fetchone()

    if row:
        result = dict(row)
        result["_match_score"] = 0
        result["_match_reason"] = "同一道题，不同的人"
        if result.get("full_log"):
            try:
                result["full_log"] = json.loads(result["full_log"])
            except Exception:
                result["full_log"] = []
        return result

    return None


def _match_reason(a: dict, b: dict) -> str:
    """生成人类可读的匹配理由。"""
    a_topics = set(a.get("topic_interests", []))
    b_topics = set(b.get("topic_interests", []))
    common = list(a_topics & b_topics)

    parts = []
    if common:
        parts.append(f"都对「{'、'.join(common[:2])}」感兴趣")
    if a.get("thinking_style") == b.get("thinking_style") and a.get("thinking_style"):
        parts.append(f"思维方式都是{a['thinking_style']}")
    if a.get("depth") == b.get("depth"):
        parts.append("思考深度相近")

    return "，".join(parts) if parts else "气质相近"


# ── 对战房间 ──────────────────────────────────────────────────────────────────

import uuid


def create_room(topic: str, p1_id: str, p1_nickname: str,
                game_mode: str = "opinion_clash", game_state: dict | None = None) -> str:
    """创建房间，返回 room_id。"""
    init_db()
    room_id = uuid.uuid4().hex[:8]
    now = datetime.now().isoformat(timespec="seconds")
    gs_json = json.dumps(game_state, ensure_ascii=False) if game_state else None
    with _conn() as c:
        c.execute("""
        INSERT INTO game_rooms
            (id, topic, status, p1_id, p1_nickname, game_mode, game_state, created_at, updated_at)
        VALUES (?, ?, 'waiting', ?, ?, ?, ?, ?, ?)
        """, (room_id, topic, p1_id, p1_nickname, game_mode, gs_json, now, now))
    return room_id


def update_game_state(room_id: str, game_state: dict, new_status: str | None = None):
    """写回游戏状态 JSON，可选同时更新房间 status。"""
    now = datetime.now().isoformat(timespec="seconds")
    gs_json = json.dumps(game_state, ensure_ascii=False)
    with _conn() as c:
        if new_status:
            c.execute("UPDATE game_rooms SET game_state=?, status=?, updated_at=? WHERE id=?",
                      (gs_json, new_status, now, room_id))
        else:
            c.execute("UPDATE game_rooms SET game_state=?, updated_at=? WHERE id=?",
                      (gs_json, now, room_id))


def get_room(room_id: str) -> dict | None:
    init_db()
    with _conn() as c:
        c.row_factory = sqlite3.Row
        row = c.execute("SELECT * FROM game_rooms WHERE id = ?", (room_id,)).fetchone()
    return dict(row) if row else None


def join_room(room_id: str, p2_id: str, p2_nickname: str) -> dict | None:
    """P2 加入房间。返回更新后的房间，失败返回 None。"""
    init_db()
    now = datetime.now().isoformat(timespec="seconds")
    with _conn() as c:
        c.row_factory = sqlite3.Row
        room = c.execute("SELECT * FROM game_rooms WHERE id = ?", (room_id,)).fetchone()
        if not room:
            return None
        room = dict(room)
        # P1 自己"查看"，直接返回
        if room["p1_id"] == p2_id:
            return get_room(room_id)
        # 已有真实 P2（非自己）则拒绝
        if room["p2_id"] and room["p2_id"] != p2_id:
            return None
        # 已结束/裁判中的房间不覆盖状态
        new_status = room["status"] if room["status"] in ("done", "judging") else "active"
        c.execute("""
        UPDATE game_rooms SET p2_id=?, p2_nickname=?, status=?, updated_at=?
        WHERE id=?
        """, (p2_id, p2_nickname, new_status, now, room_id))
    return get_room(room_id)


def submit_answer(room_id: str, user_id: str, answer: str) -> dict | None:
    """提交答案。双方都提交后 status 变 'judging'。"""
    init_db()
    now = datetime.now().isoformat(timespec="seconds")
    with _conn() as c:
        c.row_factory = sqlite3.Row
        room = c.execute("SELECT * FROM game_rooms WHERE id = ?", (room_id,)).fetchone()
        if not room:
            return None
        room = dict(room)
        if user_id == room["p1_id"]:
            c.execute("UPDATE game_rooms SET p1_answer=?, updated_at=? WHERE id=?",
                      (answer, now, room_id))
            room["p1_answer"] = answer
        elif user_id == room["p2_id"]:
            c.execute("UPDATE game_rooms SET p2_answer=?, updated_at=? WHERE id=?",
                      (answer, now, room_id))
            room["p2_answer"] = answer
        else:
            return None

        # 检查是否双方都答完
        p1_ans = room["p1_answer"] if user_id != room["p1_id"] else answer
        p2_ans = room["p2_answer"] if user_id != room["p2_id"] else answer
        if p1_ans and p2_ans:
            c.execute("UPDATE game_rooms SET status='judging', updated_at=? WHERE id=?",
                      (now, room_id))

    return get_room(room_id)


def set_room_reaction(room_id: str, reaction: str):
    now = datetime.now().isoformat(timespec="seconds")
    with _conn() as c:
        c.execute("""
        UPDATE game_rooms SET ai_reaction=?, status='done', updated_at=? WHERE id=?
        """, (reaction, now, room_id))

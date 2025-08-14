import sqlite3
from pathlib import Path
from typing import Optional, List, Dict, Any

DB_PATH = Path(__file__).with_name("cricket.db")

SCHEMA = '''
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS matches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    total_overs INTEGER NOT NULL,
    team_a TEXT NOT NULL,
    team_b TEXT NOT NULL,
    team_a_players TEXT,
    team_b_players TEXT,
    common_players INTEGER DEFAULT 0,
    status TEXT DEFAULT 'created',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS innings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id INTEGER NOT NULL REFERENCES matches(id) ON DELETE CASCADE,
    number INTEGER NOT NULL,
    batting_team TEXT NOT NULL,
    bowling_team TEXT NOT NULL,
    total_runs INTEGER DEFAULT 0,
    wickets INTEGER DEFAULT 0,
    balls INTEGER DEFAULT 0,
    overs_completed INTEGER DEFAULT 0,
    target INTEGER,
    started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    completed_at DATETIME
);

CREATE TABLE IF NOT EXISTS deliveries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    innings_id INTEGER NOT NULL REFERENCES innings(id) ON DELETE CASCADE,
    over_number INTEGER NOT NULL,
    ball_in_over INTEGER NOT NULL,
    event TEXT NOT NULL,
    runs INTEGER NOT NULL DEFAULT 0,
    is_legal INTEGER NOT NULL,
    wicket INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
'''

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_conn() as conn:
        conn.executescript(SCHEMA)

def create_match(name: str, total_overs: int, team_a: str, team_b: str,
                 team_a_players=None, team_b_players=None, common_players=False) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO matches (name, total_overs, team_a, team_b, team_a_players, team_b_players, common_players) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (name, total_overs, team_a, team_b, team_a_players, team_b_players, 1 if common_players else 0)
        )
        match_id = cur.lastrowid
        conn.commit()
        return match_id

def list_matches() -> list:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, name, total_overs, team_a, team_b, status, created_at FROM matches ORDER BY id DESC"
        ).fetchall()
        return [dict(r) for r in rows]

def get_match(match_id: int) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM matches WHERE id = ?", (match_id,)).fetchone()
        return dict(row) if row else None

def set_match_status(match_id: int, status: str):
    with get_conn() as conn:
        conn.execute("UPDATE matches SET status=? WHERE id=?", (status, match_id))
        conn.commit()

def start_innings(match_id: int, number: int, batting_team: str, bowling_team: str, target: Optional[int]=None) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO innings (match_id, number, batting_team, bowling_team, target) VALUES (?, ?, ?, ?, ?)",
            (match_id, number, batting_team, bowling_team, target)
        )
        innings_id = cur.lastrowid
        conn.commit()
        return innings_id

def get_innings(match_id: int, number: int) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM innings WHERE match_id=? AND number=?",
            (match_id, number)
        ).fetchone()
        return dict(row) if row else None

def get_innings_by_id(innings_id: int) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM innings WHERE id=?", (innings_id,)).fetchone()
        return dict(row) if row else None

def update_innings_totals(innings_id: int, runs_delta: int, wicket_delta: int, legal_ball_delta: int):
    with get_conn() as conn:
        conn.execute(
            "UPDATE innings SET total_runs = total_runs + ?, wickets = wickets + ?, balls = balls + ? WHERE id = ?",
            (runs_delta, wicket_delta, legal_ball_delta, innings_id)
        )
        conn.execute(
            "UPDATE innings SET overs_completed = balls / 6 WHERE id = ?",
            (innings_id,)
        )
        conn.commit()

def record_delivery(innings_id: int, total_overs: int, event: str):
    LEGAL_EVENTS = {"0","1","2","3","4","6","W","W+1"}
    EXTRA_EVENTS = {"Wide","NoBall"}

    inn = get_innings_by_id(innings_id)
    if not inn:
        raise ValueError("Innings not found")
    if inn["completed_at"]:
        raise ValueError("Innings already completed")

    balls = inn["balls"]
    over_number = balls // 6 + 1
    ball_in_over = balls % 6 + 1

    if over_number > total_overs:
        raise ValueError("All overs completed")

    runs = 0
    wicket = 0
    is_legal = 0

    if event in LEGAL_EVENTS:
        is_legal = 1
        if event == "W":
            wicket = 1
        elif event == "W+1":
            runs = 1
            wicket = 1
        else:
            runs = int(event)
    elif event in EXTRA_EVENTS:
        runs = 1
    else:
        raise ValueError("Unknown event")

    with get_conn() as conn:
        conn.execute(
            "INSERT INTO deliveries (innings_id, over_number, ball_in_over, event, runs, is_legal, wicket) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (innings_id, over_number, ball_in_over, event, runs, is_legal, wicket)
        )
        conn.commit()

    update_innings_totals(innings_id, runs, wicket, 1 if is_legal else 0)

def undo_last_delivery(innings_id: int):
    with get_conn() as conn:
        last = conn.execute(
            "SELECT * FROM deliveries WHERE innings_id=? ORDER BY id DESC LIMIT 1",
            (innings_id,)
        ).fetchone()
        if not last:
            return False

        runs = last["runs"]
        wicket = last["wicket"]
        legal = last["is_legal"]

        conn.execute("DELETE FROM deliveries WHERE id=?", (last["id"],))
        conn.commit()

    update_innings_totals(innings_id, -runs, -wicket, -legal)
    return True

def list_deliveries(innings_id: int) -> list:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM deliveries WHERE innings_id=? ORDER BY id ASC",
            (innings_id,)
        ).fetchall()
        return [dict(r) for r in rows]

def complete_innings(innings_id: int):
    with get_conn() as conn:
        conn.execute("UPDATE innings SET completed_at=CURRENT_TIMESTAMP WHERE id=?", (innings_id,))
        conn.commit()

def compute_over_summaries(innings_id: int) -> List[Dict[str, Any]]:
    deliveries = list_deliveries(innings_id)
    overs = {}
    for d in deliveries:
        o = d["over_number"]
        overs.setdefault(o, {"runs":0,"wickets":0,"legal":0})
        overs[o]["runs"] += d["runs"]
        overs[o]["wickets"] += d["wicket"]
        if d["is_legal"]:
            overs[o]["legal"] += 1
    out = []
    for o in sorted(overs.keys()):
        out.append({
            "over": o,
            "runs_in_over": overs[o]["runs"],
            "wickets_in_over": overs[o]["wickets"],
            "legal_balls": overs[o]["legal"],
        })
    return out

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

from config import DATABASE_PATH


def _connect() -> sqlite3.Connection:
    path = Path(DATABASE_PATH)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def get_db():
    conn = _connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS user_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                original_text TEXT NOT NULL,
                target_lang TEXT NOT NULL,
                translated_text TEXT NOT NULL,
                timestamp TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS user_last_lang (
                user_id INTEGER PRIMARY KEY,
                last_lang TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_user_history_user_id
            ON user_history (user_id);
            """
        )


def get_last_lang(user_id: int) -> Optional[str]:
    with get_db() as conn:
        row = conn.execute(
            "SELECT last_lang FROM user_last_lang WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        return row["last_lang"] if row else None


def set_last_lang(user_id: int, lang_key: str) -> None:
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO user_last_lang (user_id, last_lang)
            VALUES (?, ?)
            ON CONFLICT(user_id) DO UPDATE SET last_lang = excluded.last_lang
            """,
            (user_id, lang_key),
        )


def add_translation(
    user_id: int,
    original_text: str,
    target_lang: str,
    translated_text: str,
) -> None:
    ts = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO user_history
            (user_id, original_text, target_lang, translated_text, timestamp)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, original_text, target_lang, translated_text, ts),
        )
        rows: List[sqlite3.Row] = list(
            conn.execute(
                """
                SELECT id FROM user_history
                WHERE user_id = ?
                ORDER BY id DESC
                """,
                (user_id,),
            )
        )
        if len(rows) > 3:
            ids_to_drop = [r["id"] for r in rows[3:]]
            conn.executemany(
                "DELETE FROM user_history WHERE id = ?",
                [(i,) for i in ids_to_drop],
            )


def get_history(user_id: int, limit: int = 3) -> List[Tuple[str, str, str, str]]:
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT original_text, target_lang, translated_text, timestamp
            FROM user_history
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
    return [(r["original_text"], r["target_lang"], r["translated_text"], r["timestamp"]) for r in rows]

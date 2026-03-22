"""
SQLite 資料庫模組 — 儲存每日行情紀錄
"""

import sqlite3
import json
from datetime import datetime
from config import DB_PATH


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    """建立資料表（若不存在）。"""
    with _get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS daily_reports (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                date        TEXT NOT NULL,
                code        TEXT NOT NULL,
                name        TEXT,
                close       REAL,
                high        REAL,
                low         REAL,
                change_pct  REAL,
                volume      INTEGER,
                rsi         REAL,
                ma20        REAL,
                dif         REAL,
                dea         REAL,
                raw_json    TEXT,
                created_at  TEXT DEFAULT (datetime('now', 'localtime'))
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_reports_date
            ON daily_reports(date)
        """)


def save_results(stocks: list[dict]):
    """將今日行情寫入資料庫。"""
    today = datetime.now().strftime("%Y-%m-%d")
    with _get_conn() as conn:
        conn.executemany(
            """
            INSERT INTO daily_reports
                (date, code, name, close, high, low, change_pct, volume, rsi, ma20, dif, dea, raw_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    today,
                    s["code"],
                    s["name"],
                    s["close"],
                    s["high"],
                    s["low"],
                    s["change_pct"],
                    s["volume"],
                    s["rsi"],
                    s["ma20"],
                    s["dif"],
                    s["dea"],
                    json.dumps(s, ensure_ascii=False),
                )
                for s in stocks
            ],
        )
    print(f"[DB] 已儲存 {len(stocks)} 筆行情（{today}）")


def get_results_by_date(date: str) -> list[dict]:
    """查詢指定日期的行情紀錄。"""
    with _get_conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM daily_reports WHERE date = ? ORDER BY code",
            (date,),
        ).fetchall()
    return [dict(r) for r in rows]


# 啟動時自動建表
init_db()

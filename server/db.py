# -*- coding: utf-8 -*-
"""随叫随到 — SQLite 数据层：笔记表 + FTS5 全文索引"""
import sqlite3
import time
from pathlib import Path

DB_PATH = Path(__file__).parent / "notes.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL DEFAULT '',
    content TEXT NOT NULL DEFAULT '',
    tags TEXT NOT NULL DEFAULT '[]',      -- JSON array
    source TEXT NOT NULL DEFAULT 'text',  -- text / voice / image / web
    pinned INTEGER NOT NULL DEFAULT 0,
    version INTEGER NOT NULL DEFAULT 1,   -- 版本向量同步用
    device_id TEXT NOT NULL DEFAULT '',
    updated_at REAL NOT NULL DEFAULT 0,
    deleted INTEGER NOT NULL DEFAULT 0    -- 软删除，同步用
);

CREATE VIRTUAL TABLE IF NOT EXISTS notes_fts USING fts5(
    title, content, tags, content='notes', content_rowid='id', tokenize='unicode61'
);

CREATE TRIGGER IF NOT EXISTS notes_ai AFTER INSERT ON notes BEGIN
    INSERT INTO notes_fts(rowid, title, content, tags)
    VALUES (new.id, new.title, new.content, new.tags);
END;
CREATE TRIGGER IF NOT EXISTS notes_ad AFTER DELETE ON notes BEGIN
    INSERT INTO notes_fts(notes_fts, rowid, title, content, tags)
    VALUES ('delete', old.id, old.title, old.content, old.tags);
END;
CREATE TRIGGER IF NOT EXISTS notes_au AFTER UPDATE ON notes BEGIN
    INSERT INTO notes_fts(notes_fts, rowid, title, content, tags)
    VALUES ('delete', old.id, old.title, old.content, old.tags);
    INSERT INTO notes_fts(rowid, title, content, tags)
    VALUES (new.id, new.title, new.content, new.tags);
END;
"""


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db() -> None:
    conn = get_conn()
    try:
        conn.executescript(SCHEMA)
        # 带几条示例数据，方便联调
        count = conn.execute("SELECT COUNT(*) c FROM notes").fetchone()["c"]
        if count == 0:
            now = time.time()
            samples = [
                ("高数极限", "lim(x→0) sinx/x = 1，老师说明确说期末必考",
                 '["高数","期末"]', "text"),
                ("英语六级词汇", "abandon 放弃、abnormal 异常的，阅读理解老出这些词",
                 '["英语","词汇"]', "text"),
                ("红黑树性质", "五条性质背下来，插入旋转是考点",
                 '["专业课","数据结构"]', "text"),
            ]
            for title, content, tags, source in samples:
                conn.execute(
                    "INSERT INTO notes (title, content, tags, source, updated_at) "
                    "VALUES (?,?,?,?,?)",
                    (title, content, tags, source, now),
                )
            conn.commit()
    finally:
        conn.close()

# -*- coding: utf-8 -*-
"""随叫随到 — FastAPI 后端
笔记 CRUD / 全文检索 / WebSocket 实时同步
启动: uvicorn main:app --reload --port 8787
"""
import json
import time
import uuid
from typing import Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from db import get_conn, init_db

DEVICE_ID = uuid.uuid4().hex[:8]

app = FastAPI(title="随叫随到 API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发期放开，联调用
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- Schemas ----------
class NoteIn(BaseModel):
    title: str = ""
    content: str = ""
    tags: list[str] = Field(default_factory=list)
    source: str = "text"          # text / voice / image / web
    pinned: bool = False


class NotePatch(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    tags: Optional[list[str]] = None
    pinned: Optional[bool] = None
    deleted: Optional[bool] = None


def row_to_dict(r) -> dict:
    return {
        "id": r["id"],
        "title": r["title"],
        "content": r["content"],
        "tags": json.loads(r["tags"]),
        "source": r["source"],
        "pinned": bool(r["pinned"]),
        "version": r["version"],
        "updated_at": r["updated_at"],
        "deleted": bool(r["deleted"]),
    }


# ---------- WebSocket 同步 ----------
class SyncHub:
    def __init__(self):
        self.clients: list[WebSocket] = []

    async def join(self, ws: WebSocket):
        await ws.accept()
        self.clients.append(ws)

    def leave(self, ws: WebSocket):
        if ws in self.clients:
            self.clients.remove(ws)

    async def broadcast(self, event: dict):
        dead = []
        for ws in self.clients:
            try:
                await ws.send_json(event)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.leave(ws)


hub = SyncHub()


# ---------- CRUD ----------
@app.get("/api/notes")
def list_notes(q: str = "", tag: str = "", include_deleted: bool = False):
    conn = get_conn()
    try:
        sql = "SELECT * FROM notes"
        where, params = [], []
        if not include_deleted:
            where.append("deleted = 0")
        if q:
            # FTS5 unicode61 不切中文，中文短查询用 LIKE 兜底
            where.append(
                "(id IN (SELECT rowid FROM notes_fts WHERE notes_fts MATCH ?) "
                "OR title LIKE ? OR content LIKE ? OR tags LIKE ?)"
            )
            like = f"%{q}%"
            params.extend([f'"{q}"', like, like, like])
        if tag:
            where.append("tags LIKE ?")
            params.append(f'%"{tag}"%')
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY pinned DESC, updated_at DESC LIMIT 200"
        rows = conn.execute(sql, params).fetchall()
        return {"items": [row_to_dict(r) for r in rows]}
    finally:
        conn.close()


@app.post("/api/notes", status_code=201)
async def create_note(note: NoteIn):
    conn = get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO notes (title, content, tags, source, pinned, device_id, updated_at) "
            "VALUES (?,?,?,?,?,?,?)",
            (note.title, note.content, json.dumps(note.tags, ensure_ascii=False),
             note.source, int(note.pinned), DEVICE_ID, time.time()),
        )
        conn.commit()
        nid = cur.lastrowid
        row = conn.execute("SELECT * FROM notes WHERE id=?", (nid,)).fetchone()
    finally:
        conn.close()
    await hub.broadcast({"type": "note.created", "note": row_to_dict(row)})
    return row_to_dict(row)


@app.get("/api/notes/{note_id}")
def get_note(note_id: int):
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM notes WHERE id=?", (note_id,)).fetchone()
    finally:
        conn.close()
    if not row or row["deleted"]:
        return {"error": "not found"}
    return row_to_dict(row)


@app.patch("/api/notes/{note_id}")
async def update_note(note_id: int, patch: NotePatch):
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM notes WHERE id=?", (note_id,)).fetchone()
        if not row:
            return {"error": "not found"}
        sets, params = [], []
        if patch.title is not None:
            sets.append("title=?"); params.append(patch.title)
        if patch.content is not None:
            sets.append("content=?"); params.append(patch.content)
        if patch.tags is not None:
            sets.append("tags=?"); params.append(json.dumps(patch.tags, ensure_ascii=False))
        if patch.pinned is not None:
            sets.append("pinned=?"); params.append(int(patch.pinned))
        if patch.deleted is not None:
            sets.append("deleted=?"); params.append(int(patch.deleted))
        if sets:
            sets.append("version=version+1")
            sets.append("updated_at=?"); params.append(time.time())
            params.append(note_id)
            conn.execute(f"UPDATE notes SET {', '.join(sets)} WHERE id=?", params)
            conn.commit()
        row = conn.execute("SELECT * FROM notes WHERE id=?", (note_id,)).fetchone()
    finally:
        conn.close()
    result = row_to_dict(row)
    event = "note.deleted" if patch.deleted else "note.updated"
    await hub.broadcast({"type": event, "note": result})
    return result


@app.delete("/api/notes/{note_id}")
async def delete_note(note_id: int):
    return await update_note(note_id, NotePatch(deleted=True))


# ---------- WebSocket ----------
@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await hub.join(ws)
    try:
        while True:
            msg = await ws.receive_json()
            # 客户端上报的变更也广播出去（多端互相同步）
            if msg.get("type") == "note.changed":
                await hub.broadcast(msg)
    except WebSocketDisconnect:
        hub.leave(ws)


@app.on_event("startup")
def startup():
    init_db()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8787)

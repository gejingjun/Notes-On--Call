const API_BASE = "http://127.0.0.1:8787/api";

export interface Note {
  id: number;
  title: string;
  content: string;
  tags: string[];
  source: string;
  pinned: boolean;
  version: number;
  updated_at: number;
  deleted: boolean;
}

export async function listNotes(q = "", tag = ""): Promise<Note[]> {
  const params = new URLSearchParams();
  if (q) params.set("q", q);
  if (tag) params.set("tag", tag);
  const res = await fetch(`${API_BASE}/notes?${params}`);
  const data = await res.json();
  return data.items ?? [];
}

export async function createNote(note: Partial<Note>): Promise<Note> {
  const res = await fetch(`${API_BASE}/notes`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      title: note.title ?? "",
      content: note.content ?? "",
      tags: note.tags ?? [],
      source: note.source ?? "text",
    }),
  });
  return res.json();
}

export async function deleteNote(id: number): Promise<void> {
  await fetch(`${API_BASE}/notes/${id}`, { method: "DELETE" });
}

/** 订阅 WebSocket 同步事件，任一端变更自动刷新 */
export function subscribeSync(onChange: () => void): () => void {
  let ws: WebSocket | null = null;
  let closed = false;
  let retry: ReturnType<typeof setTimeout>;

  const connect = () => {
    if (closed) return;
    ws = new WebSocket("ws://127.0.0.1:8787/ws");
    ws.onmessage = (e) => {
      try {
        const msg = JSON.parse(e.data);
        if (msg.type?.startsWith("note.")) onChange();
      } catch { /* ignore */ }
    };
    ws.onclose = () => {
      if (!closed) retry = setTimeout(connect, 2000);
    };
  };
  connect();

  return () => {
    closed = true;
    clearTimeout(retry);
    ws?.close();
  };
}

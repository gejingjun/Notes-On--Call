import { useCallback, useEffect, useState } from "react";
import { listNotes, createNote, deleteNote, subscribeSync, Note } from "./api";
import CaptureWindow from "./CaptureWindow";

function formatTime(ts: number): string {
  const d = new Date(ts * 1000);
  return `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
}

function NoteCard({ note, onDelete }: { note: Note; onDelete: (id: number) => void }) {
  return (
    <div className="card">
      <div className="card-head">
        <span className="card-title">{note.title || "无标题"}</span>
        <button className="icon-btn" title="删除" onClick={() => onDelete(note.id)}>×</button>
      </div>
      <div className="card-content">{note.content}</div>
      <div className="card-foot">
        <div className="tags">
          {note.tags.map((t) => <span key={t} className="tag">{t}</span>)}
        </div>
        <span className="time">{formatTime(note.updated_at)}</span>
      </div>
    </div>
  );
}

export default function App() {
  // 悬浮窗路由：index.html#capture 由 quick-capture 窗口加载
  const isCapture = window.location.hash === "#capture";
  if (isCapture) return <CaptureWindow />;

  const [notes, setNotes] = useState<Note[]>([]);
  const [query, setQuery] = useState("");
  const [saved, setSaved] = useState("");

  const refresh = useCallback(async () => {
    setNotes(await listNotes(query));
  }, [query]);

  useEffect(() => {
    refresh();
    // WebSocket 同步：任何端有变更自动刷新（多端实时同步的 MVP 形态）
    return subscribeSync(refresh);
  }, [refresh]);

  const handleDelete = async (id: number) => {
    await deleteNote(id);
    // 服务器会通过 WebSocket 广播 note.deleted，触发自动刷新
  };

  const handleQuickSave = async () => {
    if (!saved.trim()) return;
    await createNote({ title: saved.slice(0, 20), content: saved, tags: [], source: "text" });
    setSaved("");
  };

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="logo">
          <div className="logo-mark">随</div>
          <div>
            <div className="logo-name">随叫随到</div>
            <div className="logo-sub">记完就走，不耽误事</div>
          </div>
        </div>
        <nav className="nav">
          <button className="nav-item active">全部笔记</button>
          <button className="nav-item" onClick={handleQuickSave} style={{ opacity: 0 }}>.</button>
        </nav>
        <div className="sync-badge">
          <span className="dot" /> WebSocket 已连接
        </div>
      </aside>
      <main className="main">
        <header className="topbar">
          <input
            className="search"
            placeholder="搜笔记…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <span className="count">{notes.length} 条</span>
        </header>
        {notes.length === 0 ? (
          <div className="empty">还没有笔记，按 Ctrl+Shift+N 记一条</div>
        ) : (
          <div className="grid">
            {notes.map((n) => <NoteCard key={n.id} note={n} onDelete={handleDelete} />)}
          </div>
        )}
      </main>
    </div>
  );
}

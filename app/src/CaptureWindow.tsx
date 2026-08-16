import { useEffect, useRef, useState } from "react";
import { createNote } from "./api";
import { getCurrentWindow } from "@tauri-apps/api/window";

/**
 * 悬浮快速录入窗（quick-capture）
 * 桌面端 Ctrl+Shift+N 唤醒，输入后 Ctrl+Enter 保存并自动隐藏 —— 打开即写、写完即走
 * 在浏览器 dev 模式下 @tauri-apps/api 不可用时降级为纯 Web 表单
 */
export default function CaptureWindow() {
  const [text, setText] = useState("");
  const [status, setStatus] = useState<"idle" | "saving" | "done">("idle");
  const inputRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  const save = async () => {
    if (!text.trim() || status === "saving") return;
    setStatus("saving");
    try {
      await createNote({ title: text.slice(0, 20), content: text, tags: [], source: "text" });
      setStatus("done");
      setText("");
      setTimeout(async () => {
        setStatus("idle");
        try {
          // Tauri 环境下保存后隐藏窗口
          await getCurrentWindow().hide();
        } catch { /* 浏览器模式忽略 */ }
      }, 600);
    } catch {
      setStatus("idle");
    }
  };

  return (
    <div className="capture">
      <div className="capture-title">想到什么，先记下来</div>
      <textarea
        ref={inputRef}
        className="capture-input"
        placeholder="直接写，Ctrl+Enter 保存…"
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => {
          if (e.ctrlKey && e.key === "Enter") save();
          if (e.key === "Escape") {
            try { getCurrentWindow().hide(); } catch { /* noop */ }
          }
        }}
      />
      <div className="capture-foot">
        <span className="capture-status">
          {status === "saving" ? "保存中…" : status === "done" ? "已存好 ✓" : "Ctrl+Enter 保存 · Esc 关闭"}
        </span>
        <button className="capture-btn" onClick={save} disabled={!text.trim()}>记下</button>
      </div>
    </div>
  );
}

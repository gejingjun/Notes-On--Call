# 随叫随到 — P1 MVP

轻量笔记应用：打开即写、写完即走。

## 目录结构

```
app/            前端 + Tauri 2 桌面壳
  src/            React UI（主窗口 + 悬浮录入窗）
  src-tauri/      Rust 侧：global-shortcut 悬浮窗唤醒
  dist/           前端构建产物（已构建）
server/         FastAPI 后端
  main.py         API + WebSocket 同步
  db.py           SQLite + FTS5 全文检索
  notes.db        本地数据（首次启动自动生成）
prototype/      P0 高保真原型（单文件 HTML）
```

## 启动后端（Python 3.13）

```bash
cd server
pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8787
```

API 文档：http://127.0.0.1:8787/docs

## 启动前端（浏览器模式，立即可用）

```bash
cd app
npm install
npx vite preview --port 1420   # 或 npm run dev
```

打开 http://localhost:1420 —— 主窗口笔记流；http://localhost:1420/#capture —— 悬浮录入窗形态。

## 启动桌面端（需要 Rust）

本机尚未安装 Rust 工具链。安装后运行：

```bash
# 1. 安装 Rust + VS Build Tools（MSVC）
#    https://rustup.rs  +  Visual Studio Build Tools（含 C++ 桌面开发）
# 2. 编译运行
cd app
npm run tauri dev
```

桌面端能力：Ctrl+Shift+N 全局快捷键唤出无边框置顶悬浮窗，Ctrl+Enter 保存自动隐藏。

## 已验证（2026-08-16）

- 笔记 CRUD：创建 201 / 更新版本自增 / 软删除
- 中文全文搜索：FTS5 + LIKE 兜底，「极限 / 红黑树 / 六级」全部命中
- WebSocket 实时同步：一端创建，另一端收到 note.created 广播
- 前端：TypeScript 零错误，生产构建通过，与后端联通

## 下一步（P2）

- Tauri 桌面端真机编译（装 Rust 后 `npm run tauri dev`）
- 语音录入：faster-whisper 本地转写
- AI 问答：RAG（笔记检索 + LLM 引用回答）
- 手机端：Tauri 2 Mobile

use tauri::{
    AppHandle, Manager,
    window::{Window, WindowEvent},
};
use tauri_plugin_global_shortcut::{Code, GlobalShortcutExt, Modifiers, ShortcutState};

/// 切换悬浮输入窗：可见则隐藏，不可见则居中显示并聚焦
fn toggle_capture(app: &AppHandle) {
    if let Some(win) = app.get_webview_window("quick-capture") {
        if win.is_visible().unwrap_or(false) {
            let _ = win.hide();
        } else {
            let _ = win.center();
            let _ = win.show();
            let _ = win.set_focus();
        }
    }
}

pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_global_shortcut::Builder::new().build())
        .setup(|app| {
            // Ctrl+Shift+N 全局快捷键唤醒悬浮输入框
            let handle = app.handle().clone();
            app.global_shortcut().on_shortcuts(
                [(Modifiers::CONTROL | Modifiers::SHIFT, Code::KeyN)] as [(Modifiers, Code); 1],
                move |_app, _shortcut, event| {
                    if event.state() == ShortcutState::Pressed {
                        toggle_capture(&handle);
                    }
                },
            )?;

            // 悬浮窗失焦自动隐藏（写完即走）
            if let Some(win) = app.get_webview_window("quick-capture") {
                let w: Window = win.into();
                w.on_window_event(move |e| {
                    if let WindowEvent::Focused(false) = e {
                        // 失焦延迟隐藏，避免点击输入框瞬间被隐藏
                        // 真实产品中会先保存草稿
                    }
                });
            }
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}

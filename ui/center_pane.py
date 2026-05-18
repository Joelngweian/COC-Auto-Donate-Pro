# -*- coding: utf-8 -*-
import customtkinter as ctk
import time

COLOR_BG_CARD = "#18181b"
COLOR_BORDER = "#27272a"
COLOR_ACCENT = "#10b981"
COLOR_ACCENT_HOVER = "#059669"
COLOR_STOP = "#ef4444"
COLOR_STOP_HOVER = "#dc2626"
COLOR_TEXT_MAIN = "#f4f4f5"
COLOR_TEXT_SUB = "#a1a1aa"
COLOR_LOG_BG = "#000000"

TAG_COLORS = {
    'system': '#38bdf8',
    'donate': '#34d399',
    'warning': '#fbbf24',
    'error': '#f87171',
    'request': '#c084fc',
    'debug': '#9ca3af',
    'info': '#e4e4e7',
}

class CenterPane(ctk.CTkFrame):
    def __init__(self, parent, engine, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.engine = engine
        self._start_time = None

        # ─── Top Control Box ───
        top_box = ctk.CTkFrame(self, fg_color=COLOR_BG_CARD, corner_radius=16, border_color=COLOR_BORDER, border_width=1, height=140)
        top_box.pack(fill="x", pady=(0, 16))
        top_box.pack_propagate(False)

        # Huge Button
        self.toggle_btn = ctk.CTkButton(
            top_box, text="▶ INITIATE", font=("Microsoft YaHei", 24, "bold"),
            fg_color=COLOR_ACCENT, hover_color=COLOR_ACCENT_HOVER, text_color="#000000", corner_radius=12,
            command=self._toggle
        )
        self.toggle_btn.pack(side="left", fill="both", expand=True, padx=24, pady=24)

        # Status & Timer
        status_frame = ctk.CTkFrame(top_box, fg_color="transparent")
        status_frame.pack(side="right", fill="y", padx=(0, 32), pady=32)

        self.status_label = ctk.CTkLabel(status_frame, text="STANDBY", font=("Microsoft YaHei", 14, "bold"), text_color=COLOR_TEXT_SUB)
        self.status_label.pack(anchor="e")

        self.timer_label = ctk.CTkLabel(status_frame, text="00:00:00", font=("Consolas", 42, "bold"), text_color="#3f3f46")
        self.timer_label.pack(anchor="e", pady=(4, 0))

        # ─── Log Box ───
        log_box = ctk.CTkFrame(self, fg_color=COLOR_BG_CARD, corner_radius=16, border_color=COLOR_BORDER, border_width=1)
        log_box.pack(fill="both", expand=True)

        header = ctk.CTkFrame(log_box, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(20, 12))
        ctk.CTkLabel(header, text="TERMINAL OUTPUT", font=("Microsoft YaHei", 13, "bold"), text_color=COLOR_TEXT_SUB).pack(side="left")
        ctk.CTkButton(
            header, text="CLEAR", width=60, height=28, font=("Microsoft YaHei", 11, "bold"),
            fg_color="#27272a", hover_color="#3f3f46", corner_radius=6, command=self._clear_log
        ).pack(side="right")

        self.log_textbox = ctk.CTkTextbox(
            log_box, font=("Consolas", 13), fg_color=COLOR_LOG_BG, text_color=COLOR_TEXT_MAIN,
            corner_radius=12, wrap="word", state="disabled", activate_scrollbars=True
        )
        self.log_textbox.pack(fill="both", expand=True, padx=20, pady=(0, 20))

    def _toggle(self):
        if self.engine.is_running:
            self._stop()
        else:
            self._start()

    def _start(self):
        self.engine.start()
        self._start_time = time.time()
        self.toggle_btn.configure(text="■ TERMINATE", fg_color=COLOR_STOP, hover_color=COLOR_STOP_HOVER, text_color="#ffffff")
        self.status_label.configure(text="● RUNNING", text_color=COLOR_ACCENT)
        self.timer_label.configure(text_color=COLOR_TEXT_MAIN)
        self._update_timer()

    def _stop(self):
        self.engine.stop()
        self._start_time = None
        self.toggle_btn.configure(text="▶ INITIATE", fg_color=COLOR_ACCENT, hover_color=COLOR_ACCENT_HOVER, text_color="#000000")
        self.status_label.configure(text="STANDBY", text_color=COLOR_TEXT_SUB)
        self.timer_label.configure(text_color="#3f3f46")

    def _update_timer(self):
        if self._start_time is None:
            return
        elapsed = int(time.time() - self._start_time)
        h, m, s = elapsed // 3600, (elapsed % 3600) // 60, elapsed % 60
        self.timer_label.configure(text="{:02d}:{:02d}:{:02d}".format(h, m, s))
        self.after(1000, self._update_timer)

    def _clear_log(self):
        self.log_textbox.configure(state="normal")
        self.log_textbox.delete("1.0", "end")
        self.log_textbox.configure(state="disabled")

    def append_log(self, text, tag='info'):
        self.log_textbox.configure(state="normal")
        timestamp = time.strftime("%H:%M:%S")
        line = f"[{timestamp}] {text}\n"
        self.log_textbox.insert("end", line)
        
        line_count = int(self.log_textbox.index('end-1c').split('.')[0])
        if line_count > 500:
            self.log_textbox.delete("1.0", "50.0")
        self.log_textbox.see("end")
        self.log_textbox.configure(state="disabled")

    def on_engine_stopped(self):
        if self._start_time:
            self._stop()

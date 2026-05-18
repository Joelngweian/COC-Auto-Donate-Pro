# -*- coding: utf-8 -*-
import customtkinter as ctk

# Colors
COLOR_BG_CARD = "#18181b"
COLOR_BORDER = "#27272a"
COLOR_ACCENT = "#10b981"
COLOR_ACCENT_HOVER = "#059669"
COLOR_TEXT_MAIN = "#f4f4f5"
COLOR_TEXT_SUB = "#a1a1aa"
COLOR_INPUT_BG = "#09090b"

TROOP_OPTIONS = {
    9: '龙', 13: '电龙', 2: '弓箭手', 1: '野蛮人', 7: '法师',
    6: '气球', 10: '皮卡', 8: '天使', 3: '胖子', 15: '野猪骑士',
}

HOTKEY_OPTIONS = ['F5', 'F6', 'F7', 'F8', 'F9', 'F10', 'F11', 'F12']

class LeftPane(ctk.CTkFrame):
    def __init__(self, parent, config, on_save, on_templates_click, **kwargs):
        super().__init__(parent, fg_color=COLOR_BG_CARD, corner_radius=16, 
                         border_color=COLOR_BORDER, border_width=1, **kwargs)
        self.config = config
        self.on_save = on_save

        # Title
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(24, 16))
        ctk.CTkLabel(header, text="PARAMETERS", font=("Microsoft YaHei", 16, "bold"), text_color=COLOR_TEXT_MAIN).pack(side="left")

        # Scrollable Area
        self.scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll.pack(fill="both", expand=True, padx=8, pady=(0, 16))

        # Variables
        self.troop_conf_var = ctk.DoubleVar(value=config.get('troop_confidence', 0.88))
        self.req_conf_var = ctk.DoubleVar(value=config.get('request_confidence', 0.88))
        self.scroll_var = ctk.IntVar(value=config.get('max_scroll_attempts', 4))
        
        default_items = config.get('default_donate_items', [9])
        self.default_troop_var = ctk.StringVar(value=TROOP_OPTIONS.get(default_items[0], '龙') if default_items else '龙')
        self.default_count_var = ctk.IntVar(value=config.get('default_request_count', 1))
        self.cooldown_var = ctk.IntVar(value=config.get('handled_request_cooldown', 120))
        self.strict_var = ctk.BooleanVar(value=config.get('strict_request_match', True))
        
        self.click_troops_var = ctk.DoubleVar(value=config.get('click_delay_troops', 0.3))
        self.click_spells_var = ctk.DoubleVar(value=config.get('click_delay_spells', 0.3))
        self.panel_delay_var = ctk.DoubleVar(value=config.get('panel_open_delay', 1.2))
        self.hotkey_var = ctk.StringVar(value=config.get('stop_hotkey', 'F5'))

        # Builders
        self._build_slider("Troop Confidence", self.troop_conf_var, 0.5, 1.0)
        self._build_slider("Request Confidence", self.req_conf_var, 0.5, 1.0)
        self._build_entry("Max Scroll Attempts", self.scroll_var)
        self._build_separator()

        self._build_dropdown("Default Troop Fallback", self.default_troop_var, list(TROOP_OPTIONS.values()))
        self._build_entry("OCR Fail Default Count", self.default_count_var)
        self._build_entry("Request Cooldown (s)", self.cooldown_var)
        self._build_switch("Strict Match Verif", self.strict_var)
        self._build_separator()

        self._build_slider("Troop Click Delay (s)", self.click_troops_var, 0.1, 1.0)
        self._build_slider("Spell Click Delay (s)", self.click_spells_var, 0.1, 1.0)
        self._build_slider("Panel Open Delay (s)", self.panel_delay_var, 0.5, 3.0)
        self._build_separator()

        self._build_dropdown("Global Kill Switch", self.hotkey_var, HOTKEY_OPTIONS)

        # Actions Bottom
        action_frame = ctk.CTkFrame(self, fg_color="transparent")
        action_frame.pack(fill="x", padx=16, pady=(0, 20))

        ctk.CTkButton(
            action_frame, text="VIEW TEMPLATES", height=40, font=("Microsoft YaHei", 12, "bold"),
            fg_color="transparent", border_color=COLOR_BORDER, border_width=1,
            hover_color="#27272a", text_color=COLOR_TEXT_MAIN, corner_radius=8,
            command=on_templates_click
        ).pack(fill="x", pady=(0, 12))

        ctk.CTkButton(
            action_frame, text="APPLY SETTINGS", height=46, font=("Microsoft YaHei", 13, "bold"),
            fg_color=COLOR_ACCENT, hover_color=COLOR_ACCENT_HOVER, text_color="#000000", corner_radius=8,
            command=self._apply_settings
        ).pack(fill="x")

        self.save_hint = ctk.CTkLabel(action_frame, text="", font=("Microsoft YaHei", 11, "bold"), text_color=COLOR_ACCENT, height=20)
        self.save_hint.pack(pady=(4, 0))

    def _build_separator(self):
        sep = ctk.CTkFrame(self.scroll, height=1, fg_color=COLOR_BORDER)
        sep.pack(fill="x", padx=12, pady=16)

    def _build_slider(self, label, var, min_v, max_v):
        frame = ctk.CTkFrame(self.scroll, fg_color="transparent")
        frame.pack(fill="x", padx=12, pady=8)
        
        top = ctk.CTkFrame(frame, fg_color="transparent")
        top.pack(fill="x")
        ctk.CTkLabel(top, text=label, font=("Microsoft YaHei", 12), text_color=COLOR_TEXT_MAIN).pack(side="left")
        val_lbl = ctk.CTkLabel(top, text="{:.2f}".format(var.get()), font=("Consolas", 12, "bold"), text_color=COLOR_ACCENT)
        val_lbl.pack(side="right")

        def update(v):
            var.set(round(float(v), 2))
            val_lbl.configure(text="{:.2f}".format(var.get()))

        ctk.CTkSlider(
            frame, from_=min_v, to=max_v, variable=var,
            fg_color=COLOR_INPUT_BG, progress_color=COLOR_ACCENT, button_color=COLOR_ACCENT,
            height=12, button_length=12, command=update
        ).pack(fill="x", pady=(6, 0))

    def _build_entry(self, label, var):
        frame = ctk.CTkFrame(self.scroll, fg_color="transparent")
        frame.pack(fill="x", padx=12, pady=8)
        ctk.CTkLabel(frame, text=label, font=("Microsoft YaHei", 12), text_color=COLOR_TEXT_MAIN).pack(side="left")
        ctk.CTkEntry(
            frame, width=60, height=28, font=("Consolas", 12, "bold"), textvariable=var,
            fg_color=COLOR_INPUT_BG, border_color=COLOR_BORDER, border_width=1, text_color=COLOR_ACCENT, justify="center"
        ).pack(side="right")

    def _build_dropdown(self, label, var, options):
        frame = ctk.CTkFrame(self.scroll, fg_color="transparent")
        frame.pack(fill="x", padx=12, pady=8)
        ctk.CTkLabel(frame, text=label, font=("Microsoft YaHei", 12), text_color=COLOR_TEXT_MAIN).pack(side="left")
        ctk.CTkOptionMenu(
            frame, variable=var, values=options, width=90, height=28,
            font=("Microsoft YaHei", 12, "bold"), fg_color=COLOR_INPUT_BG, button_color=COLOR_BORDER,
            text_color=COLOR_ACCENT, dropdown_fg_color=COLOR_BG_CARD, corner_radius=6
        ).pack(side="right")

    def _build_switch(self, label, var):
        frame = ctk.CTkFrame(self.scroll, fg_color="transparent")
        frame.pack(fill="x", padx=12, pady=8)
        ctk.CTkLabel(frame, text=label, font=("Microsoft YaHei", 12), text_color=COLOR_TEXT_MAIN).pack(side="left")
        ctk.CTkSwitch(
            frame, text="", variable=var, onvalue=True, offvalue=False,
            fg_color=COLOR_INPUT_BG, progress_color=COLOR_ACCENT,
            button_color="#ffffff", button_hover_color="#f4f4f5", switch_width=36, switch_height=18
        ).pack(side="right")

    def _apply_settings(self):
        reverse_troop = {v: k for k, v in TROOP_OPTIONS.items()}
        troop_name = self.default_troop_var.get()
        default_item = reverse_troop.get(troop_name, 9)

        self.config.update({
            'troop_confidence': round(self.troop_conf_var.get(), 2),
            'request_confidence': round(self.req_conf_var.get(), 2),
            'stop_hotkey': self.hotkey_var.get(),
            'default_donate_items': [default_item],
            'default_request_count': self.default_count_var.get(),
            'handled_request_cooldown': self.cooldown_var.get(),
            'strict_request_match': self.strict_var.get(),
            'max_scroll_attempts': self.scroll_var.get(),
            'click_delay_troops': round(self.click_troops_var.get(), 2),
            'click_delay_spells': round(self.click_spells_var.get(), 2),
            'panel_open_delay': round(self.panel_delay_var.get(), 2),
        })
        self.on_save(self.config)
        self.save_hint.configure(text="APPLIED")
        self.after(1500, lambda: self.save_hint.configure(text=""))

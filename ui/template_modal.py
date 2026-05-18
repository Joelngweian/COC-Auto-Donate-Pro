# -*- coding: utf-8 -*-
import customtkinter as ctk
from PIL import Image
import os

COLOR_BG_BASE = "#09090b"
COLOR_BG_CARD = "#18181b"
COLOR_BORDER = "#27272a"
COLOR_ACCENT = "#10b981"
COLOR_TEXT_MAIN = "#f4f4f5"
COLOR_TEXT_SUB = "#a1a1aa"

TROOP_NAMES = {
    '1': '野蛮人', '2': '弓箭手', '3': '胖子', '4': '哥布林', '5': '炸弹人',
    '6': '气球', '7': '法师', '8': '天使', '9': '龙', '10': '皮卡',
    '11': '龙宝宝', '12': '矿工', '13': '电龙', '14': '亡灵', '15': '野猪骑士',
    '16': '野猪', '17': '武神', '18': '石头人', '19': '女巫', '20': '天狗',
    '21': '投石手', '22': '冰人', '23': '英雄猎手', '24': '蓝胖',
    'a': '雷电', 'b': '治疗', 'c': '狂暴', 'd': '弹跳', 'e': '冰冻',
    'f': '复制', 'g': '隐身', 'h': '毒药', 'i': '地震', 'j': '疾速',
    'k': '骷髅', 'l': '蝙蝠',
    'G1': '攻城车', 'G2': '飞艇', 'G3': '大气球',
    'G4': '训练营', 'G5': '滚木车', 'G6': '投石车',
}

TEMPLATE_DIRS = {
    'DONATION PANEL': 'troops/google_play',
    'CHAT REQUESTS': 'troops/request_chat_google_play',
}

class TemplateModal(ctk.CTkToplevel):
    def __init__(self, parent, base_dir):
        super().__init__(parent)
        self.title("Template Gallery")
        self.geometry("900x600")
        self.configure(fg_color=COLOR_BG_BASE)
        self.base_dir = base_dir
        self._ctk_images = []

        # Make it modal
        self.transient(parent)
        self.grab_set()

        # Top Bar
        top_bar = ctk.CTkFrame(self, fg_color="transparent")
        top_bar.pack(fill="x", padx=24, pady=24)

        self.tab_var = ctk.StringVar(value='DONATION PANEL')
        
        tab_container = ctk.CTkFrame(top_bar, fg_color="transparent")
        tab_container.pack(side="left")
        
        for name in TEMPLATE_DIRS:
            ctk.CTkRadioButton(
                tab_container, text=name, variable=self.tab_var, value=name,
                font=("Microsoft YaHei", 14, "bold"), text_color=COLOR_TEXT_MAIN,
                fg_color=COLOR_ACCENT, hover_color="#059669",
                border_color=COLOR_BORDER, border_width_unchecked=2,
                command=self._refresh
            ).pack(side="left", padx=(0, 30))

        self.count_label = ctk.CTkLabel(top_bar, text="", font=("Microsoft YaHei", 13, "bold"), text_color=COLOR_TEXT_SUB)
        self.count_label.pack(side="right", padx=(0, 10))

        # Grid
        self.grid_scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.grid_scroll.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        self._refresh()

    def _refresh(self):
        for w in self.grid_scroll.winfo_children():
            w.destroy()
        self._ctk_images.clear()

        dir_name = TEMPLATE_DIRS.get(self.tab_var.get(), '')
        full_path = os.path.join(self.base_dir, dir_name)

        if not os.path.isdir(full_path):
            ctk.CTkLabel(self.grid_scroll, text=f"NOT FOUND: {dir_name}", font=("Microsoft YaHei", 16, "bold"), text_color="#ef4444").pack(pady=80)
            self.count_label.configure(text="0 INDEXED")
            return

        files = sorted([f for f in os.listdir(full_path) if f.lower().endswith('.png')],
                       key=lambda x: self._sort_key(x))

        self.count_label.configure(text=f"{len(files)} INDEXED")

        cols = 5
        for c in range(cols):
            self.grid_scroll.grid_columnconfigure(c, weight=1)

        for idx, filename in enumerate(files):
            row, col = divmod(idx, cols)
            fpath = os.path.join(full_path, filename)
            tid = filename.replace('.png', '')
            name = TROOP_NAMES.get(tid, tid)

            card = ctk.CTkFrame(
                self.grid_scroll, fg_color=COLOR_BG_CARD, corner_radius=12, 
                border_color=COLOR_BORDER, border_width=1, width=140, height=160
            )
            card.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")
            card.grid_propagate(False)

            try:
                pil_img = Image.open(fpath)
                pil_img.thumbnail((70, 70), Image.Resampling.LANCZOS)
                ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(70, 70))
                self._ctk_images.append(ctk_img)
                
                img_bg = ctk.CTkFrame(card, fg_color=COLOR_BG_BASE, corner_radius=8, width=80, height=80)
                img_bg.pack(pady=(16, 10))
                img_bg.pack_propagate(False)
                ctk.CTkLabel(img_bg, text="", image=ctk_img).pack(expand=True)
            except Exception:
                pass

            ctk.CTkLabel(card, text=name, font=("Microsoft YaHei", 13, "bold"), text_color=COLOR_TEXT_MAIN).pack()

    @staticmethod
    def _sort_key(filename):
        tid = filename.replace('.png', '')
        try:
            return (0, int(tid))
        except ValueError:
            if tid.startswith('G'): return (2, tid)
            return (1, tid)

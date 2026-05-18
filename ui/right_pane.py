# -*- coding: utf-8 -*-
import customtkinter as ctk
import os
import re
from PIL import Image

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
REVERSE_TROOP = {v: k for k, v in TROOP_NAMES.items()}

class RightPane(ctk.CTkFrame):
    def __init__(self, parent, base_dir, **kwargs):
        super().__init__(parent, fg_color=COLOR_BG_CARD, corner_radius=16, 
                         border_color=COLOR_BORDER, border_width=1, **kwargs)
        self.base_dir = base_dir
        self.donate_stats = {}
        self._ctk_images = {}

        # Title
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(24, 8))
        ctk.CTkLabel(header, text="DONATIONS", font=("Microsoft YaHei", 16, "bold"), text_color=COLOR_TEXT_MAIN).pack(side="left")

        # Total
        total_frame = ctk.CTkFrame(self, fg_color="transparent")
        total_frame.pack(fill="x", padx=20, pady=(0, 16))
        ctk.CTkLabel(total_frame, text="TOTAL SENT", font=("Microsoft YaHei", 11, "bold"), text_color=COLOR_TEXT_SUB).pack(side="left", pady=(12, 0))
        self.total_label = ctk.CTkLabel(total_frame, text="0", font=("Microsoft YaHei", 42, "bold"), text_color=COLOR_ACCENT)
        self.total_label.pack(side="right")

        # Scrollable list
        self.scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll.pack(fill="both", expand=True, padx=8, pady=(0, 16))

    def update_stats(self, line):
        match = re.search(r'捐出(.+?)(\d+)个', line)
        if match:
            name = match.group(1)
            count = int(match.group(2))
            if count > 0:
                self.donate_stats[name] = self.donate_stats.get(name, 0) + count
                self._refresh_ui()

    def _refresh_ui(self):
        for w in self.scroll.winfo_children():
            w.destroy()
        
        total = sum(self.donate_stats.values())
        self.total_label.configure(text=str(total))
        
        for name, count in sorted(self.donate_stats.items(), key=lambda x: -x[1]):
            # Item Card
            row = ctk.CTkFrame(self.scroll, fg_color="#27272a", corner_radius=12, height=64)
            row.pack(fill="x", pady=6, padx=8)
            row.pack_propagate(False)
            
            tid = REVERSE_TROOP.get(name)
            if tid:
                img_path = os.path.join(self.base_dir, 'troops', 'request_chat_google_play', f'{tid}.png')
                if not os.path.exists(img_path):
                    img_path = os.path.join(self.base_dir, 'troops', 'google_play', f'{tid}.png')
                
                if os.path.exists(img_path):
                    if tid not in self._ctk_images:
                        try:
                            pil_img = Image.open(img_path)
                            pil_img.thumbnail((44, 44), Image.Resampling.LANCZOS)
                            self._ctk_images[tid] = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(44, 44))
                        except Exception:
                            pass
                    
                    if tid in self._ctk_images:
                        img_bg = ctk.CTkFrame(row, fg_color="#18181b", corner_radius=8, width=50, height=50)
                        img_bg.pack(side="left", padx=(8, 8), pady=7)
                        img_bg.pack_propagate(False)
                        ctk.CTkLabel(img_bg, text="", image=self._ctk_images[tid]).pack(expand=True)
                        
            text_frame = ctk.CTkFrame(row, fg_color="transparent")
            text_frame.pack(side="left", fill="both", expand=True)
            ctk.CTkLabel(text_frame, text=name, font=("Microsoft YaHei", 13, "bold"), text_color=COLOR_TEXT_MAIN).pack(side="left", padx=2)
            
            count_frame = ctk.CTkFrame(row, fg_color="#09090b", corner_radius=8)
            count_frame.pack(side="right", padx=10, pady=14)
            ctk.CTkLabel(count_frame, text=f"x {count}", font=("Consolas", 15, "bold"), text_color=COLOR_ACCENT).pack(padx=10, pady=2)

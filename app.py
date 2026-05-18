# -*- coding: utf-8 -*-
"""
COC Auto Donate - The Single-Page Cockpit
"""
import customtkinter as ctk
import queue
import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from core.donation_engine import DonationEngine
from ui.left_pane import LeftPane
from ui.center_pane import CenterPane
from ui.right_pane import RightPane
from ui.template_modal import TemplateModal

COLOR_BG_BASE = "#09090b"

ctk.set_appearance_mode("dark")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("COC Auto Donate - Cockpit")
        self.geometry("1400x800")
        self.minsize(1200, 700)
        self.configure(fg_color=COLOR_BG_BASE)

        self.log_queue = queue.Queue()
        self.engine = DonationEngine(self.log_queue)
        self.config_data = DonationEngine.load_config()

        # ─── 3-Column Layout ───
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=25)  # Left Controls
        self.grid_columnconfigure(1, weight=50)  # Center Core
        self.grid_columnconfigure(2, weight=25)  # Right Stats

        # Panes
        self.left_pane = LeftPane(self, self.config_data, self._on_settings_save, self._show_templates)
        self.left_pane.grid(row=0, column=0, sticky="nsew", padx=(16, 8), pady=16)

        self.center_pane = CenterPane(self, self.engine)
        self.center_pane.grid(row=0, column=1, sticky="nsew", padx=(8, 8), pady=16)

        self.right_pane = RightPane(self, BASE_DIR)
        self.right_pane.grid(row=0, column=2, sticky="nsew", padx=(8, 16), pady=16)

        self._poll_log_queue()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _poll_log_queue(self):
        try:
            while True:
                text, tag = self.log_queue.get_nowait()
                self.center_pane.append_log(text, tag)
                if '捐出' in text:
                    self.right_pane.update_stats(text)
                if '引擎进程已结束' in text:
                    self.center_pane.on_engine_stopped()
        except queue.Empty:
            pass
        self.after(50, self._poll_log_queue)

    def _on_settings_save(self, config):
        DonationEngine.save_config(config)
        self.config_data = config

    def _show_templates(self):
        TemplateModal(self, BASE_DIR)

    def _on_close(self):
        self.engine.stop()
        self.destroy()

if __name__ == "__main__":
    app = App()
    app.mainloop()

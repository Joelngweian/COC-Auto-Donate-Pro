# -*- coding: utf-8 -*-
"""
Diagnose Google Play Games PC window capture and template match quality.
Run this while Clash of Clans is visible:
    python diagnose_window.py
"""
from pathlib import Path
import argparse
import time

import cv2
import numpy as np
import pyautogui
import win32api
import win32con
import win32gui


GAME_WINDOW_TITLE_KEYWORDS = ("部落冲突", "Clash of Clans")
GOOGLE_PLAY_CHAT_BUTTON_RATIO = (0.0437, 0.4750)  # 全屏1920x1080实测：(84,513)
TEMPLATES = (
    "others/reload.png",
    "others/tryagain.png",
    "others/tryagain2.png",
    "others/oil.png",
    "others/gold.png",
    "others/water.png",
    "others/open.png",
    "others/help.png",
    "others/help_google_play.png",
    "others/donate_panel_google_play.png",
    "others/closegive.png",
    "others/close.png",
    "others/train.png",
    "troops/google_play/1.png",
    "troops/google_play/2.png",
    "troops/google_play/4.png",
    "troops/google_play/5.png",
    "troops/google_play/7.png",
    "troops/google_play/15.png",
    "troops/request_chat_google_play/1.png",
    "troops/request_chat_google_play/2.png",
)


def find_game_window():
    windows = []

    def enum_window(hwnd, _):
        if not win32gui.IsWindowVisible(hwnd):
            return True
        title = win32gui.GetWindowText(hwnd)
        title_lower = title.lower()
        if any(keyword.lower() in title_lower for keyword in GAME_WINDOW_TITLE_KEYWORDS):
            windows.append((hwnd, title))
        return True

    win32gui.EnumWindows(enum_window, None)
    if not windows:
        raise RuntimeError("找不到标题包含“部落冲突”或“Clash of Clans”的窗口。")
    return windows[0]


def game_region(hwnd):
    if win32gui.IsIconic(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
    try:
        win32gui.SetForegroundWindow(hwnd)
    except Exception:
        pass
    left, top = win32gui.ClientToScreen(hwnd, (0, 0))
    right, bottom = win32gui.ClientToScreen(hwnd, win32gui.GetClientRect(hwnd)[2:])
    return left, top, right - left, bottom - top


def click_google_play_chat(region):
    left, top, width, height = region
    x = left + int(width * GOOGLE_PLAY_CHAT_BUTTON_RATIO[0])
    y = top + int(height * GOOGLE_PLAY_CHAT_BUTTON_RATIO[1])
    win32api.SetCursorPos((x, y))
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0)
    time.sleep(0.03)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0)
    return x, y


def best_match(screen_bgr, template_path):
    template = cv2.imread(str(template_path), cv2.IMREAD_COLOR)
    if template is None:
        return None
    h, w = template.shape[:2]
    sh, sw = screen_bgr.shape[:2]
    if h > sh or w > sw:
        return {"score": -1, "x": 0, "y": 0, "w": w, "h": h, "too_large": True}
    result = cv2.matchTemplate(screen_bgr, template, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, max_loc = cv2.minMaxLoc(result)
    return {"score": max_val, "x": max_loc[0], "y": max_loc[1], "w": w, "h": h, "too_large": False}


def locate_template(screen_bgr, template_path, threshold):
    template = cv2.imread(str(template_path), cv2.IMREAD_COLOR)
    if template is None:
        return None
    h, w = template.shape[:2]
    if h > screen_bgr.shape[0] or w > screen_bgr.shape[1]:
        return None
    result = cv2.matchTemplate(screen_bgr, template, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, max_loc = cv2.minMaxLoc(result)
    if max_val < threshold:
        return None
    return max_loc[0] + w // 2, max_loc[1] + h // 2, max_val


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--click-chat", action="store_true", help="点击一次 Google Play Games 版左侧聊天按钮后再截图诊断")
    parser.add_argument("--click-help", action="store_true", help="点击第一个识别到的 Google Play Games 版增援按钮后再截图诊断")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    debug_dir = root / "debug"
    debug_dir.mkdir(exist_ok=True)

    hwnd, title = find_game_window()
    region = game_region(hwnd)
    if args.click_chat:
        x, y = click_google_play_chat(region)
        print("已点击聊天按钮:", (x, y))
        time.sleep(2)  # 等待聊天面板动画完成
        # 确保游戏窗口回到前台再截图
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        try:
            win32gui.SetForegroundWindow(hwnd)
        except Exception:
            pass
        time.sleep(0.3)
        region = game_region(hwnd)

    if args.click_help:
        shot_for_help = pyautogui.screenshot(region=region)
        screen_rgb_for_help = np.array(shot_for_help)
        screen_bgr_for_help = cv2.cvtColor(screen_rgb_for_help, cv2.COLOR_RGB2BGR)
        help_hit = locate_template(screen_bgr_for_help, root / "others/help_google_play.png", 0.90)
        if help_hit is None:
            chat_x, chat_y = click_google_play_chat(region)
            print("未找到增援按钮，已先点击聊天按钮:", (chat_x, chat_y))
            time.sleep(1)
            region = game_region(hwnd)
            shot_for_help = pyautogui.screenshot(region=region)
            screen_rgb_for_help = np.array(shot_for_help)
            screen_bgr_for_help = cv2.cvtColor(screen_rgb_for_help, cv2.COLOR_RGB2BGR)
            help_hit = locate_template(screen_bgr_for_help, root / "others/help_google_play.png", 0.90)
        if help_hit is None:
            print("未找到 Google Play Games 版增援按钮，未点击。")
        else:
            local_x, local_y, score = help_hit
            abs_x = region[0] + local_x
            abs_y = region[1] + local_y
            win32api.SetCursorPos((abs_x, abs_y))
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0)
            time.sleep(0.03)
            win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0)
            print("已点击增援按钮:", (abs_x, abs_y), "score=", round(score, 3))
            time.sleep(1)
            region = game_region(hwnd)
    # 截图前再次确认游戏窗口在前台
    if win32gui.IsIconic(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
    try:
        win32gui.SetForegroundWindow(hwnd)
    except Exception:
        pass
    time.sleep(0.2)
    shot = pyautogui.screenshot(region=region)
    if args.click_help:
        shot_path = debug_dir / "game_window_after_help.png"
    elif args.click_chat:
        shot_path = debug_dir / "game_window_after_chat.png"
    else:
        shot_path = debug_dir / "game_window.png"
    shot.save(shot_path)

    screen_rgb = np.array(shot)
    screen_bgr = cv2.cvtColor(screen_rgb, cv2.COLOR_RGB2BGR)

    print("已绑定游戏窗口:", title)
    print("窗口客户区:", region)
    print("已保存窗口截图:", shot_path)
    print("")
    print("模板最佳匹配分数，0.80 以上通常才适合点击，0.95 以上才适合强确认：")

    rows = []
    for rel in TEMPLATES:
        template_path = root / rel
        match = best_match(screen_bgr, template_path)
        if match is None:
            rows.append((rel, "missing", "-", "-", "-", "-"))
            continue
        rows.append((
            rel,
            f"{match['score']:.3f}",
            match["x"],
            match["y"],
            match["w"],
            match["h"],
        ))

    name_width = max(len(row[0]) for row in rows)
    for name, score, x, y, w, h in rows:
        print(f"{name:<{name_width}}  score={score:<7}  pos=({x},{y})  size=({w}x{h})")


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""把鼠标移到聊天按钮上，5秒后自动读取坐标和比例"""
import time, win32gui, pyautogui

def get_game_rect():
    result = []
    def enum(hwnd, _):
        if win32gui.IsWindowVisible(hwnd):
            t = win32gui.GetWindowText(hwnd)
            if '部落冲突' in t or 'Clash of Clans' in t:
                result.append(hwnd)
    win32gui.EnumWindows(enum, None)
    if not result:
        return None
    hwnd = result[0]
    left, top = win32gui.ClientToScreen(hwnd, (0, 0))
    r, b = win32gui.ClientToScreen(hwnd, win32gui.GetClientRect(hwnd)[2:])
    return left, top, r-left, b-top

print("请在游戏窗口内，把鼠标移到【聊天气泡按钮】上，5秒后自动记录...")
for i in range(5, 0, -1):
    print(f"  {i}...", end='\r')
    time.sleep(1)

x, y = pyautogui.position()
rect = get_game_rect()
if rect:
    left, top, w, h = rect
    rx, ry = x-left, y-top
    print(f"\n鼠标绝对坐标: ({x}, {y})")
    print(f"游戏窗口: left={left} top={top} 宽={w} 高={h}")
    print(f"游戏内相对坐标: ({rx}, {ry})")
    print(f"比例值: ({rx/w:.4f}, {ry/h:.4f})")
    print(f"\n请把以下值填入 locate.py 第42行:")
    print(f"GOOGLE_PLAY_CHAT_BUTTON_RATIO=({rx/w:.4f},{ry/h:.4f})")
else:
    print("找不到游戏窗口")

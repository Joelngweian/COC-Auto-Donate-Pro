# -*- coding: utf-8 -*-
"""
从 debug/game_window_after_chat.png 自动裁剪请求兵种头像。
使用 cv2.selectROI 让用户手动框选，保存到 troops/request_chat_google_play/。

用法:
    python crop_request_templates.py
"""
from pathlib import Path
import sys
import cv2

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "debug" / "game_window_after_chat.png"
OUT_DIR = ROOT / "troops" / "request_chat_google_play"
OUT_DIR.mkdir(parents=True, exist_ok=True)

TROOP_NAMES = {
    1: "野蛮人", 2: "弓箭手", 3: "胖子", 4: "哥布林", 5: "炸弹人",
    6: "气球", 7: "法师", 8: "天使", 9: "龙", 10: "皮卡",
    11: "龙宝宝", 12: "矿工", 13: "电龙", 14: "亡灵", 15: "野猪骑士",
    16: "野猪", 17: "武神", 18: "石头人", 19: "女巫", 20: "天狗",
    21: "投石手", 22: "冰人", 23: "英雄猎手", 24: "蓝胖",
    "a": "雷电", "b": "治疗", "c": "狂暴", "d": "弹跳",
    "e": "冰冻", "f": "复制", "g": "隐身法术", "h": "毒药",
    "i": "地震", "j": "疾速", "k": "骷髅", "l": "蝙蝠",
    "G1": "攻城车", "G2": "飞艇", "G3": "大气球",
    "G4": "训练营", "G5": "滚木车", "G6": "投石车",
}

def main():
    if not SRC.exists():
        print(f"[ERROR] 找不到截图: {SRC}")
        print("请先运行: python diagnose_window.py --click-chat")
        sys.exit(1)

    img = cv2.imread(str(SRC))
    if img is None:
        print(f"[ERROR] 无法读取截图: {SRC}")
        sys.exit(1)

    h, w = img.shape[:2]
    print(f"截图原始尺寸: {w}x{h}")

    # --- 自适应缩放：让图片适合屏幕显示，最大 1280x700 ---
    MAX_W, MAX_H = 1280, 700
    scale = min(MAX_W / w, MAX_H / h, 1.0)   # 不放大，只缩小
    disp_w = int(w * scale)
    disp_h = int(h * scale)
    img_disp = cv2.resize(img, (disp_w, disp_h), interpolation=cv2.INTER_AREA)
    print(f"显示尺寸: {disp_w}x{disp_h}  (缩放比例 {scale:.3f})")
    print()
    print("=" * 60)
    print("  请求兵种模板裁剪工具")
    print("=" * 60)
    print()
    print("流程说明：")
    print("  1. 输入兵种 ID（如 1=野蛮人, 2=弓箭手）")
    print("  2. 弹出截图窗口，用鼠标左键框选该兵种的头像区域")
    print("  3. 按 Enter 或空格确认，按 C 重新框选，按 Esc 跳过")
    print("  4. 输入 q 退出")
    print()
    print("注意：请框选聊天卡片'请求：'下方的头像，不要包含数量文字（x2）")
    print("  输入兵种ID框选，输入 s 重新截图（换一个聊天请求），输入 q 退出")
    print()

    while True:
        raw = input("兵种 ID (或 s=重新截图) > ").strip()
        if raw.lower() == "q":
            print("退出。")
            break

        if raw.lower() == "s":
            import win32gui, win32con
            import pyautogui, time
            def _get_hwnd():
                result = []
                def _e(h, _):
                    if win32gui.IsWindowVisible(h) and ('部落冲突' in win32gui.GetWindowText(h) or 'Clash of Clans' in win32gui.GetWindowText(h)):
                        result.append(h)
                win32gui.EnumWindows(_e, None)
                return result[0] if result else None
            hwnd = _get_hwnd()
            if hwnd:
                win32gui.SetForegroundWindow(hwnd)
            print("  3秒后截图，请切换到游戏聊天界面...")
            time.sleep(3)
            shot = pyautogui.screenshot()
            shot.save(str(SRC))
            img = cv2.imread(str(SRC))
            h2, w2 = img.shape[:2]
            scale = min(MAX_W / w2, MAX_H / h2, 1.0)
            disp_w = int(w2 * scale); disp_h = int(h2 * scale)
            img_disp = cv2.resize(img, (disp_w, disp_h), interpolation=cv2.INTER_AREA)
            print(f"  [OK] 新截图已加载: {w2}x{h2}")
            continue

        # 支持整数和字母
        try:
            tid = int(raw)
        except ValueError:
            tid = raw.lower()

        name = TROOP_NAMES.get(tid, str(tid))
        out_path = OUT_DIR / f"{tid}.png"
        exists_str = " [已有，将覆盖]" if out_path.exists() else ""
        print(f"  -> 兵种 {tid} ({name}){exists_str}")
        print("  -> 在弹出窗口中框选头像，Enter确认 / Esc跳过")

        roi = cv2.selectROI(
            f"框选: {tid}({name})  Enter=确认  Esc=跳过",
            img_disp,
            fromCenter=False,
            showCrosshair=True,
        )
        cv2.destroyAllWindows()

        x, y, rw, rh = roi
        if rw == 0 or rh == 0:
            print("  [跳过] 未框选区域。")
            print()
            continue

        # 反算回原始图片坐标
        x0 = int(x / scale)
        y0 = int(y / scale)
        x1 = int((x + rw) / scale)
        y1 = int((y + rh) / scale)
        # 边界保护
        x0 = max(0, min(x0, w - 1))
        y0 = max(0, min(y0, h - 1))
        x1 = max(x0 + 1, min(x1, w))
        y1 = max(y0 + 1, min(y1, h))

        crop = img[y0:y1, x0:x1]
        cv2.imwrite(str(out_path), crop)
        print(f"  [OK] 已保存: {out_path}  ({crop.shape[1]}x{crop.shape[0]} px, 原始坐标 x={x0}-{x1} y={y0}-{y1})")

        # 预览（放大方便查看）
        pv_scale = max(1, 96 // max(crop.shape[0], crop.shape[1]))
        pv = cv2.resize(crop, (crop.shape[1] * pv_scale, crop.shape[0] * pv_scale), interpolation=cv2.INTER_NEAREST)
        cv2.imshow(f"预览: {tid}.png  (按任意键继续)", pv)
        cv2.waitKey(0)
        cv2.destroyAllWindows()
        print()

    # 汇总
    saved = sorted(OUT_DIR.glob("*.png"))
    print()
    print(f"当前 troops/request_chat_google_play/ 共 {len(saved)} 个模板：")
    for p in saved:
        stem = p.stem
        try:
            tid2 = int(stem)
            print(f"  {stem}.png  ({TROOP_NAMES.get(tid2, '?')})")
        except ValueError:
            print(f"  {p.name}  ({TROOP_NAMES.get(stem, '?')})")

if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""
从捐兵面板截图裁剪兵种模板，保存到 troops/google_play/。
这些模板用于在捐兵面板中识别可捐的兵种图标。

用法:
    1. 打开游戏，打开聊天，点击一个增援请求打开捐兵面板
    2. 运行: python crop_donate_templates.py
    3. 按提示框选每个兵种图标
"""
from pathlib import Path
import sys
import cv2

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "troops" / "google_play"
OUT_DIR.mkdir(parents=True, exist_ok=True)

TROOP_NAMES = {
    0: "超级巨人", 1: "野蛮人", 2: "弓箭手", 3: "胖子", 4: "哥布林",
    5: "炸弹人", 6: "气球", 7: "法师", 8: "天使", 9: "龙",
    10: "皮卡", 11: "龙宝宝", 12: "矿工", 13: "电龙", 14: "雪怪",
    15: "苍蝇", 16: "野猪", 17: "武神", 18: "石头人", 19: "女巫",
    20: "天狗", 21: "投石手", 22: "冰人", 23: "英雄猎手", 24: "蓝胖",
    "a": "雷电", "b": "治疗", "c": "狂暴", "d": "弹跳",
    "e": "冰冻", "f": "复制", "g": "隐身法术", "h": "毒药",
    "i": "地震", "j": "疾速", "k": "骷髅", "l": "蝙蝠",
    "G1": "攻城车", "G2": "飞艇", "G3": "大气球",
    "G4": "训练营", "G5": "滚木车", "G6": "投石车",
}

# 常用兵种排在前面，方便快速裁剪
QUICK_LIST = [9, 13, 6, 1, 2, 3, 7, 10, 11, 12, 14, 17, 16, 8, 19, 18, 20, 21, 22, 23, 5, 4, 24, 0, 15,
              "a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l",
              "G1", "G2", "G3", "G4", "G5", "G6"]

def take_screenshot():
    """截取游戏窗口"""
    import win32gui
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
        try:
            import win32con
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            win32gui.SetForegroundWindow(hwnd)
        except Exception:
            pass  # 无法前置窗口，用户手动切换即可

    print("  3秒后截图，请确保捐兵面板已打开...")
    time.sleep(3)
    shot = pyautogui.screenshot()
    save_path = ROOT / "debug" / "donate_panel_screenshot.png"
    save_path.parent.mkdir(exist_ok=True)
    shot.save(str(save_path))
    print(f"  [OK] 截图已保存: {save_path}")
    return save_path


def main():
    print("=" * 60)
    print("  捐兵面板兵种模板裁剪工具")
    print("  保存目录: troops/google_play/")
    print("=" * 60)
    print()

    # 检查是否已有截图
    existing_shot = ROOT / "debug" / "donate_panel_screenshot.png"
    src = None

    if existing_shot.exists():
        print(f"发现已有截图: {existing_shot}")
        ans = input("使用已有截图? (y=使用 / n=重新截图) > ").strip().lower()
        if ans == "y":
            src = existing_shot
    
    if src is None:
        print()
        print("请先在游戏中：")
        print("  1. 打开聊天")
        print("  2. 点击一个增援请求的【增援】按钮")
        print("  3. 确保捐兵面板已打开（能看到兵种图标）")
        print()
        input("准备好后按 Enter 截图...")
        src = take_screenshot()

    img = cv2.imread(str(src))
    if img is None:
        print(f"[ERROR] 无法读取截图: {src}")
        sys.exit(1)

    h, w = img.shape[:2]
    print(f"截图尺寸: {w}x{h}")

    MAX_W, MAX_H = 1280, 700
    scale = min(MAX_W / w, MAX_H / h, 1.0)
    disp_w, disp_h = int(w * scale), int(h * scale)
    img_disp = cv2.resize(img, (disp_w, disp_h), interpolation=cv2.INTER_AREA)
    print(f"显示尺寸: {disp_w}x{disp_h}  (缩放 {scale:.3f})")
    print()

    # 统计已有模板
    existing = [f.stem for f in OUT_DIR.glob("*.png")]
    print(f"当前 troops/google_play/ 已有 {len(existing)} 个模板")
    print()

    print("操作方式:")
    print("  - 输入兵种 ID 框选单个 (如: 9=龙, 13=电龙, a=雷电)")
    print("  - 输入 'all' 进入批量模式，按顺序框选所有兵种")
    print("  - 输入 's' 重新截图（滚动面板后）")
    print("  - 输入 'list' 查看所有兵种 ID")
    print("  - 输入 'q' 退出")
    print()

    def crop_and_save(tid, img_full, img_display, disp_scale, full_w, full_h):
        name = TROOP_NAMES.get(tid, str(tid))
        out_path = OUT_DIR / f"{tid}.png"
        tag = " [覆盖]" if out_path.exists() else " [新建]"
        print(f"  -> 框选: {tid} ({name}){tag}")
        print(f"     鼠标框选兵种图标 | Enter=确认 | Esc=跳过")

        roi = cv2.selectROI(
            f"{tid}({name})  Enter=OK  Esc=Skip",
            img_display, fromCenter=False, showCrosshair=True
        )
        cv2.destroyAllWindows()

        x, y, rw, rh = roi
        if rw == 0 or rh == 0:
            print(f"  [跳过] {name}")
            return False

        x0 = max(0, int(x / disp_scale))
        y0 = max(0, int(y / disp_scale))
        x1 = min(full_w, int((x + rw) / disp_scale))
        y1 = min(full_h, int((y + rh) / disp_scale))
        crop = img_full[y0:y1, x0:x1]
        cv2.imwrite(str(out_path), crop)
        print(f"  [OK] {out_path.name}  {crop.shape[1]}x{crop.shape[0]}px")

        # 预览
        pv_s = max(1, 120 // max(crop.shape[0], crop.shape[1]))
        pv = cv2.resize(crop, (crop.shape[1]*pv_s, crop.shape[0]*pv_s), interpolation=cv2.INTER_NEAREST)
        cv2.imshow(f"Preview: {tid}.png (any key)", pv)
        cv2.waitKey(500)
        cv2.destroyAllWindows()
        return True

    while True:
        raw = input("\n兵种 ID > ").strip()

        if raw.lower() == "q":
            break

        if raw.lower() == "list":
            print()
            for tid in QUICK_LIST:
                tag = " ✓" if str(tid) in existing or (OUT_DIR / f"{tid}.png").exists() else ""
                print(f"  {str(tid):>4}  {TROOP_NAMES.get(tid, '?')}{tag}")
            continue

        if raw.lower() == "s":
            input("准备好后按 Enter 截图...")
            src = take_screenshot()
            img = cv2.imread(str(src))
            h, w = img.shape[:2]
            scale = min(MAX_W / w, MAX_H / h, 1.0)
            disp_w, disp_h = int(w * scale), int(h * scale)
            img_disp = cv2.resize(img, (disp_w, disp_h), interpolation=cv2.INTER_AREA)
            print(f"  新截图: {w}x{h}")
            continue

        if raw.lower() == "all":
            print(f"\n批量模式：共 {len(QUICK_LIST)} 个兵种")
            print("  每个兵种弹出窗口框选，Esc 跳过，完成后自动下一个")
            print("  提示：捐兵面板一次只显示部分兵种，需要滚动后输入 's' 重新截图")
            print()
            count = 0
            for tid in QUICK_LIST:
                if (OUT_DIR / f"{tid}.png").exists():
                    ans = input(f"  {tid} ({TROOP_NAMES.get(tid,'?')}) 已有，跳过? (Enter=跳过 / r=重新框选) > ").strip()
                    if ans.lower() != "r":
                        continue
                ok = crop_and_save(tid, img, img_disp, scale, w, h)
                if ok:
                    count += 1
            print(f"\n批量模式完成，本次新增/更新 {count} 个模板")
            continue

        # 单个兵种
        try:
            tid = int(raw)
        except ValueError:
            tid = raw

        if tid not in TROOP_NAMES and str(tid) not in [str(k) for k in TROOP_NAMES]:
            print(f"  未知兵种 ID: {tid}，输入 'list' 查看可用 ID")
            continue

        crop_and_save(tid, img, img_disp, scale, w, h)

    # 汇总
    saved = sorted(OUT_DIR.glob("*.png"), key=lambda p: p.stem)
    print()
    print(f"=" * 60)
    print(f"  troops/google_play/ 共 {len(saved)} 个模板:")
    print(f"=" * 60)
    for p in saved:
        stem = p.stem
        try:
            tid2 = int(stem)
        except ValueError:
            tid2 = stem
        print(f"  {stem}.png  ({TROOP_NAMES.get(tid2, '?')})")

if __name__ == "__main__":
    main()

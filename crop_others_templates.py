# -*- coding: utf-8 -*-
"""
重新截取全屏 1920x1080 下的关键 others/ 模板。
使用前先运行: python diagnose_window.py --click-chat
确保 debug/game_window_after_chat.png 是最新的全屏聊天截图。
"""
from pathlib import Path
import sys
import cv2

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "debug" / "game_window_after_chat.png"
OUT_DIR = ROOT / "others"

TEMPLATES = {
    "help_google_play": "聊天里增援请求卡片上的【帮助/增援】按钮（右侧绿色按钮）",
    "open":             "点击请求卡片后弹出的【增援】确认按钮（大绿色按钮）",
    "donate_panel_google_play": "增援面板打开后顶部的标题栏或特征区域",
    "closegive":        "增援面板右上角的关闭按钮（X）",
}

def main():
    if not SRC.exists():
        print(f"[ERROR] 找不到截图: {SRC}")
        print("请先运行: python diagnose_window.py --click-chat")
        sys.exit(1)

    img = cv2.imread(str(SRC))
    if img is None:
        print(f"[ERROR] 无法读取截图")
        sys.exit(1)

    h, w = img.shape[:2]
    print(f"截图尺寸: {w}x{h}")

    MAX_W, MAX_H = 1280, 700
    scale = min(MAX_W / w, MAX_H / h, 1.0)
    disp_w, disp_h = int(w * scale), int(h * scale)
    img_disp = cv2.resize(img, (disp_w, disp_h), interpolation=cv2.INTER_AREA)
    print(f"显示尺寸: {disp_w}x{disp_h}  (缩放 {scale:.3f})")
    print()

    names = list(TEMPLATES.keys())
    print("=" * 60)
    print("  全屏模板截取工具 (others/)")
    print("=" * 60)
    for i, (k, desc) in enumerate(TEMPLATES.items()):
        exists = " [已有]" if (OUT_DIR / f"{k}.png").exists() else " [缺失]"
        print(f"  {i+1}. {k}.png{exists}")
        print(f"     {desc}")
    print()
    print("输入编号框选，输入 q 退出")
    print()

    while True:
        raw = input("编号 > ").strip()
        if raw.lower() == "q":
            break
        try:
            idx = int(raw) - 1
            if idx < 0 or idx >= len(names):
                print("无效编号")
                continue
        except ValueError:
            print("请输入数字或 q")
            continue

        name = names[idx]
        desc = TEMPLATES[name]
        out_path = OUT_DIR / f"{name}.png"
        print(f"  -> 框选: {desc}")
        print(f"  -> 在弹出窗口中用鼠标框选，Enter=确认 / Esc=跳过")

        roi = cv2.selectROI(
            f"框选 {name}  Enter=确认  Esc=跳过",
            img_disp, fromCenter=False, showCrosshair=True
        )
        cv2.destroyAllWindows()

        x, y, rw, rh = roi
        if rw == 0 or rh == 0:
            print("  [跳过]")
            continue

        x0 = max(0, int(x / scale))
        y0 = max(0, int(y / scale))
        x1 = min(w, int((x + rw) / scale))
        y1 = min(h, int((y + rh) / scale))
        crop = img[y0:y1, x0:x1]
        cv2.imwrite(str(out_path), crop)
        print(f"  [OK] 已保存: {out_path}  ({crop.shape[1]}x{crop.shape[0]} px)")

        pv_scale = max(1, 200 // max(crop.shape[0], crop.shape[1]))
        pv = cv2.resize(crop, (crop.shape[1]*pv_scale, crop.shape[0]*pv_scale),
                        interpolation=cv2.INTER_NEAREST)
        cv2.imshow(f"预览: {name}.png  (按任意键继续)", pv)
        cv2.waitKey(0)
        cv2.destroyAllWindows()
        print()

if __name__ == "__main__":
    main()

from PIL import Image
import os, glob

files = sorted(glob.glob('./debug/badge_raw_*.png'))
if not files:
    print('找不到 badge_raw 文件，请先运行 locate.py 触发一次捐兵识别')
else:
    for f in files:
        img = Image.open(f).convert('L')
        pixels = list(img.getdata())
        mn, mx, avg = min(pixels), max(pixels), sum(pixels)//len(pixels)
        print(f'文件: {f}  宽x高={img.size}  最暗={mn}  最亮={mx}  平均={avg}')
        # 打印10x10像素网格（采样）
        w, h = img.size
        print('灰度采样（每格代表约1/10区域）:')
        for row in range(0, h, max(1, h//10)):
            line = ''
            for col in range(0, w, max(1, w//10)):
                v = img.getpixel((col, row))
                line += '{:3d} '.format(v)
            print(line)
        print()
        # 同时保存3个不同阈值的处理图对比
        for thr in [100, 140, 170, 200]:
            t = img.point(lambda p: 0 if p > thr else 255, 'L')
            t.save(f'./debug/badge_thr{thr}_{os.path.basename(f)[10:]}')
        print('  已保存 thr100/140/170/200 四种阈值处理图到 debug/')

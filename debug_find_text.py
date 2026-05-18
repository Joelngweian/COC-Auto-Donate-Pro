# -*- coding: utf-8 -*-
"""对整个聊天区域做一次 OCR，找到 x1/x2 等文字的位置"""
from rapidocr_onnxruntime import RapidOCR
import os, re
import numpy as np
from PIL import Image

ocr = RapidOCR()

src = './debug/chat_full.png'
if not os.path.exists(src):
    print('找不到 chat_full.png，请先运行 locate.py 触发一次识别')
    exit()

im = Image.open(src)
W, H = im.size
print(f'图像尺寸: {W}x{H}')

# 已知野蛮人 box=(125,528,29,55)，弓箭手 box=(181,528,31,57)
# 聊天栏大概 x=60..370，找 xN 文字所在的行区间
# 分析从 y=460 到 y=620 的整条聊天请求区域
chat = im.crop((60, 460, 370, 630))
chat.save('./debug/chat_crop.png')
print('已保存聊天区域截图到 debug/chat_crop.png')

# 放大 4x 方便 OCR
scale = 4
big = chat.resize((chat.width*scale, chat.height*scale))

os.makedirs('./debug', exist_ok=True)

# 使用 RapidOCR 识别（基于 PaddleOCR 模型 + ONNX Runtime）
img_array = np.array(big.convert('RGB'))
result, _ = ocr(img_array)

print('\n=== RapidOCR 识别结果 ===')
if result:
    for item in result:
        box_coords = item[0]
        text = item[1]
        confidence = item[2]
        # 将坐标转换回原始截图坐标
        x0 = int(box_coords[0][0]) // scale + 60
        y0 = int(box_coords[0][1]) // scale + 460
        x1 = int(box_coords[2][0]) // scale + 60
        y1 = int(box_coords[2][1]) // scale + 460
        w0 = x1 - x0
        h0 = y1 - y0
        print(f'  "{text}"  截图坐标=({x0},{y0})  尺寸={w0}x{h0}  置信度={confidence:.3f}')

    # 寻找 xN 模式
    all_text = ' '.join(item[1] for item in result)
    found = re.findall(r'[xX]\d+', all_text)
    print(f'\n全部文字: {all_text}')
    print(f'找到 xN 模式: {found}')
else:
    print('未检测到文字')

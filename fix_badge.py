# -*- coding: utf-8 -*-
"""
全屏 1920x1080 版本：
- 恢复 _read_badge_count（全屏分辨率更高，OCR 更可靠）
- 简化 find_requested_items_with_counts，去掉失败的 footer 方案
"""
with open('locate.py', encoding='utf-8') as f:
    lines = f.readlines()

def find_func(lines, name):
    start = end = None
    for i, line in enumerate(lines):
        if line.strip().startswith('def {}('.format(name)):
            start = i
        elif start is not None and line.startswith('def ') and i > start:
            end = i
            break
    return start, end

# 1. 替换 _read_badge_count
s1, e1 = find_func(lines, '_read_badge_count')
print('_read_badge_count: {} - {}'.format(s1, e1))

badge_func = [
    'def _read_badge_count(im, box):\n',
    '    """从兵种图标左上角的 xN 徽章读取请求数量，失败返回 DEFAULT_REQUEST_COUNT。"""\n',
    '    try:\n',
    '        import pytesseract, re as _re\n',
    '        bx=int(getattr(box,"left",box[0]))\n',
    '        by=int(getattr(box,"top",box[1]))\n',
    '        bw=int(getattr(box,"width",box[2]))\n',
    '        bh=int(getattr(box,"height",box[3]))\n',
    '        iw,ih=im.size\n',
    '\n',
    '        def _norm(s):\n',
    '            return s.replace("l","1").replace("L","1").replace("I","1").replace("|","1").replace("!","1").replace("i","1")\n',
    '\n',
    '        WL = "xX0123456789lLiI|!"\n',
    '        # 徽章在图标左上角，向左延伸约 40px，向上 15px\n',
    '        l=max(0, bx-40);  u=max(0, by-15)\n',
    '        r=min(iw, bx+bw+5);  d=min(ih, by+bh//2)\n',
    '        if r<=l or d<=u: return DEFAULT_REQUEST_COUNT\n',
    '        crop=im.crop((l,u,r,d))\n',
    '        cw,ch=crop.size\n',
    '        if cw<3 or ch<3: return DEFAULT_REQUEST_COUNT\n',
    '        scale=max(3, 120//max(cw,1)+1)\n',
    '        from PIL import Image as _PI\n',
    '        crop_big=crop.resize((cw*scale, ch*scale), _PI.LANCZOS)\n',
    '        gray=crop_big.convert("L")\n',
    '        if DEBUG_SAVE_IMAGES:\n',
    '            os.makedirs("./debug",exist_ok=True)\n',
    '            crop_big.save("./debug/badge_raw_{}_{}.png".format(bx,by))\n',
    '\n',
    '        # 先试宽区域 PSM7 找完整 xN\n',
    '        for thr in (140, 160, 120):\n',
    '            thresh=gray.point(lambda p,t=thr: 0 if p>t else 255,"L")\n',
    '            if DEBUG_SAVE_IMAGES:\n',
    '                thresh.save("./debug/badge_thr{}_{}_{}.png".format(thr,bx,by))\n',
    '            results={}\n',
    '            for psm in (7, 8, 13):\n',
    '                raw=pytesseract.image_to_string(\n',
    '                    thresh, config="--psm {} -c tessedit_char_whitelist={}".format(psm,WL)\n',
    '                ).strip()\n',
    '                text=_norm(raw)\n',
    '                results[psm]=text\n',
    '                m=_re.search(r"[xX][^0-9]{0,2}([0-9]+)", text)\n',
    '                if m:\n',
    '                    cnt=max(1,int(m.group(1)))\n',
    '                    print("[OCR thr={} psm={}] xN识别: {}".format(thr,psm,cnt))\n',
    '                    return cnt\n',
    '            # PSM7 只读到 x → 右半图取数字\n',
    '            if _re.fullmatch(r"[xX]", results.get(7,"")):\n',
    '                right=thresh.crop((thresh.width//2,0,thresh.width,thresh.height))\n',
    '                t2=_norm(pytesseract.image_to_string(\n',
    '                    right, config="--psm 10 -c tessedit_char_whitelist=0123456789lLiI|!"\n',
    '                ).strip())\n',
    '                m2=_re.search(r"([0-9]+)", t2)\n',
    '                if m2:\n',
    '                    cnt=max(1,int(m2.group(1)))\n',
    '                    print("[OCR thr={} psm=7+10] x+右半: {}".format(thr,cnt))\n',
    '                    return cnt\n',
    '            # PSM8+PSM13 共识单数字\n',
    '            p8=results.get(8,""); p13=results.get(13,"")\n',
    '            if p8 and p8==p13 and p8.isdigit() and len(p8)==1:\n',
    '                cnt=max(1,int(p8))\n',
    '                print("[OCR thr={} psm=8+13共识] 数量: {}".format(thr,cnt))\n',
    '                return cnt\n',
    '    except Exception as e:\n',
    '        print("[OCR错误] "+str(e))\n',
    '    return DEFAULT_REQUEST_COUNT\n',
    '\n',
]
lines = lines[:s1] + badge_func + (lines[e1:] if e1 else [])

# 2. 替换 _read_footer_counts 和 find_requested_items_with_counts
# 找 _read_footer_counts
s2, e2 = find_func(lines, '_read_footer_counts')
# 找 find_requested_items_with_counts
s3, e3 = find_func(lines, 'find_requested_items_with_counts')
print('_read_footer_counts: {} - {}'.format(s2, e2))
print('find_requested_items_with_counts: {} - {}'.format(s3, e3))

# 用 s2 到 e3 的范围一起替换（footer + find_requested 两函数）
new_find = [
    'def find_requested_items_with_counts(im):\n',
    '    """扫描聊天卡片请求区域，返回 [(troop_id, count), ...] 列表。"""\n',
    '    result=[]\n',
    '    if DEBUG_SAVE_IMAGES:\n',
    '        os.makedirs("./debug",exist_ok=True)\n',
    '        im.save("./debug/chat_full.png")\n',
    '        print("[DEBUG] 已保存聊天截图到 debug/chat_full.png")\n',
    '    for i in DONATION_ORDER:\n',
    '        for photo in request_template_paths(i):\n',
    '            if not os.path.exists(photo): continue\n',
    '            try:\n',
    '                box=_origin_locate(photo,im,confidence=REQUEST_CONFIDENCE,grayscale=False)\n',
    '            except IMAGE_NOT_FOUND_EXCEPTIONS:\n',
    '                box=None\n',
    '            if box is not None:\n',
    '                bx=int(getattr(box,"left",box[0]))\n',
    '                by=int(getattr(box,"top",box[1]))\n',
    '                bw=int(getattr(box,"width",box[2]))\n',
    '                bh=int(getattr(box,"height",box[3]))\n',
    '                print("[模板匹配] 找到 {} ({}) box=({},{},{},{}) 图像尺寸={}x{}".format(\n',
    '                    what.get(i,str(i)), photo, bx,by,bw,bh, im.width,im.height))\n',
    '                if DEBUG_SAVE_IMAGES:\n',
    '                    pad=40; iw2,ih2=im.size\n',
    '                    region=im.crop((max(0,bx-pad),max(0,by-pad),min(iw2,bx+bw+pad),min(ih2,by+bh+pad)))\n',
    '                    region.save("./debug/troop_{}_context.png".format(i))\n',
    '                cnt=_read_badge_count(im, box)\n',
    '                print("[计数] {}={}" .format(what.get(i,str(i)), cnt))\n',
    '                result.append((i, cnt))\n',
    '                break\n',
    '    return result\n',
    '\n',
]

# 合并替换 footer + find_requested 两段
end_pos = e3 if e3 else len(lines)
lines = lines[:s2] + new_find + (lines[end_pos:] if end_pos else [])

with open('locate.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)
print('OK: 替换完成，共 {} 行'.format(len(lines)))

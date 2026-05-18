# -*- coding: utf-8 -*-
"""
Created on Sat Mar  6 20:40:03 2021

@author: XTian
"""
from threading import Thread
import pyautogui
import win32api,win32con,win32gui
import time
import random
import sys
import keyboard
import requests
import traceback
import os

# 配置 RapidOCR（基于 PaddleOCR 模型 + ONNX Runtime 推理，替代 Tesseract）
_rapid_ocr = None
try:
    from rapidocr_onnxruntime import RapidOCR
    _rapid_ocr = RapidOCR()
except ImportError:
    pass  # rapidocr_onnxruntime 未安装，数量识别将使用默认值 DEFAULT_REQUEST_COUNT

try:
    from pyscreeze import Box,ImageNotFoundException as PyscreezeImageNotFoundException
except ImportError:
    Box = None
    PyscreezeImageNotFoundException = Exception

PyAutoGuiImageNotFoundException=getattr(pyautogui,'ImageNotFoundException',PyscreezeImageNotFoundException)
IMAGE_NOT_FOUND_EXCEPTIONS=(PyscreezeImageNotFoundException,PyAutoGuiImageNotFoundException)

check_sleep=random.randint(60, 920)
troops={}
findt={}  # {troop_id: requested_count}
what={0:'超级巨人',1:'野蛮人',2:'弓箭手',3:'胖子',4:'哥布林',5:'炸弹人',6:'气球',7:'法师',8:'天使',9:'龙',10:'皮卡',11:'龙宝宝',12:'矿工',13:'电龙',14:'亡灵',15:'野猪骑士',16:'野猪',17:'武神',18:'石头人',19:'女巫',20:'天狗',21:'投石手',22:'冰人',23:'英雄猎手',24:'蓝胖','a':'雷电','b':'治疗','c':'狂暴','d':'弹跳','e':'冰冻','f':'复制','g':'隐身法术','h':'毒药','i':'地震','j':'疾速','k':'骷髅','l':'蝙蝠','G1':'攻城车','G2':'飞艇','G3':'大气球','G4':'训练营','G5':'滚木车','G6':'投石车'}
donate={0:0,1:0,2:0,3:0,4:0,5:0,6:0,7:0,8:0,9:0,10:0,11:0,12:0,13:0,14:0,15:0,16:0,17:0,18:0,19:0,20:0,21:0,22:0,23:0,24:0,'a':0,'b':0,'c':0,'d':0,'e':0,'f':0,'g':0,'h':0,'i':0,'j':0,'k':0,'l':0,'G1':0,'G2':0,'G3':0,'G4':0,'G5':0,'G6':0}

GAME_WINDOW_TITLE_KEYWORDS=('部落冲突','Clash of Clans')
STOP_HOTKEY='F5'
GOOGLE_PLAY_CHAT_BUTTON_RATIO=(0.0437,0.4750)  # 全屏1920x1080实测：(84,513)
GOOGLE_PLAY_CHAT_OPEN_INTERVAL=12
TROOP_CONFIDENCE=0.88
REQUEST_CONFIDENCE=0.88
MAX_DONATE_CLICKS_PER_ITEM=1
HANDLED_REQUEST_COOLDOWN=120
AUTO_TRAIN_AFTER_DONATION=False
STRICT_REQUEST_MATCH=True
DEFAULT_REQUEST_COUNT=1  # OCR识别失败时默认捐1个（保守策略，避免浪费）
DEFAULT_DONATE_ITEMS=(9,) # 未指定兵种时默认捐：龙
DONATION_ORDER=(13,6,0,19,9,14,17,18,16,22,10,20,21,4,11,12,7,23,5,8,3,2,1,24,'a','b','c','d','e','f','g','h','j','G3','G2','G1','G4','G5','G6')
HELP_BUTTON_TEMPLATES=(
    ('./others/help.png',0.95),
    ('./others/help_google_play.png',0.85),  # 全屏1920x1080新模板
)
DONATE_PANEL_TEMPLATES=(
    ('./others/donate_panel_google_play.png',0.50),  # 全屏模式，需重新截取模板
)
_game_window=None
_last_window_title=''
_last_google_play_chat_click=0
_handled_help_buttons={}

_origin_screenshot=pyautogui.screenshot
_origin_locate=pyautogui.locate
_origin_locateOnScreen=pyautogui.locateOnScreen
_origin_locateAllOnScreen=pyautogui.locateAllOnScreen

def find_game_window(force=False):
    global _game_window
    global _last_window_title
    if (not force) and _game_window and win32gui.IsWindow(_game_window):
        return _game_window

    windows=[]
    def enum_window(hwnd, extra):
        if not win32gui.IsWindowVisible(hwnd):
            return True
        title=win32gui.GetWindowText(hwnd)
        title_lower=title.lower()
        if any(keyword.lower() in title_lower for keyword in GAME_WINDOW_TITLE_KEYWORDS):
            windows.append((hwnd,title))
        return True

    win32gui.EnumWindows(enum_window,None)
    if not windows:
        raise RuntimeError('找不到 Google Play Games 的部落冲突窗口，请先打开窗口，并确认标题包含“部落冲突”或“Clash of Clans”。')

    _game_window,_last_window_title=windows[0]
    print('已绑定游戏窗口: '+_last_window_title)
    return _game_window

def activate_game_window():
    hwnd=find_game_window()
    try:
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd,win32con.SW_RESTORE)
        win32gui.SetForegroundWindow(hwnd)
    except Exception:
        pass
    return hwnd

def game_region():
    hwnd=activate_game_window()
    left,top=win32gui.ClientToScreen(hwnd,(0,0))
    right,bottom=win32gui.ClientToScreen(hwnd,win32gui.GetClientRect(hwnd)[2:])
    width=right-left
    height=bottom-top
    if width<=0 or height<=0:
        find_game_window(force=True)
        raise RuntimeError('游戏窗口客户区尺寸异常，请确认窗口未最小化。')
    return (left,top,width,height)

def offset_box(part):
    if part is None:
        return None
    left,top,_,_=game_region()
    if Box:
        return Box(part.left+left,part.top+top,part.width,part.height)
    return type(part)(part.left+left,part.top+top,part.width,part.height)

def screenshot(*args,**kwargs):
    if 'region' not in kwargs or kwargs['region'] is None:
        kwargs['region']=game_region()
    return _origin_screenshot(*args,**kwargs)

def locate(image,haystack,**kwargs):
    try:
        return offset_box(_origin_locate(image,haystack,**kwargs))
    except IMAGE_NOT_FOUND_EXCEPTIONS:
        return None

def locateOnScreen(image,**kwargs):
    kwargs['region']=game_region()
    try:
        return _origin_locateOnScreen(image,**kwargs)
    except IMAGE_NOT_FOUND_EXCEPTIONS:
        return None

def locateAllOnScreen(image,**kwargs):
    kwargs['region']=game_region()
    try:
        return tuple(_origin_locateAllOnScreen(image,**kwargs))
    except IMAGE_NOT_FOUND_EXCEPTIONS:
        return ()

def locateOnDesktop(image,**kwargs):
    try:
        return _origin_locateOnScreen(image,**kwargs)
    except IMAGE_NOT_FOUND_EXCEPTIONS:
        return None

def pixel_at(x,y):
    return _origin_screenshot(region=(int(x),int(y),1,1)).getpixel((0,0))

def game_point(x_ratio,y_ratio):
    left,top,width,height=game_region()
    return (left+int(width*x_ratio),top+int(height*y_ratio))

def open_google_play_chat():
    global _last_google_play_chat_click
    now=time.time()
    if now-_last_google_play_chat_click<GOOGLE_PLAY_CHAT_OPEN_INTERVAL:
        return False
    x,y=game_point(*GOOGLE_PLAY_CHAT_BUTTON_RATIO)
    print('未识别到旧聊天入口，尝试点击 Google Play Games 版聊天按钮')
    click(x+random.randint(-6,6),y+random.randint(-6,6))
    _last_google_play_chat_click=now
    time.sleep(1)
    return True

def locate_help_buttons():
    buttons=[]
    # 聊天区域通常在左侧 (假设 1920x1080，左半边足矣)
    # 限制搜索区域可以极大提升速度
    left, top, width, height = game_region()
    region_left = (left, top, width//2, height)
    for template,confidence in HELP_BUTTON_TEMPLATES:
        try:
            for part in locateAllOnScreen(template, confidence=confidence, grayscale=False, region=region_left):
                buttons.append(part)
        except IMAGE_NOT_FOUND_EXCEPTIONS:
            pass
    return buttons

def help_button_key(part):
    center=pyautogui.center(part)
    return (round(center.x/20)*20,round(center.y/20)*20)

def help_button_on_cooldown(part):
    now=time.time()
    expired=[key for key,value in _handled_help_buttons.items() if now-value>HANDLED_REQUEST_COOLDOWN]
    for key in expired:
        del _handled_help_buttons[key]
    return help_button_key(part) in _handled_help_buttons

def mark_help_button_handled(part):
    _handled_help_buttons[help_button_key(part)]=time.time()

def locate_first(paths,im=None,confidence=0.8,grayscale=False):
    for photo in paths:
        if not os.path.exists(photo):
            continue
        if im is None:
            Part=pyautogui.locateOnScreen(photo, confidence=confidence, grayscale=grayscale)
        else:
            Part=pyautogui.locate(photo, im, confidence=confidence, grayscale=grayscale)
        if Part!=None:
            return Part
    return None

def troop_template_paths(i):
    name=str(i)+'.png'
    return (
        './troops/google_play/'+name,
        './troops/own/'+name,
        './troops/'+name,
    )

def request_template_paths(i):
    # Correct request matching must happen on the chat card before clicking
    # "\u589e\u63f4". Do not use the donation panel bottom row; that row shows what has
    # already been placed into the donation, not what was requested.
    return (
        './troops/request_chat_google_play/'+str(i)+'.png',
    )

def find_requested_items(im):
    requested=[]
    for i in DONATION_ORDER:
        if locate_first(request_template_paths(i), im, confidence=REQUEST_CONFIDENCE, grayscale=False)!=None:
            requested.append(i)
    return requested

# \u8c03\u8bd5\u622a\u56fe\u4fdd\u5b58\u5f00\u5173 - \u6392\u67e5OCR\u533a\u57df\u95ee\u9898\u65f6\u6253\u5f00\uff0c\u6b63\u5e38\u4f7f\u7528\u65f6\u6539\u4e3a False
DEBUG_SAVE_IMAGES=False

def _read_badge_count(im, box):
    """从兵种图标左上角的 xN 徽章读取请求数量，失败返回 DEFAULT_REQUEST_COUNT。
    使用 RapidOCR（PaddleOCR 模型 + ONNX Runtime），单次调用即可完成识别。"""
    try:
        if _rapid_ocr is None:
            return DEFAULT_REQUEST_COUNT
        import re as _re
        import numpy as np
        bx=int(getattr(box,"left",box[0]))
        by=int(getattr(box,"top",box[1]))
        bw=int(getattr(box,"width",box[2]))
        bh=int(getattr(box,"height",box[3]))
        iw,ih=im.size

        # 徽章在图标左上角，向左延伸约 40px，向上 15px
        l=max(0, bx-40);  u=max(0, by-15)
        r=min(iw, bx+bw+5);  d=min(ih, by+bh//2)
        if r<=l or d<=u: return DEFAULT_REQUEST_COUNT
        crop=im.crop((l,u,r,d))
        cw,ch=crop.size
        if cw<3 or ch<3: return DEFAULT_REQUEST_COUNT

        # 放大便于识别
        from PIL import Image as _PI
        scale=max(3, 120//max(cw,1)+1)
        crop_big=crop.resize((cw*scale, ch*scale), _PI.LANCZOS)

        if DEBUG_SAVE_IMAGES:
            os.makedirs("./debug",exist_ok=True)
            crop_big.save("./debug/badge_raw_{}_{}.png".format(bx,by))

        # 转为 numpy 数组供 RapidOCR 使用
        img_array=np.array(crop_big.convert("RGB"))
        result, _ = _rapid_ocr(img_array)

        def _norm(s):
            return s.replace("l","1").replace("L","1").replace("I","1").replace("|","1").replace("!","1").replace("i","1")

        # RapidOCR 返回格式: [[box, text, confidence], ...]
        if result:
            all_text=' '.join(item[1] for item in result)
            text=_norm(all_text)
            m=_re.search(r"[xX][^0-9]{0,2}([0-9]+)", text)
            if m:
                cnt=max(1,int(m.group(1)))
                print("[RapidOCR] xN识别: {} (原文: {})".format(cnt, all_text))
                return cnt
            # 尝试单独数字
            m2=_re.search(r"([0-9]+)", text)
            if m2:
                cnt=max(1,int(m2.group(1)))
                print("[RapidOCR] 数字识别: {} (原文: {})".format(cnt, all_text))
                return cnt
            print("[RapidOCR] 未匹配到数字 (原文: {})".format(all_text))
        else:
            print("[RapidOCR] 未检测到文字")
    except Exception as e:
        print("[RapidOCR错误] "+str(e))
    return DEFAULT_REQUEST_COUNT

def find_requested_items_with_counts(im, skip_ids=None):
    """扫描聊天卡片请求区域，返回 [(troop_id, count), ...] 列表。
    skip_ids: 跳过已扫描过的兵种ID集合（避免重复扫描）"""
    result=[]
    if skip_ids is None:
        skip_ids=set()
        
    iw, ih = im.size
    # 缩小扫描区域到左下角，极大提升匹配速度 (只搜索请求图标可能出现的区域)
    crop_x = 0
    crop_y = int(ih * 0.5)
    crop_w = int(iw * 0.5)
    crop_h = int(ih * 0.5)
    sub_im = im.crop((crop_x, crop_y, crop_x + crop_w, crop_y + crop_h))

    if DEBUG_SAVE_IMAGES:
        os.makedirs("./debug",exist_ok=True)
        im.save("./debug/chat_full.png")
        print("[DEBUG] 已保存聊天截图到 debug/chat_full.png")
        
    for i in DONATION_ORDER:
        if i in skip_ids:
            continue
        for photo in request_template_paths(i):
            if not os.path.exists(photo): continue
            try:
                # 在裁剪后的小图上进行匹配，速度提升约 4 倍
                box=_origin_locate(photo, sub_im, confidence=REQUEST_CONFIDENCE, grayscale=False)
            except IMAGE_NOT_FOUND_EXCEPTIONS:
                box=None
            if box is not None:
                # 恢复为全屏坐标
                bx=int(getattr(box,"left",box[0])) + crop_x
                by=int(getattr(box,"top",box[1])) + crop_y
                bw=int(getattr(box,"width",box[2]))
                bh=int(getattr(box,"height",box[3]))
                real_box = (bx, by, bw, bh)
                
                print("[模板匹配] 找到 {} ({}) box=({},{},{},{}) 图像尺寸={}x{}".format(
                    what.get(i,str(i)), photo, bx,by,bw,bh, im.width,im.height))
                if DEBUG_SAVE_IMAGES:
                    pad=40; iw2,ih2=im.size
                    region=im.crop((max(0,bx-pad),max(0,by-pad),min(iw2,bx+bw+pad),min(ih2,by+bh+pad)))
                    region.save("./debug/troop_{}_context.png".format(i))
                cnt=_read_badge_count(im, real_box)
                print("[计数] {}={}".format(what.get(i,str(i)), cnt))
                result.append((i, cnt, by+bh//2))  # 记录y坐标用于滑动定位
                break
    return result

def donate_panel_open():
    for template,confidence in DONATE_PANEL_TEMPLATES:
        if pyautogui.locateOnScreen(template, confidence=confidence, grayscale=False)!=None:
            return True
    return False

def close_donate_panel():
    """关闭捐兵面板（不关闭聊天窗口），点击面板外侧区域"""
    print('关闭增援窗口')
    # 点击面板右侧空白区域关闭，不用ESC以免关闭聊天
    x,y=game_point(0.92,0.50)
    click(x,y)
    time.sleep(0.5)

pyautogui.screenshot=screenshot
pyautogui.locate=locate
pyautogui.locateOnScreen=locateOnScreen
pyautogui.locateAllOnScreen=locateAllOnScreen

start_time=time.time()
def anti_detected():
    global start_time
    global check_sleep
    if ((int(time.strftime("%H", time.localtime())))>=23 and int(time.strftime("%M", time.localtime()))>35) or (int(int(time.strftime("%H", time.localtime())))<=6 and int(time.strftime("%M", time.localtime()))<15):#此处修改夜间休息时间段
        Part=locateOnDesktop('./others/close_coc.png', confidence=0.8, grayscale=True)
        if Part!=None:
            click(Part.left+126,Part.top+14)
            time.sleep(24000)#此处修改夜间休息时间长度
            print(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()))
            print("夜间休息")
        Part=locateOnDesktop('./others/icon.png', confidence=0.8, grayscale=True)
        if Part!=None:
            click(Part.left+45,Part.top+45)
        return
    if (time.time()-start_time)>random.randint(520, 920):
        Part=locateOnDesktop('./others/close_coc.png', confidence=0.8, grayscale=True)
        if Part!=None:
            click(Part.left+126,Part.top+14)
            sleep_time=check_sleep
            print(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()))
            print("工作间隙休息"+str(sleep_time/60))
            time.sleep(sleep_time)
            check_sleep=random.randint(60, 920)
        Part=locateOnDesktop('./others/icon.png', confidence=0.8, grayscale=True)
        if Part!=None:
            click(Part.left+45,Part.top+45)
        start_time=time.time()
def mistaken():
    time.sleep(1)
    try:
        print('*****循环跳过，本页无内容*****')
        print('可以加入报警通知程序')
        print('——————————开始正常运行——————————')
    except:
        mistaken()

def print_donate_summary():
    for t in donate:
        if donate[t]:
            print("{0:{3}<4}{1:{3}^5}{2:<1}个".format('共捐赠', what[t], donate[t], chr(12288)))

_stop_requested = False

def _on_stop_hotkey():
    global _stop_requested
    _stop_requested = True
    print('\n[停止] 收到停止信号: ' + STOP_HOTKEY)

keyboard.add_hotkey(STOP_HOTKEY, _on_stop_hotkey)

def should_stop():
    return _stop_requested

def aasync(f):
    def wrapper(*args, **kwargs):
        thr = Thread(target=f, args=args, kwargs=kwargs)
        thr.start()
    return wrapper
@aasync
def click(x,y):
    activate_game_window()
    win32api.SetCursorPos((x,y))
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN,0,0)
    time.sleep(0.01)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP,0,0)

@aasync
def findtroops(i,im,request_count=1):
    Part = locate_first(troop_template_paths(i),im,confidence=TROOP_CONFIDENCE,grayscale=False)
    if Part==None:
        print('[findtroops] 未找到兵种 {} ({}) 的模板'.format(i, what.get(i,str(i))))
        return 0
    Center=pyautogui.center(Part)
    rgb=pixel_at(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))
    if rgb[0]==rgb[1] and rgb[1]==rgb[2]:
        print('[findtroops] 兵种 {} ({}) 灰色像素检查未通过 rgb={}'.format(i, what.get(i,str(i)), rgb))
        return 0
    else:
        print('[findtroops] ✓ 找到兵种 {} ({}) x{}'.format(i, what.get(i,str(i)), request_count))
        findt[i]=request_count

def autotrain():
    time.sleep(1)
    Part=pyautogui.locateOnScreen('./others/close.png', confidence=0.8, grayscale=False)
    Center=pyautogui.center(Part)
    click(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))#识别并关闭聊天界面
    time.sleep(1)
    Part=pyautogui.locateOnScreen('./others/train.png', confidence=0.8, grayscale=False)
    Center=pyautogui.center(Part)
    click(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))#识别并打开训练界面
    time.sleep(1)
    last=None
    for t in what:
        if t in troops:
            print('需要训练'+what[t]+str(troops[t])+'个')
            donate[t]+=troops[t]
            if type(t)==int and type(t)!=type(last):
                print(str(t)+'开始训练军队'+what[t]+str(troops[t])+'个')
                Part=pyautogui.locateOnScreen('./others/train_troops.png', confidence=0.8, grayscale=False)
                Center=pyautogui.center(Part)
                click(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))#识别并打开造兵    
                time.sleep(0.5)
            else:
                if type(t)==str and t>='a' and (type(last)==type(None) or type(last)==int or (last<'a')): #type(t)==str
                    print(str(t)+'开始配置法术'+what[t]+str(troops[t])+'个')
                    Part=pyautogui.locateOnScreen('./others/spells.png', confidence=0.8, grayscale=False)
                    Center=pyautogui.center(Part)
                    click(Center.x+random.randint(-10,5),Center.y+random.randint(-5,5))#识别并打开造兵    
                    time.sleep(0.5)
                else:
                    if type(t)==str and t<'a' and (type(last)==type(None) or type(last)==int or last>='a'):
                        Part=pyautogui.locateOnScreen('./others/machine.png', confidence=0.8, grayscale=False)
                        print(str(t)+'开始建造攻城器械'+what[t]+str(troops[t])+'个')
                        Center=pyautogui.center(Part)
                        click(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))#识别并打开造兵    
                        time.sleep(0.5)
            photo='./train_troops/'+str(t)+'.png'
            if pyautogui.locateOnScreen(photo, confidence=0.8, grayscale=True)==None and type(t)==int:
                if t>=13:
                    slip_position=pyautogui.center(pyautogui.locateOnScreen('./train_troops/13.png', confidence=0.8, grayscale=True))
                    pyautogui.mouseDown(slip_position.x+random.randint(10,100),slip_position.y+random.randint(-10,95))
                    pyautogui.dragRel(-200+random.randint(0,8), 10+random.randint(-8,8), button='left', duration=0.20)
                    #pyautogui.mouseUp()
                    time.sleep(1)
                else:
                    slip_position=pyautogui.center(pyautogui.locateOnScreen('./train_troops/13.png', confidence=0.8, grayscale=True))
                    pyautogui.mouseDown(slip_position.x+random.randint(10,100),slip_position.y+random.randint(-10,95))
                    pyautogui.dragRel(230+random.randint(0,8), 10+random.randint(-8,8), button='left', duration=0.20)
                    #pyautogui.mouseUp()
                    time.sleep(1)
            if t=="G6":
                    slip_position=pyautogui.center(pyautogui.locateOnScreen('./train_troops/G2.png', confidence=0.8, grayscale=True))
                    pyautogui.mouseDown(slip_position.x+random.randint(10,100),slip_position.y+random.randint(-10,95))
                    pyautogui.dragRel(-100+random.randint(0,8), 10+random.randint(-8,8), button='left', duration=0.20)
                    #pyautogui.mouseUp()
                    time.sleep(1)
            Part=pyautogui.locateOnScreen(photo, confidence=0.8, grayscale=True)
            Center=pyautogui.center(Part)
            while troops[t]>0:
                click(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))
                troops[t]=troops[t]-1
                time.sleep(0.1)
            del troops[t]
            last=t
            if troops=={}:
                break
    Part=pyautogui.locateOnScreen('./others/open.png', confidence=0.8, grayscale=False)
    Center=pyautogui.center(Part)
    click(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))
    time.sleep(0.5)
    click(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))
    return 0

    # return troops


# Part.png需事先准备好，并与代码放在同一目录下，confidence为精度（数值为0到1）
MAX_SCROLL_ATTEMPTS=4  # 捐兵面板最多滑动次数

def _scroll_donate_panel(direction='right', amount=300):
    """滑动捐兵面板。direction: 'left' 或 'right'"""
    cx, cy = game_point(0.50, 0.72)  # 捐兵面板中心位置
    dx = -amount if direction == 'right' else amount
    activate_game_window()
    win32api.SetCursorPos((cx, cy))
    time.sleep(0.05)
    pyautogui.drag(dx, 0, duration=0.15)
    time.sleep(0.2)

def _find_troop_with_scroll(i):
    """在捐兵面板中查找兵种，找不到时自动滑动查找。"""
    Part = locate_first(troop_template_paths(i), confidence=TROOP_CONFIDENCE, grayscale=False)
    if Part is not None:
        return Part
    # 向右滑动查找
    for attempt in range(MAX_SCROLL_ATTEMPTS):
        if should_stop(): return None
        print('[滑动] 向右滑动查找 {} ({}) 第{}次'.format(i, what.get(i,str(i)), attempt+1))
        _scroll_donate_panel('right')
        Part = locate_first(troop_template_paths(i), confidence=TROOP_CONFIDENCE, grayscale=False)
        if Part is not None:
            return Part
    # 滑回左侧重新查找
    for _ in range(MAX_SCROLL_ATTEMPTS):
        if should_stop(): return None
        _scroll_donate_panel('left')
    for attempt in range(MAX_SCROLL_ATTEMPTS):
        if should_stop(): return None
        print('[滑动] 向左滑动查找 {} ({}) 第{}次'.format(i, what.get(i,str(i)), attempt+1))
        _scroll_donate_panel('left')
        Part = locate_first(troop_template_paths(i), confidence=TROOP_CONFIDENCE, grayscale=False)
        if Part is not None:
            return Part
    print('[滑动] 未找到兵种 {} ({})，跳过'.format(i, what.get(i,str(i))))
    return None

DONATE_TAB_TEMPLATES={
    'spells': ('./others/spells.png', './others/spells_google_play.png'),
    'machine': ('./others/machine.png', './others/machine_google_play.png'),
}

def _switch_donate_tab(tab_name):
    """切换捐兵面板标签页: 'spells' 或 'machine'"""
    templates = DONATE_TAB_TEMPLATES.get(tab_name, ())
    for tpl in templates:
        if not os.path.exists(tpl):
            continue
        Part = pyautogui.locateOnScreen(tpl, confidence=0.7, grayscale=False)
        if Part is not None:
            Center = pyautogui.center(Part)
            print('[标签] 切换到 {} 标签'.format(tab_name))
            click(Center.x + random.randint(-5, 5), Center.y + random.randint(-3, 3))
            time.sleep(0.4)
            return True
    print('[标签] 未找到 {} 标签按钮'.format(tab_name))
    return False

def give_troops(i,max_clicks=None):
    if max_clicks is None:
        max_clicks=MAX_DONATE_CLICKS_PER_ITEM
    print(i)
    number=0
    Part=_find_troop_with_scroll(i)
    while Part!=None and number<max_clicks:
        if should_stop(): break
        Center=pyautogui.center(Part)
        rgb=pixel_at(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))
        if rgb[0]==rgb[1] and rgb[1]==rgb[2]:
            print('[give_troops] {} ({}) 灰色=库存不足，停止'.format(i, what.get(i,str(i))))
            break
        click(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))
        donate[i]+=1
        number=number+1
        time.sleep(0.3)
        Part=locate_first(troop_template_paths(i), confidence=TROOP_CONFIDENCE, grayscale=False)
    print('捐出'+str(i)+what[i]+str(number)+'个')
    return 0

def give_G(i):
    _switch_donate_tab('machine')  # 切换到攻城机器标签
    Part=locate_first(troop_template_paths(i), confidence=0.9, grayscale=False)
    if Part!=None:
        Center=pyautogui.center(Part)
        print('捐出'+str(i)+what[i])
        click(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))
        donate[i]+=1
    return 0

def give_spells(i,max_clicks=None):
    if max_clicks is None:
        max_clicks=MAX_DONATE_CLICKS_PER_ITEM
    _switch_donate_tab('spells')  # 切换到法术标签
    number=0
    Part=_find_troop_with_scroll(i)
    while Part!=None and number<max_clicks:
        if should_stop(): break
        Center=pyautogui.center(Part)
        rgb=pixel_at(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))
        if rgb[0]==rgb[1] and rgb[1]==rgb[2]:
            print('[give_spells] {} ({}) 灰色=库存不足，停止'.format(i, what.get(i,str(i))))
            break
        click(Center.x+random.randint(-5,7),Center.y+random.randint(-7,5))
        donate[i]+=1
        number=number+1
        time.sleep(0.3)
        Part=locate_first(troop_template_paths(i), confidence=TROOP_CONFIDENCE, grayscale=False)
    print('捐出'+str(i)+what[i]+str(number)+'个')
    return 0

def yyz():
    Part=pyautogui.locateOnScreen('./others/yyz.png', confidence=0.98, grayscale=False)
    if Part!=None:
        Center=pyautogui.center(Part)
        print('友谊战请求')
        time.sleep(random.randint(1, 3)+random.random())
        click(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))
        Part=pyautogui.locateOnScreen('./others/yyz_start.png', confidence=0.95, grayscale=False)
        if Part!=None:
            Center=pyautogui.center(Part)
            time.sleep(random.randint(1, 3)+random.random())
            click(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))
            time.sleep(0.5)
            Part=pyautogui.locateOnScreen('./others/yyz_start2.png', confidence=0.95, grayscale=False)
            if Part!=None:
                Center=pyautogui.center(Part)
                time.sleep(random.randint(1, 3)+random.random())
                click(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))

def main():
        im=pyautogui.screenshot()
        Part = pyautogui.locate('./others/reload.png',im, confidence=0.95, grayscale=False)
        if Part!=None:
            Center=pyautogui.center(Part)
            print(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()))
            print('休息15分钟')
            time.sleep(900)
            Part = pyautogui.locate('./others/reload.png',im, confidence=0.95, grayscale=False)
            click(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))
        Part=pyautogui.locateOnScreen('./others/tryagain.png', confidence=0.95, grayscale=False)
        if Part!=None:
            Center=pyautogui.center(Part)
            print('掉线重连')
            time.sleep(random.randint(1, 3)+random.random())
            click(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))
        Part = pyautogui.locate('./others/tryagain2.png',im, confidence=0.95, grayscale=False)
        if Part!=None:
            Center=pyautogui.center(Part)
            print('未操作重连')
            time.sleep(random.randint(1, 3)+random.random())
            click(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))
        yyz()
        Part = pyautogui.locate('./others/oil.png',im, confidence=0.8, grayscale=False)
        if Part!=None:
            Center=pyautogui.center(Part)
            click(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))
        Part = pyautogui.locate('./others/gold.png',im, confidence=0.8, grayscale=False)
        if Part!=None:
            Center=pyautogui.center(Part)
            click(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))
        Part = pyautogui.locate('./others/water.png',im, confidence=0.8, grayscale=False)
        if Part!=None:
            Center=pyautogui.center(Part)
            click(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))
        # 持续扫描聊天窗口中的增援按钮（用户自行打开聊天）
        Part_help=locate_help_buttons()
        while Part_help:
            if should_stop(): break
            # 取第一个未处理的按钮
            all_help=None
            for btn in Part_help:
                if not help_button_on_cooldown(btn):
                    all_help=btn
                    break
            if all_help is None:
                break
            # 点增援前截图，此时聊天卡片可见，才能识别请求兵种和数量
            im=pyautogui.screenshot()
            raw_results=find_requested_items_with_counts(im)
            # 提取结果和滑动y坐标
            requested_with_counts=[(tid,cnt) for tid,cnt,_ in raw_results]
            scroll_y = raw_results[0][2] if raw_results else 800  # 用实际匹配y坐标
            # 滑动请求区域查找更多兵种（请求太多时需要滑动）
            found_ids=set(tid for tid,cnt in requested_with_counts)
            MAX_REQUEST_SCROLL=3
            for _scroll in range(MAX_REQUEST_SCROLL):
                if should_stop(): break
                # 在请求图标实际y位置向右滑动
                activate_game_window()
                win32api.SetCursorPos((400, scroll_y))
                time.sleep(0.05)
                pyautogui.drag(-200, 0, duration=0.3)
                time.sleep(0.4)
                im2=pyautogui.screenshot()
                more=find_requested_items_with_counts(im2, skip_ids=found_ids)
                new_count=0
                for tid,cnt,_ in more:
                    if tid not in found_ids:
                        requested_with_counts.append((tid,cnt))
                        found_ids.add(tid)
                        new_count+=1
                if new_count==0:
                    break  # 没找到新兵种，停止滑动
                print('[请求滑动] 第{}次滑动发现 {} 个新兵种'.format(_scroll+1, new_count))
            if STRICT_REQUEST_MATCH:
                if not requested_with_counts:
                    # 未指定兵种 → 默认捐龙
                    scan_items=[(i,DEFAULT_REQUEST_COUNT) for i in DEFAULT_DONATE_ITEMS]
                    print('未识别到请求指定兵种，默认捐 '+','.join(what[i] for i in DEFAULT_DONATE_ITEMS))
                else:
                    print('识别到请求兵种: '+', '.join(what[i]+'x'+str(c) for i,c in requested_with_counts))
                    scan_items=requested_with_counts
            else:
                scan_items=[(i,MAX_DONATE_CLICKS_PER_ITEM) for i in DONATION_ORDER]
            # 识别完毕后点击增援打开捐兵面板
            Center=pyautogui.center(all_help)
            click(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))
            time.sleep(1.2)
            # 直接按 scan_items 逐个捐兵（支持滑动查找）
            print('[捐兵] 开始捐兵: {}'.format(', '.join(what.get(tid,str(tid))+'x'+str(c) for tid,c in scan_items)))
            for tid,cnt in scan_items:
                if should_stop(): break
                if type(tid)==int:
                    print('捐兵 '+str(tid)+what[tid]+'x'+str(cnt))
                    give_troops(tid,max_clicks=cnt)
                elif type(tid)==str and tid<'a':
                    give_G(tid)
                else:
                    give_spells(tid,max_clicks=cnt)
            Part=pyautogui.locateOnScreen('./others/closegive.png', confidence=0.8, grayscale=False)
            pyautogui.locate
            if Part!=None:
                Center=pyautogui.center(Part)
                click(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))#识别并关闭增援界面
                time.sleep(0.3)
            else:
                close_donate_panel()
            mark_help_button_handled(all_help)
            time.sleep(0.5)
            # 重新扫描，因为捐完一个后聊天界面会刷新
            Part_help=locate_help_buttons()
        if troops!={} and AUTO_TRAIN_AFTER_DONATION:
            # try:
            for i in troops:
                print('还需要训练'+str(i)+what[i]+str(troops[i])+'个')
            autotrain() 
        elif troops!={}:
            print('新版直接捐兵模式：跳过自动训练，并清空训练队列')
            troops.clear()
            #     print('训练结束')
            # except:
            #     print('训练出错')
            #     for i in troops:
            #         print('还需要训练'+str(i)+what[i]+str(troops[i])+'个')

print('脚本已启动，按 '+STOP_HOTKEY+' 停止并输出捐兵统计。')
while(1):
    try:
        if should_stop():
            print('收到停止快捷键: '+STOP_HOTKEY)
            print_donate_summary()
            sys.exit()
        #main()
        main()
        time.sleep(0.5)
        anti_detected()
        
    except (SystemExit, KeyboardInterrupt):
        print('\n程序停止')
        print_donate_summary()
        sys.exit()
    except Exception as err:
        print('运行异常: '+type(err).__name__+': '+str(err))
        traceback.print_exc(limit=3)
        mistaken()
        
        
    # give_troops(1) #1-23
    # give_G(2)      #1-3
    # give_spells('a') #a-l

# for i in range(23,0,-1):
#     if i==4 or i==5 :
#         continue
#     photo='./troops/'+str(i)+'.png'
#     Part = pyautogui.locateOnScreen(photo, confidence=0.92, grayscale=False)         # <class 'pyscreeze.Box'>
#     if Part==None:
#         print('未识别到图片'+str(i))
#         continue
#     Center=pyautogui.center(Part)
#     print('识别到图片'+str(i))
#     click(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))
#     if i in c:
#         c[i]=c[i]+1
#     else:
#         c[i]=1
#     time.sleep(0.1)
    
# for i in range(1,4):
#     photo='./troops/G'+str(i)+'.png'
#     Part = pyautogui.locateOnScreen(photo, confidence=0.90, grayscale=False)         # <class 'pyscreeze.Box'>
#     if Part==None:
#         print('未识别到图片'+str(i))
#         continue
#     Center=pyautogui.center(Part)
#     print('识别到图片'+str(i))
#     click(Center.x+random.randint(-10,10),Center.y+random.randint(-10,10))
#     if i in c:
#         c['G'+str(i)]=c['G'+str(i)]+1
#     else:
#         c['G'+str(i)]=1
#     break


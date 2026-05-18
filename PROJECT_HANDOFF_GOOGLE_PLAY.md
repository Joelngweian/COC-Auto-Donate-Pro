# COC Helper Google Play Games PC 适配交接说明

## 项目来源

本工作区基于 GitHub 项目 `xtyzhen/COC_helper_xtyzhen` 修改，路径为 `E:\cocAuto`。原项目是 Python 脚本 `locate.py`，使用 `pyautogui + pyscreeze/OpenCV` 做图像识别和鼠标点击，原本面向旧模拟器/旧版 COC UI。

## 当前目标

适配 Windows 版 Google Play Games PC 下载的《部落冲突 (Clash of Clans)》窗口。窗口标题示例：

```text
部落冲突 (Clash of Clans) - joelngweian4123
```

新版 COC 捐兵机制是“直接捐兵”，不需要捐完后再训练兵种。因此原项目的 `autotrain()` 逻辑不应再用于新版。

## 已完成改动

1. `locate.py` 增加 Google Play Games PC 窗口绑定。
   - 使用 `win32gui.EnumWindows` 查找标题包含 `部落冲突` 或 `Clash of Clans` 的窗口。
   - 所有游戏截图限制在该窗口客户区内，不再全屏识别。
   - 点击仍使用屏幕绝对坐标。

2. 兼容新版 `pyautogui/pyscreeze`。
   - 当前环境 `pyautogui 0.9.54 / pyscreeze 1.0.1` 找不到图片时会抛 `ImageNotFoundException`。
   - 已把 `locate/locateOnScreen/locateAllOnScreen` 包装成找不到返回 `None` 或空 tuple，兼容原项目写法。

3. 修改停止热键。
   - 原项目单按 `s` 退出，容易误触。
   - 现改为 `Ctrl+Shift+S`。

4. 适配聊天入口。
   - 旧项目的 `others/open.png` 不匹配 Google Play 版 UI。
   - 现加入 Google Play 版左侧聊天按钮坐标兜底：`GOOGLE_PLAY_CHAT_BUTTON_RATIO=(0.082,0.485)`。

5. 适配聊天卡片中的绿色 `增援` 按钮。
   - 新模板：`others/help_google_play.png`。
   - `locate.py` 会同时识别旧 `others/help.png` 和新 `others/help_google_play.png`。

6. 适配捐兵窗口识别。
   - 新模板：`others/donate_panel_google_play.png`。
   - 用于判断新版捐兵面板是否打开。
   - 新版面板没有旧红色关闭按钮，已增加 `Esc` 关闭逻辑。

7. 新增部分 Google Play 版兵种按钮模板。
   - 目录：`troops/google_play/`
   - 当前已有：`1.png` 野蛮人、`2.png` 弓箭手、`4.png` 哥布林、`5.png` 炸弹人、`7.png` 法师、`15.png` 亡灵。
   - 这些模板是从 `debug/game_window_after_help.png` 捐兵窗口裁剪的按钮头像区域。

8. 新增诊断脚本。
   - 文件：`diagnose_window.py`
   - `python diagnose_window.py`：保存当前游戏客户区截图到 `debug/game_window.png` 并输出模板匹配分数。
   - `python diagnose_window.py --click-chat`：点击一次左侧聊天按钮后截图。
   - `python diagnose_window.py --click-help`：尝试点击聊天卡片中的 `增援` 按钮后截图。

9. 新增 `.gitignore`。
   - 忽略 `debug/`、`__pycache__/`、`*.py[cod]`。

## 重要纠错

之前有一个错误判断：把捐兵窗口底部的“增援的部队和法术”区域当成了“请求兵种”。这是错的。

正确理解如下：

- 聊天卡片中，点击 `增援` 前，`请求:` 下方显示的是对方要求的兵种/法术。
- 点击 `增援` 后弹出的捐兵窗口底部，显示的是自己已经放入/已增援的兵种和法术，不是请求内容。

因此，后续必须从“聊天卡片里的请求区域”识别请求兵种，不能从捐兵窗口底部识别。

为了避免继续误捐，当前代码已把请求模板路径改为：

```text
troops/request_chat_google_play/
```

目前该目录尚未建立完整模板；在严格请求匹配模式下，如果没有识别到聊天卡片请求兵种，脚本会跳过捐兵，避免乱捐。

## 当前安全配置

`locate.py` 顶部相关配置：

```python
AUTO_TRAIN_AFTER_DONATION=False
STRICT_REQUEST_MATCH=True
MAX_DONATE_CLICKS_PER_ITEM=1
HANDLED_REQUEST_COOLDOWN=120
```

含义：

- 不自动训练。
- 必须识别到请求兵种才捐。
- 每个识别到的兵种默认最多点 1 次。
- 同一条 `增援` 按钮处理后冷却 120 秒，避免重复处理。

## 当前已知问题

1. 请求兵种识别尚未正确完成。
   - 必须在聊天面板展开时，从 `请求:` 区域裁剪模板，例如当前截图里 `请求:` 下方有 `x3` 野蛮人。
   - 推荐目录：`troops/request_chat_google_play/1.png` 等。

2. 需要建立“聊天卡片请求区域”的模板匹配逻辑。
   - 在点击 `增援` 前，对 `all_help` 按钮附近的聊天卡片区域截图。
   - 在该区域内匹配 `troops/request_chat_google_play/*.png`。
   - 得到请求兵种集合后，再点击 `增援` 打开捐兵窗口，并只捐这些兵种。

3. 兵种数量识别尚未实现。
   - 当前安全策略是每种请求兵种最多点 1 次。
   - 后续若要支持 `x3`、`x5`，需要 OCR 或数字模板识别。

4. 当前 `troops/google_play/` 只覆盖部分可见兵种。
   - 缺少气球、龙、雷龙、攻城器械、法术等模板。
   - 需要在捐兵窗口可见时继续裁剪补齐。

## 推荐下一步

1. 让用户打开聊天面板，并保证某条请求卡片完整显示。
2. 运行：

```powershell
cd /d E:\cocAuto
python diagnose_window.py --click-chat
```

3. 从 `debug/game_window_after_chat.png` 里裁剪 `请求:` 区域的兵种模板，放到：

```text
troops/request_chat_google_play/
```

4. 修改 `find_requested_items`：
   - 输入应该是点击 `增援` 前的聊天截图。
   - 搜索范围应限制在当前 `增援` 按钮所在聊天卡片附近。
   - 返回请求兵种列表。

5. 主流程应该是：
   - 打开聊天。
   - 找到 `增援` 按钮。
   - 在该按钮对应的聊天卡片中识别 `请求:` 兵种。
   - 如果识别不到，跳过。
   - 如果识别到，点击 `增援` 打开捐兵窗口。
   - 在捐兵窗口中用 `troops/google_play/` 模板点击对应兵种。
   - 关闭捐兵窗口。

## 测试命令

语法检查：

```powershell
python -c "from pathlib import Path; compile(Path('locate.py').read_text(encoding='utf-8-sig'), 'locate.py', 'exec'); print('syntax ok')"
```

窗口/模板诊断：

```powershell
python diagnose_window.py
python diagnose_window.py --click-chat
python diagnose_window.py --click-help
```

实际运行：

```powershell
python locate.py
```

运行前必须确认：如果请求卡片解析还没完成，严格模式会跳过捐兵，这是为了避免误捐。

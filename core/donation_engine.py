# -*- coding: utf-8 -*-
"""
核心捐兵引擎 - 通过子进程运行 locate.py 并捕获输出。
"""
import subprocess
import threading
import queue
import os
import sys
import signal
import json

class DonationEngine:
    """封装 locate.py 的启停和日志捕获。"""

    def __init__(self, log_queue: queue.Queue, stats_callback=None):
        self.log_queue = log_queue
        self.stats_callback = stats_callback
        self._process = None
        self._thread = None
        self._running = False
        self._base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self._python = os.path.join(self._base_dir, '.venv', 'Scripts', 'python.exe')
        self._script = os.path.join(self._base_dir, 'locate.py')

    @property
    def is_running(self):
        return self._running and self._process is not None and self._process.poll() is None

    def start(self):
        if self.is_running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        if self._process and self._process.poll() is None:
            try:
                self._process.terminate()
                self._process.wait(timeout=3)
            except Exception:
                try:
                    self._process.kill()
                except Exception:
                    pass
        self._process = None

    def _run(self):
        try:
            env = os.environ.copy()
            env['PYTHONUNBUFFERED'] = '1'
            env['PYTHONIOENCODING'] = 'utf-8'

            self._process = subprocess.Popen(
                [self._python, '-u', self._script],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                cwd=self._base_dir,
                env=env,
                creationflags=subprocess.CREATE_NO_WINDOW,
                encoding='utf-8',
                errors='replace',
                bufsize=1,
            )
            self.log_queue.put(('[系统] 捐兵引擎已启动 (PID: {})'.format(self._process.pid), 'system'))

            for line in self._process.stdout:
                if not self._running:
                    break
                line = line.rstrip('\n\r')
                if not line:
                    continue
                # 分类日志
                tag = 'info'
                if '捐出' in line or '捐兵' in line:
                    tag = 'donate'
                elif '错误' in line or '异常' in line or '未找到' in line:
                    tag = 'warning'
                elif '[滑动]' in line or '[标签]' in line:
                    tag = 'debug'
                elif '识别到请求' in line:
                    tag = 'request'
                self.log_queue.put((line, tag))

                # 解析捐兵统计
                if self.stats_callback and '捐出' in line:
                    self.stats_callback(line)

            exit_code = self._process.wait() if self._process else -1
            self.log_queue.put(('[系统] 引擎进程已结束 (exit={})'.format(exit_code), 'system'))
        except Exception as e:
            self.log_queue.put(('[系统] 引擎异常: {}'.format(str(e)), 'error'))
        finally:
            self._running = False

    @staticmethod
    def load_config():
        config_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'config.json')
        defaults = {
            'troop_confidence': 0.88,
            'request_confidence': 0.88,
            'stop_hotkey': 'F5',
            'default_donate_items': [9],
            'default_request_count': 1,
            'handled_request_cooldown': 120,
            'strict_request_match': True,
            'max_scroll_attempts': 4,
            'click_delay_troops': 0.3,
            'click_delay_spells': 0.3,
            'panel_open_delay': 1.2,
        }
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                defaults.update(data)
        except (FileNotFoundError, json.JSONDecodeError):
            pass
        return defaults

    @staticmethod
    def save_config(config: dict):
        config_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'config.json')
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=4, ensure_ascii=False)

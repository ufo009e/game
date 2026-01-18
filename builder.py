#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🎮 小小游戏开发者平台启动器 🎮
Kids Game Developer Platform Launcher

跨平台支持: Windows, Linux, macOS
"""

import os
import sys
import json
import platform
import subprocess
import threading
import queue
import shutil
import time
import base64
import re
import mimetypes
import atexit
import signal
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any, Callable
from io import BytesIO

# 修复Windows控制台编码
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except:
        pass

# 全局异常捕获
def global_exception_handler(exc_type, exc_value, exc_traceback):
    """捕获未处理的异常并写入日志"""
    import traceback
    import time
    
    error_msg = "".join(traceback.format_exception(exc_type, exc_value, exc_traceback))
    
    # 写入文件
    try:
        with open("crash_log.txt", "w", encoding="utf-8") as f:
            f.write(f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(error_msg)
    except:
        pass
        
    # 尝试显示错误弹窗 (如果tkinter可用)
    try:
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("启动错误", f"程序遇到错误:\n\n{exc_value}\n\n详情请查看 crash_log.txt")
        root.destroy()
    except:
        pass

sys.excepthook = global_exception_handler

# GUI相关
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, scrolledtext, filedialog

# 尝试导入ttkbootstrap获得更美观的界面
try:
    import ttkbootstrap as ttkb
    from ttkbootstrap.constants import *
    HAS_TTKBOOTSTRAP = True
except ImportError:
    HAS_TTKBOOTSTRAP = False

# 网络请求
try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

# 图片处理
try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

# 音频处理
try:
    import sounddevice as sd
    import numpy as np
    HAS_AUDIO = True
except ImportError:
    HAS_AUDIO = False

# Whisper
# Set Hugging Face mirror for downloads in China
import os
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

try:
    from faster_whisper import WhisperModel
    HAS_WHISPER = True
except ImportError:
    HAS_WHISPER = False

# 检测CUDA
try:
    import torch
    HAS_CUDA = torch.cuda.is_available()
except ImportError:
    HAS_CUDA = False


# ==================== 配置 ====================

class Config:
    """配置类"""
    if platform.system() == "Windows":
        PROJECTS_DIR = Path(r"C:\Users\sophi\Desktop\game")
    else:
        PROJECTS_DIR = Path.home() / "Desktop" / "game"
    
    OPENCODE_PORT = 2380
    OPENCODE_HOST = "127.0.0.1"
    API_BASE_URL = f"http://{OPENCODE_HOST}:{OPENCODE_PORT}"
    API_TIMEOUT = 600  # 10分钟超时
    
    # Whisper配置
    WHISPER_MODEL = "small"  # tiny, base, small 等
    WHISPER_DEVICE = "cuda" if HAS_CUDA else "cpu"
    WHISPER_COMPUTE = "float16" if HAS_CUDA else "int8"
    SAMPLE_RATE = 16000
    
    # 界面主题配置
    THEME_NAME = "minty"  # 可选: cosmo, flatly, journal, lumen, minty, yeti, pulse, sandstone
    
    COLORS = {
        "primary": "#78C2AD",    # Minty Green
        "secondary": "#F3969A",  # Soft Red
        "success": "#56CC9D",    # Bright Green
        "warning": "#FFCE67",    # Warm Yellow
        "info": "#6CC3D5",       # Soft Blue
        "danger": "#FF7851",     # Orange Red
        "bg_light": "#F7F9FA",   # Very Light Gray
        "bg_dark": "#343A40",    # Dark Gray
        "text_light": "#FFFFFF",
        "text_dark": "#5A5A5A",
        "code_bg": "#282C34",
        "bubble_user": "#D1E7DD", # User Bubble Green
        "bubble_ai": "#FFFFFF",   # AI Bubble White
    }
    
    EMOJIS = {
        "game": "🎮", "folder": "📁", "new": "✨", "delete": "🗑️",
        "chat": "💬", "robot": "🤖", "star": "⭐", "rocket": "🚀",
        "happy": "😊", "think": "🤔", "success": "✅", "error": "❌",
        "loading": "⏳", "settings": "⚙️", "model": "🧠", "session": "📝",
        "file": "📎", "image": "🖼️", "mic": "🎤", "stop": "⏹️",
        "play": "▶️", "edit": "✏️", "save": "💾", "refresh": "🔄",
    }
    
    # 项目图标列表 - 用于为不同项目显示不同图标
    PROJECT_ICONS = [
        "🎮", "🎯", "🎪", "🎨", "🎭", "🎰", "🎲", "🎳",
        "🏆", "🎸", "🎹", "🎺", "🎻", "🎬", "🎤", "🎧",
        "🚀", "🛸", "🌟", "⭐", "🌙", "🌈", "🔥", "💎",
        "🦄", "🐉", "🦊", "🐼", "🐨", "🦁", "🐯", "🐻",
        "🌸", "🌺", "🍀", "🌴", "🌵", "🍄", "🌻", "🌷",
    ]


# ==================== 平台工具 ====================

class PlatformUtils:
    """跨平台工具类"""
    
    @staticmethod
    def get_system() -> str:
        return platform.system().lower()
    
    @staticmethod
    def find_opencode_path() -> Optional[str]:
        system = PlatformUtils.get_system()
        
        if system == "windows":
            possible_paths = [
                r"C:\Program Files\nodejs\opencode.cmd",
                r"C:\Program Files\nodejs\opencode",
                os.path.expanduser(r"~\AppData\Roaming\npm\opencode.cmd"),
            ]
            for path in possible_paths:
                if os.path.exists(path):
                    return path
            try:
                result = subprocess.run(["cmd", "/c", "where", "opencode"], capture_output=True, text=True, timeout=5)
                if result.returncode == 0:
                    for p in result.stdout.strip().split('\n'):
                        if p.strip() and os.path.exists(p.strip()):
                            return p.strip()
            except:
                pass
        else:
            try:
                result = subprocess.run(["which", "opencode"], capture_output=True, text=True, timeout=5)
                if result.returncode == 0:
                    return result.stdout.strip()
            except:
                pass
        return None
    
    @staticmethod
    def get_opencode_command() -> List[str]:
        system = PlatformUtils.get_system()
        opencode_path = PlatformUtils.find_opencode_path()
        
        if system == "windows":
            if opencode_path:
                return [opencode_path, "serve", "--port", str(Config.OPENCODE_PORT)]
            return ["cmd", "/c", "opencode", "serve", "--port", str(Config.OPENCODE_PORT)]
        else:
            if opencode_path:
                return [opencode_path, "serve", "--port", str(Config.OPENCODE_PORT)]
            return ["opencode", "serve", "--port", str(Config.OPENCODE_PORT)]
    
    @staticmethod
    def is_port_in_use(port: int) -> bool:
        """检测端口是否被占用"""
        import socket
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.connect(('127.0.0.1', port))
                return True
            except ConnectionRefusedError:
                return False
            except:
                return False
    
    @staticmethod
    def is_server_running() -> bool:
        if not HAS_REQUESTS:
            return False
        try:
            response = requests.get(f"{Config.API_BASE_URL}/session", timeout=2)
            return response.status_code == 200
        except:
            return False


# ==================== Markdown 渲染器 ====================

class MarkdownRenderer:
    """Markdown渲染器"""
    
    def __init__(self, text_widget: tk.Text):
        self.text = text_widget
        self._setup_tags()
    
    def _setup_tags(self):
        """设置文本标签 - 增强版样式"""
        # 基础字体
        base_font = ("Microsoft YaHei UI", 11)
        code_font = ("Cascadia Code", 10)  # 更现代的代码字体
        
        # 标题 - 渐变色系
        self.text.tag_configure("h1", font=("Microsoft YaHei UI", 18, "bold"), foreground="#2E86AB", spacing3=12, spacing1=8)
        self.text.tag_configure("h2", font=("Microsoft YaHei UI", 15, "bold"), foreground="#3D9970", spacing3=10, spacing1=6)
        self.text.tag_configure("h3", font=("Microsoft YaHei UI", 13, "bold"), foreground="#FF6B35", spacing3=8, spacing1=4)
        
        # 代码 - 深色主题风格（无边框）
        self.text.tag_configure("code", font=code_font, background="#F5F5F5", foreground="#D81B60")
        self.text.tag_configure("code_block", font=code_font, background="#2B2B2B", foreground="#E8E8E8", 
                               lmargin1=15, lmargin2=15, spacing1=8, spacing3=8)
        self.text.tag_configure("code_lang", font=("Microsoft YaHei UI", 9), background="#333333", foreground="#6A9955")
        
        # 语法高亮 (代码块内)
        self.text.tag_configure("code_keyword", foreground="#569CD6", font=code_font)    # 关键字 - 蓝色
        self.text.tag_configure("code_string", foreground="#CE9178", font=code_font)     # 字符串 - 橙色
        self.text.tag_configure("code_comment", foreground="#6A9955", font=code_font)    # 注释 - 绿色
        self.text.tag_configure("code_number", foreground="#B5CEA8", font=code_font)     # 数字 - 浅绿
        self.text.tag_configure("code_function", foreground="#DCDCAA", font=code_font)   # 函数 - 黄色
        
        # 列表
        self.text.tag_configure("bullet", lmargin1=20, lmargin2=35, foreground="#333333")
        self.text.tag_configure("bullet_icon", foreground="#FF6B35")
        
        # 粗体/斜体
        self.text.tag_configure("bold", font=("Microsoft YaHei UI", 11, "bold"), foreground="#1A1A1A")
        self.text.tag_configure("italic", font=("Microsoft YaHei UI", 11, "italic"), foreground="#444444")
        self.text.tag_configure("bold_italic", font=("Microsoft YaHei UI", 11, "bold italic"))
        
        # 链接 - 可点击样式
        self.text.tag_configure("link", foreground="#0969DA", underline=True)
        self.text.tag_bind("link", "<Enter>", lambda e: self.text.config(cursor="hand2"))
        self.text.tag_bind("link", "<Leave>", lambda e: self.text.config(cursor=""))
        
        # 表格 - 更清晰的边框
        self.text.tag_configure("table", font=code_font, background="#FAFAFA", spacing1=3, spacing3=3)
        self.text.tag_configure("table_header", font=(code_font[0], code_font[1], "bold"), 
                               background="#E3F2FD", foreground="#1565C0", spacing1=3, spacing3=3)
        self.text.tag_configure("table_border", foreground="#90CAF9")
        
        # 引用 - 左侧高亮条效果
        self.text.tag_configure("quote", foreground="#5D6D7E", lmargin1=20, lmargin2=25, 
                               font=("Microsoft YaHei UI", 11, "italic"), background="#F8F9FA")
        
        # 分隔线
        self.text.tag_configure("hr", foreground="#BDC3C7")
        
        # 特殊标记
        self.text.tag_configure("highlight", background="#FFF59D", foreground="#333333")
        self.text.tag_configure("success", foreground="#27AE60")
        self.text.tag_configure("warning", foreground="#F39C12")
        self.text.tag_configure("error", foreground="#E74C3C")
    
    def render(self, markdown_text: str):
        """渲染Markdown文本"""
        lines = markdown_text.split('\n')
        in_code_block = False
        code_block_content = []
        code_lang = ""
        in_table = False
        table_rows = []
        
        i = 0
        while i < len(lines):
            line = lines[i]
            
            # 代码块
            if line.strip().startswith('```'):
                if in_code_block:
                    # 结束代码块
                    code_text = '\n'.join(code_block_content)
                    if code_text:
                        self.text.insert(tk.END, f"[{code_lang or 'code'}]\n", "code")
                        self.text.insert(tk.END, code_text + '\n', "code_block")
                    code_block_content = []
                    code_lang = ""
                    in_code_block = False
                else:
                    # 开始代码块
                    code_lang = line.strip()[3:].strip()
                    in_code_block = True
                i += 1
                continue
            
            if in_code_block:
                code_block_content.append(line)
                i += 1
                continue
            
            # 表格检测
            if '|' in line and line.strip().startswith('|'):
                if not in_table:
                    in_table = True
                table_rows.append(line)
                i += 1
                continue
            elif in_table:
                # 渲染表格
                self._render_table(table_rows)
                table_rows = []
                in_table = False
            
            # 分隔线
            if re.match(r'^[-*_]{3,}\s*$', line.strip()):
                self.text.insert(tk.END, "─" * 50 + '\n', "hr")
                i += 1
                continue
            
            # 引用
            if line.strip().startswith('>'):
                quote_text = line.strip()[1:].strip()
                self.text.insert(tk.END, f"│ {quote_text}\n", "quote")
                i += 1
                continue
            
            # 标题
            if line.startswith('### '):
                self.text.insert(tk.END, line[4:] + '\n', "h3")
            elif line.startswith('## '):
                self.text.insert(tk.END, line[3:] + '\n', "h2")
            elif line.startswith('# '):
                self.text.insert(tk.END, line[2:] + '\n', "h1")
            # 列表
            elif line.strip().startswith('- ') or line.strip().startswith('* '):
                indent = len(line) - len(line.lstrip())
                bullet = '  ' * (indent // 2) + '• '
                self.text.insert(tk.END, bullet + line.strip()[2:] + '\n', "bullet")
            elif re.match(r'^\s*\d+\. ', line):
                self.text.insert(tk.END, '  ' + line.strip() + '\n', "bullet")
            # 空行
            elif not line.strip():
                self.text.insert(tk.END, '\n')
            else:
                # 处理行内格式
                self._render_inline(line + '\n')
            
            i += 1
        
        # 处理剩余的代码块
        if code_block_content:
            code_text = '\n'.join(code_block_content)
            self.text.insert(tk.END, code_text + '\n', "code_block")
        
        # 处理剩余的表格
        if table_rows:
            self._render_table(table_rows)
    
    def _render_inline(self, text: str):
        """渲染行内格式"""
        # 使用正则处理行内格式
        patterns = [
            (r'\*\*\*(.+?)\*\*\*', 'bold_italic'),  # ***粗斜体***
            (r'\*\*(.+?)\*\*', 'bold'),              # **粗体**
            (r'__(.+?)__', 'bold'),                  # __粗体__
            (r'\*(.+?)\*', 'italic'),                # *斜体*
            (r'_(.+?)_', 'italic'),                  # _斜体_
            (r'`(.+?)`', 'code'),                    # `代码`
            (r'\[(.+?)\]\((.+?)\)', 'link'),         # [链接](url)
        ]
        
        # 简单处理：逐字符检查
        i = 0
        while i < len(text):
            matched = False
            
            # 行内代码
            if text[i] == '`':
                end = text.find('`', i + 1)
                if end != -1:
                    self.text.insert(tk.END, text[i+1:end], "code")
                    i = end + 1
                    matched = True
            
            # 粗斜体 ***
            if not matched and text[i:i+3] == '***':
                end = text.find('***', i + 3)
                if end != -1:
                    self.text.insert(tk.END, text[i+3:end], "bold_italic")
                    i = end + 3
                    matched = True
            
            # 粗体 **
            if not matched and text[i:i+2] == '**':
                end = text.find('**', i + 2)
                if end != -1:
                    self.text.insert(tk.END, text[i+2:end], "bold")
                    i = end + 2
                    matched = True
            
            # 斜体 *
            if not matched and text[i] == '*' and (i == 0 or text[i-1] not in '*'):
                end = text.find('*', i + 1)
                if end != -1 and (end + 1 >= len(text) or text[end+1] != '*'):
                    self.text.insert(tk.END, text[i+1:end], "italic")
                    i = end + 1
                    matched = True
            
            if not matched:
                self.text.insert(tk.END, text[i])
                i += 1
    
    def _render_table(self, rows: List[str]):
        """渲染表格"""
        if len(rows) < 2:
            return
        
        # 解析表格
        parsed_rows = []
        for row in rows:
            cells = [c.strip() for c in row.strip('|').split('|')]
            # 跳过分隔行
            if not all(re.match(r'^[-:]+$', c) for c in cells if c):
                parsed_rows.append(cells)
        
        if not parsed_rows:
            return
        
        # 计算列宽
        col_count = max(len(row) for row in parsed_rows)
        col_widths = [0] * col_count
        for row in parsed_rows:
            for i, cell in enumerate(row):
                if i < col_count:
                    col_widths[i] = max(col_widths[i], len(cell) + 2)
        
        # 确保最小宽度
        col_widths = [max(w, 8) for w in col_widths]
        
        # 渲染表头边框
        border = '┌' + '┬'.join('─' * w for w in col_widths) + '┐\n'
        self.text.insert(tk.END, border, "table_border")
        
        # 渲染表格内容
        for i, row in enumerate(parsed_rows):
            line = '│'
            for j in range(col_count):
                cell = row[j] if j < len(row) else ''
                line += cell.center(col_widths[j]) + '│'
            
            tag = "table_header" if i == 0 else "table"
            self.text.insert(tk.END, line + '\n', tag)
            
            # 表头后的分隔线
            if i == 0:
                sep = '├' + '┼'.join('─' * w for w in col_widths) + '┤\n'
                self.text.insert(tk.END, sep, "table_border")
        
        # 渲染表尾边框
        border = '└' + '┴'.join('─' * w for w in col_widths) + '┘\n'
        self.text.insert(tk.END, border, "table_border")
        self.text.insert(tk.END, '\n')


# ==================== Whisper 语音服务 ====================

class WhisperService:
    """Whisper语音转文字服务"""
    
    def __init__(self, log_callback: Callable = None):
        self.model = None
        self.is_recording = False
        self.audio_data = []
        self.log_callback = log_callback
        self.status = "未初始化"
        self.device = Config.WHISPER_DEVICE
        self.model_name = Config.WHISPER_MODEL
    
    def _log(self, msg: str, level: str = "info"):
        if self.log_callback:
            self.log_callback(msg, level)
    
    def initialize(self) -> bool:
        """初始化Whisper模型"""
        if not HAS_WHISPER:
            self.status = "未安装 faster-whisper"
            self._log("Whisper未安装，请运行: pip install faster-whisper", "error")
            return False
        
        if not HAS_AUDIO:
            self.status = "未安装音频库"
            self._log("音频库未安装，请运行: pip install sounddevice numpy", "error")
            return False
        
        try:
            self._log(f"正在加载Whisper模型 ({self.model_name})...")
            self._log(f"设备: {self.device}, 计算类型: {Config.WHISPER_COMPUTE}")
            self.status = "加载中..."
            
            self.model = WhisperModel(
                self.model_name,
                device=self.device,
                compute_type=Config.WHISPER_COMPUTE
            )
            
            self.status = f"就绪 ({self.device.upper()})"
            self._log(f"Whisper模型加载成功！使用 {self.device.upper()}", "success")
            return True
        except Exception as e:
            self.status = f"加载失败: {str(e)[:30]}"
            self._log(f"Whisper加载失败: {e}", "error")
            return False
    
    def start_recording(self):
        """开始录音"""
        if not HAS_AUDIO:
            return False
        
        self.is_recording = True
        self.audio_data = []
        
        def callback(indata, frames, time, status):
            if self.is_recording:
                self.audio_data.append(indata.copy())
        
        try:
            self.stream = sd.InputStream(
                samplerate=Config.SAMPLE_RATE,
                channels=1,
                dtype='float32',
                callback=callback
            )
            self.stream.start()
            self._log("开始录音...", "info")
            return True
        except Exception as e:
            self._log(f"录音失败: {e}", "error")
            return False
    
    def stop_recording(self) -> Optional[str]:
        """停止录音并转文字"""
        if not self.is_recording:
            return None
        
        self.is_recording = False
        
        try:
            self.stream.stop()
            self.stream.close()
        except:
            pass
        
        if not self.audio_data:
            return None
        
        try:
            # 合并音频数据
            audio = np.concatenate(self.audio_data, axis=0).flatten()
            
            if len(audio) < Config.SAMPLE_RATE * 0.5:  # 至少0.5秒
                self._log("录音太短", "warning")
                return None
            
            self._log("正在转换语音...")
            
            # 转文字
            segments, info = self.model.transcribe(
                audio,
                beam_size=5,
                language="zh",
                vad_filter=True
            )
            
            text = " ".join([seg.text for seg in segments]).strip()
            self._log(f"识别结果: {text[:50]}...", "success")
            return text
        except Exception as e:
            self._log(f"语音识别失败: {e}", "error")
            return None
    
    def get_status(self) -> str:
        return self.status


# ==================== OpenCode API 客户端 ====================

class OpenCodeAPIClient:
    """OpenCode API 客户端"""
    
    def __init__(self):
        self.base_url = Config.API_BASE_URL
        self.current_project_dir: str = str(Config.PROJECTS_DIR)
        self.current_session_id: str = ""
        self.current_model: str = ""
        self.current_provider_id: str = ""
        self.current_agent: str = ""
        self.available_models: List[Dict] = []
        self.available_agents: List[Dict] = []
        self.sessions: List[Dict] = []
        self.event_thread: Optional[threading.Thread] = None
        self.stop_event = threading.Event()
        self.debug_callback: Optional[Callable] = None
        self.verbose_debug: bool = False  # 详细调试模式
        self.last_error: str = ""
        self.pending_files: List[Dict] = []
    
    def set_debug_callback(self, callback: Callable):
        self.debug_callback = callback
    
    def _log_debug(self, message: str, level: str = "info"):
        if self.debug_callback:
            self.debug_callback(message, level)
    
    def _request(self, method: str, endpoint: str, **kwargs) -> Optional[Dict]:
        if not HAS_REQUESTS:
            return None
        
        url = f"{self.base_url}{endpoint}"
        params = kwargs.get('params', {})
        params['directory'] = self.current_project_dir
        kwargs['params'] = params
        
        # 使用配置的超时时间
        if 'timeout' not in kwargs:
            kwargs['timeout'] = Config.API_TIMEOUT
        
        self._log_debug(f"API: {method} {endpoint}")
        
        # 详细调试：打印请求信息
        if self.verbose_debug:
            self._log_debug(f"[REQUEST] URL: {url}", "info")
            self._log_debug(f"[REQUEST] Params: {json.dumps(params, ensure_ascii=False)}", "info")
            if 'json' in kwargs:
                body = json.dumps(kwargs['json'], ensure_ascii=False, indent=2)
                self._log_debug(f"[REQUEST] Body:\n{body}", "info")
            if 'headers' in kwargs:
                self._log_debug(f"[REQUEST] Headers: {kwargs['headers']}", "info")
        
        try:
            response = requests.request(method, url, **kwargs)
            
            # 详细调试：打印响应信息
            if self.verbose_debug:
                self._log_debug(f"[RESPONSE] Status: {response.status_code}", "info")
                self._log_debug(f"[RESPONSE] Headers: {dict(response.headers)}", "info")
                try:
                    resp_body = response.text[:2000]
                    self._log_debug(f"[RESPONSE] Body:\n{resp_body}", "info")
                except:
                    pass
            
            if response.status_code == 200:
                self._log_debug(f"成功: {endpoint}", "success")
                try:
                    return response.json()
                except:
                    return {"raw": response.text}
            else:
                self._log_debug(f"错误 {response.status_code}: {response.text[:200]}", "error")
                self.last_error = response.text[:200]
                return None
        except Exception as e:
            self._log_debug(f"请求错误: {e}", "error")
            self.last_error = str(e)
            return None
    
    def get_providers(self) -> Dict:
        """获取已连接的provider和模型"""
        result = self._request('GET', '/provider')
        if result:
            connected_ids = result.get('connected', [])
            self.available_models = []
            for provider in result.get('all', []):
                provider_id = provider.get('id', '')
                if provider_id not in connected_ids:
                    continue
                provider_name = provider.get('name', '')
                for model_id, model_info in provider.get('models', {}).items():
                    if isinstance(model_info, dict):
                        self.available_models.append({
                            'id': model_id,
                            'provider_id': provider_id,
                            'provider_name': provider_name,
                            'name': model_info.get('name', model_id),
                        })
        return result if result else {}
    
    def get_models(self) -> List[Dict]:
        if not self.available_models:
            self.get_providers()
        return self.available_models
    
    def get_agents(self) -> List[Dict]:
        """获取可用的Agent列表"""
        result = self._request('GET', '/agent')
        if result and isinstance(result, list):
            self.available_agents = result
        elif result and isinstance(result, dict):
            # 可能返回的是包含agents的对象
            self.available_agents = result.get('agents', [])
        else:
            self.available_agents = []
        return self.available_agents
    
    def list_sessions(self) -> List[Dict]:
        result = self._request('GET', '/session')
        self.sessions = result if result else []
        return self.sessions
    
    def create_session(self, title: str = None) -> Optional[Dict]:
        data = {'title': title} if title else {}
        result = self._request('POST', '/session', json=data)
        if result:
            self.current_session_id = result.get('id', '')
            self.list_sessions()
        return result
    
    def get_session_messages(self, session_id: str = None) -> List[Dict]:
        sid = session_id or self.current_session_id
        if not sid:
            return []
        result = self._request('GET', f'/session/{sid}/message')
        return result if result else []
    
    def get_last_used_model(self) -> Optional[Dict]:
        """从最近的session消息中获取上次使用的模型"""
        # 获取所有sessions
        sessions = self.list_sessions()
        if not sessions:
            return None
        
        # 遍历sessions找到最近使用的模型
        for session in sessions:
            sid = session.get('id', '')
            if not sid:
                continue
            
            messages = self.get_session_messages(sid)
            if not messages:
                continue
            
            # 从最后一条assistant消息获取模型信息
            for msg in reversed(messages):
                info = msg.get('info', {})
                if info.get('role') == 'assistant':
                    model_id = info.get('modelID')
                    provider_id = info.get('providerID')
                    if model_id and provider_id:
                        return {
                            'provider_id': provider_id,
                            'model_id': model_id
                        }
        
        return None
    
    def add_file(self, file_path: str = None, image_data: bytes = None, mime_type: str = None, filename: str = None):
        """添加文件到待发送列表"""
        if file_path:
            path = Path(file_path)
            if path.exists():
                mime = mimetypes.guess_type(str(path))[0] or 'application/octet-stream'
                with open(path, 'rb') as f:
                    data = base64.b64encode(f.read()).decode('utf-8')
                self.pending_files.append({
                    'type': 'file',
                    'mime': mime,
                    'filename': path.name,
                    'url': f"data:{mime};base64,{data}"
                })
        elif image_data and mime_type:
            data = base64.b64encode(image_data).decode('utf-8')
            self.pending_files.append({
                'type': 'file',
                'mime': mime_type,
                'filename': filename or 'clipboard_image.png',
                'url': f"data:{mime_type};base64,{data}"
            })
    
    def clear_pending_files(self):
        """清空待发送文件"""
        self.pending_files = []
    
    def send_message(self, content: str, callback: Callable = None) -> bool:
        """发送消息"""
        if not self.current_session_id:
            session = self.create_session()
            if not session:
                return False
        
        # 构建消息parts
        parts = []
        
        # 添加文件
        for f in self.pending_files:
            parts.append(f)
        
        # 添加文本
        if content:
            parts.append({'type': 'text', 'text': content})
        
        if not parts:
            return False
        
        data = {'parts': parts}
        
        # 添加模型
        if self.current_provider_id and self.current_model:
            data['model'] = {
                'providerID': self.current_provider_id,
                'modelID': self.current_model
            }
        
        self._log_debug(f"发送: provider={self.current_provider_id}, model={self.current_model}, files={len(self.pending_files)}")
        
        # 启动事件监听 - 强制重新启动监听器
        if callback:
            print(f"[DEBUG send_message] Starting event listener")
            self._start_event_listener(callback)
        
        # 发送消息
        url = f"{self.base_url}/session/{self.current_session_id}/message"
        params = {'directory': self.current_project_dir}
        
        try:
            print(f"[DEBUG API send_message] Sending POST to {url}")
            print(f"[DEBUG API send_message] Request data: {data}")
            response = requests.post(url, params=params, json=data, timeout=Config.API_TIMEOUT, stream=True)
            print(f"[DEBUG API send_message] Response status: {response.status_code}")
            if response.status_code == 200:
                self._log_debug("消息发送成功", "success")
                self.clear_pending_files()
                return True
            else:
                self._log_debug(f"发送失败: {response.status_code} - {response.text[:100]}", "error")
                return False
        except Exception as e:
            self._log_debug(f"发送错误: {e}", "error")
            return False
    
    def _start_event_listener(self, callback: Callable):
        """启动事件监听"""
        print(f"[DEBUG _start_event_listener] Starting event listener")
        # 先停止之前的监听器
        self.stop_event.set()
        if self.event_thread and self.event_thread.is_alive():
            print(f"[DEBUG _start_event_listener] Waiting for previous thread to stop")
            try:
                self.event_thread.join(timeout=2)
            except:
                pass

        # 确保完全停止
        time.sleep(0.1)
        self.stop_event.clear()
        print(f"[DEBUG _start_event_listener] Previous thread stopped, starting new one")
        
        def listen():
            try:
                url = f"{self.base_url}/event"
                params = {'directory': self.current_project_dir}
                print(f"[DEBUG _start_event_listener] Connecting to event stream: {url}")

                with requests.get(url, params=params, stream=True, timeout=Config.API_TIMEOUT) as response:
                    print(f"[DEBUG _start_event_listener] Event stream connected: {response.status_code}")
                    if self.verbose_debug:
                        self._log_debug(f"[EVENT] 连接建立, Status: {response.status_code}", "info")

                    if response.status_code != 200:
                        callback('error', f"连接失败: {response.status_code}")
                        return
                    
                    event_count = 0
                    for line in response.iter_lines():
                        if self.stop_event.is_set():
                            print(f"[DEBUG _start_event_listener] Stop event set, breaking")
                            break
                        if not line:
                            continue
                        event_count += 1
                        print(f"[DEBUG _start_event_listener] Received event #{event_count}")
                            
                        try:
                            line_str = line.decode('utf-8')
                        except:
                            continue
                            
                        if not line_str.startswith('data: '):
                            continue
                        
                        try:
                            data = json.loads(line_str[6:])
                            event_type = data.get('type', '')
                            props = data.get('properties', {})
                            
                            # 详细调试 - 记录完整原始响应
                            if self.verbose_debug:
                                # 完整记录原始JSON（不过滤）
                                raw_json = json.dumps(data, ensure_ascii=False, indent=2)
                                self._log_debug(f"[RAW EVENT]\n{raw_json}", "info")
                            
                            if event_type == 'message.part.updated':
                                part = props.get('part', {})
                                part_type = part.get('type', '')
                                
                                # 处理文本增量 (main response)
                                if part_type == 'text':
                                    delta = props.get('delta', '')
                                    if delta:
                                        callback('chunk', delta)
                                
                                # 处理推理/思考 (reasoning content)
                                elif part_type == 'reasoning':
                                    # reasoning 没有 delta，使用完整的 text 字段
                                    text = part.get('text', '')
                                    if text:
                                        callback('reasoning', text)
                                
                                # 处理工具调用 - 关键修复：API返回的是 type: "tool"
                                elif part_type == 'tool':
                                    tool_name = part.get('tool', '工具')
                                    state = part.get('state', {})
                                    status = state.get('status', '')
                                    tool_input = state.get('input', {})
                                    
                                    if status == 'pending':
                                        callback('status', f"🔧 准备调用: {tool_name}")
                                    elif status == 'running':
                                        # 提取关键参数显示
                                        if tool_name == 'write':
                                            file_path = tool_input.get('filePath', '')
                                            if file_path:
                                                short_path = file_path.split('\\')[-1] if '\\' in file_path else file_path.split('/')[-1]
                                                callback('status', f"📝 写入文件: {short_path}")
                                        elif tool_name == 'read':
                                            file_path = tool_input.get('filePath', '')
                                            if file_path:
                                                short_path = file_path.split('\\')[-1] if '\\' in file_path else file_path.split('/')[-1]
                                                callback('status', f"📖 读取文件: {short_path}")
                                        elif tool_name == 'glob':
                                            callback('status', f"🔍 搜索文件...")
                                        elif tool_name == 'grep':
                                            callback('status', f"🔍 搜索内容...")
                                        elif tool_name == 'bash':
                                            cmd = tool_input.get('command', '')[:30]
                                            callback('status', f"💻 执行命令: {cmd}...")
                                        else:
                                            callback('status', f"🔧 执行: {tool_name}")
                                    elif status == 'completed':
                                        output = state.get('output', '')
                                        title = state.get('title', '')
                                        
                                        # 发送状态通知
                                        if title:
                                            callback('status', f"✅ 完成: {title}")
                                        else:
                                            callback('status', f"✅ {tool_name} 完成")
                                        
                                        # 发送工具结果用于折叠显示
                                        # 构建详情信息
                                        details_parts = []
                                        if tool_input:
                                            if tool_name == 'write' and tool_input.get('filePath'):
                                                details_parts.append(f"文件: {tool_input.get('filePath')}")
                                            elif tool_name == 'read' and tool_input.get('filePath'):
                                                details_parts.append(f"文件: {tool_input.get('filePath')}")
                                            elif tool_name == 'bash' and tool_input.get('command'):
                                                details_parts.append(f"命令: {tool_input.get('command')}")
                                            elif tool_name == 'glob' and tool_input.get('pattern'):
                                                details_parts.append(f"模式: {tool_input.get('pattern')}")
                                            elif tool_name == 'grep':
                                                details_parts.append(f"搜索: {tool_input.get('pattern', '')}")
                                        
                                        # 添加输出（截断过长内容）
                                        if output:
                                            output_preview = output[:500] + "..." if len(output) > 500 else output
                                            details_parts.append(f"输出:\n{output_preview}")
                                        
                                        callback('tool_result', {
                                            'tool': tool_name,
                                            'status': title if title else '完成',
                                            'details': '\n'.join(details_parts)
                                        })
                                
                                # 步骤开始
                                elif part_type == 'step-start':
                                    callback('status', "📋 开始新步骤...")
                                
                                # 步骤结束
                                elif part_type == 'step-finish':
                                    reason = part.get('reason', '')
                                    tokens = part.get('tokens', {})
                                    input_tokens = tokens.get('input', 0)
                                    output_tokens = tokens.get('output', 0)
                                    if reason == 'tool-calls':
                                        callback('status', f"🔄 继续处理... (tokens: {input_tokens}+{output_tokens})")
                                    else:
                                        callback('status', f"✨ 步骤完成 (tokens: {input_tokens}+{output_tokens})")
                                
                                # 推理/思考
                                elif part_type == 'reasoning':
                                    # reasoning 没有 delta，使用完整的 text 字段
                                    text = part.get('text', '')
                                    if text:
                                        callback('reasoning', text)
                            
                            # 消息更新 - 检查完成状态
                            elif event_type == 'message.updated':
                                info = props.get('info', {})
                                role = info.get('role', '')
                                finish = info.get('finish', '')

                                print(f"[DEBUG message.updated] role={role}, finish={finish}, completed={info.get('completed', 'N/A')}")

                                if role == 'assistant' and finish:
                                    print(f"[DEBUG] Processing message.updated: role={role}, finish={finish}")
                                    if self.verbose_debug:
                                        self._log_debug(f"[EVENT] 消息状态: {finish}", "info")

                                    # tool-calls 表示AI正在调用工具，还没有完成
                                    # 只有 stop/length/error 等才是真正完成
                                    if finish == 'tool-calls':
                                        print(f"[DEBUG] Tool calls in progress")
                                        callback('status', f"🔧 工具调用中...")
                                    else:
                                        # 真正完成: stop, length, content_filter, error
                                        print(f"[DEBUG] Message completed with finish={finish}, calling done callback")
                                        if self.verbose_debug:
                                            self._log_debug(f"[EVENT] 完成: {finish}", "success")
                                        callback('done', {
                                            'finish': finish,
                                            'tokens': info.get('tokens', {}),
                                            'cost': info.get('cost', 0)
                                        })
                                        self.stop_event.set()
                                        return
                            
                            # 文件编辑通知
                            elif event_type == 'file.edited':
                                file_path = props.get('file', '')
                                if file_path:
                                    short_path = file_path.split('\\')[-1] if '\\' in file_path else file_path.split('/')[-1]
                                    callback('status', f"📄 文件已修改: {short_path}")
                            
                            # 会话状态
                            elif event_type == 'session.status':
                                status = props.get('status', {})
                                status_type = status.get('type', '')
                                if status_type == 'busy':
                                    callback('status', "⏳ 处理中...")
                            
                            elif event_type == 'session.error':
                                error = props.get('error', 'Error')
                                callback('error', error)
                                self.stop_event.set()
                                return
                            
                            elif event_type == 'session.idle':
                                if self.verbose_debug:
                                    self._log_debug("[EVENT] Session空闲，退出监听", "info")
                                # 不立即退出，等待done事件
                                
                        except json.JSONDecodeError:
                            continue
                        except Exception as e:
                            if self.verbose_debug:
                                self._log_debug(f"[EVENT] 处理错误: {e}", "error")
                            continue
                            
            except requests.exceptions.Timeout:
                callback('error', '请求超时')
            except requests.exceptions.ConnectionError:
                callback('error', '连接错误')
            except Exception as e:
                callback('error', str(e))
        
        self.event_thread = threading.Thread(target=listen, daemon=True)
        self.event_thread.start()
    
    def stop_event_listener(self):
        self.stop_event.set()
    
    def abort_session(self, session_id: str = None) -> bool:
        """发送abort请求给服务器停止AI消息生成
        
        根据OpenCode API文档: POST /session/:id/abort
        """
        sid = session_id or self.current_session_id
        if not sid:
            self._log_debug("无法abort: 没有活动的session", "warning")
            return False
        
        try:
            url = f"{self.base_url}/session/{sid}/abort"
            self._log_debug(f"发送abort请求: {url}", "info")
            
            response = requests.post(
                url,
                params={'directory': self.current_project_dir},
                timeout=10
            )
            
            if response.status_code == 200:
                self._log_debug("✅ Abort请求成功", "success")
                return True
            else:
                self._log_debug(f"❌ Abort请求失败: {response.status_code}", "error")
                return False
        except Exception as e:
            self._log_debug(f"❌ Abort请求异常: {e}", "error")
            return False
    
    def test_api(self) -> Dict[str, Any]:
        """测试API并返回详细结果"""
        results = {}
        
        # 测试各个端点
        endpoints = [
            ('/session', 'GET', '会话列表'),
            ('/provider', 'GET', '提供商列表'),
            ('/project/current', 'GET', '当前项目'),
            ('/config', 'GET', '配置信息'),
        ]
        
        for endpoint, method, name in endpoints:
            try:
                response = requests.request(method, f"{self.base_url}{endpoint}", 
                                          params={'directory': self.current_project_dir}, timeout=10)
                results[name] = {
                    'status': response.status_code,
                    'success': response.status_code == 200,
                    'data': response.json() if response.status_code == 200 else response.text[:200]
                }
            except Exception as e:
                results[name] = {
                    'status': 0,
                    'success': False,
                    'data': str(e)
                }
        
        return results


# ==================== 目录管理 ====================

class ProjectManager:
    """项目目录管理"""
    
    def __init__(self, base_dir: Path = None):
        self.base_dir = base_dir or Config.PROJECTS_DIR
        self.current_project: Optional[Path] = None
        if not self.base_dir.exists():
            self.base_dir.mkdir(parents=True, exist_ok=True)
    
    def list_projects(self) -> List[str]:
        if not self.base_dir.exists():
            return []
        return sorted([p.name for p in self.base_dir.iterdir() if p.is_dir() and not p.name.startswith('.')])
    
    def create_project(self, name: str) -> bool:
        if not name or name.startswith('.'):
            return False
        path = self.base_dir / name
        if path.exists():
            return False
        try:
            path.mkdir(parents=True)
            return True
        except:
            return False
    
    def delete_project(self, name: str) -> bool:
        path = self.base_dir / name
        if not path.exists():
            return False
        try:
            shutil.rmtree(path)
            return True
        except:
            return False
    
    def select_project(self, name: str) -> Optional[Path]:
        path = self.base_dir / name
        if path.exists():
            self.current_project = path
            return path
        return None
    
    def get_current_project(self) -> Optional[str]:
        return self.current_project.name if self.current_project else None


# ==================== 界面组件 ====================

class ScrollableFrame(ttk.Frame):
    """可滚动的Frame容器"""
    def __init__(self, container, *args, **kwargs):
        style_bg = kwargs.pop('style_bg', '#F7F9FA')
        super().__init__(container, *args, **kwargs)
        self.canvas = tk.Canvas(self, highlightthickness=0, bg=style_bg)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = ttk.Frame(self.canvas, padding=10)
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        
        self.canvas_frame = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        
        # 绑定鼠标滚轮
        self.scrollable_frame.bind('<Enter>', self._bound_to_mousewheel)
        self.scrollable_frame.bind('<Leave>', self._unbound_to_mousewheel)
        self.canvas.bind('<Configure>', self._on_canvas_configure)

    def _on_canvas_configure(self, event):
        self.canvas.itemconfig(self.canvas_frame, width=event.width)

    def _bound_to_mousewheel(self, event):
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind_all("<Button-4>", self._on_mousewheel)
        self.canvas.bind_all("<Button-5>", self._on_mousewheel)

    def _unbound_to_mousewheel(self, event):
        self.canvas.unbind_all("<MouseWheel>")
        self.canvas.unbind_all("<Button-4>")
        self.canvas.unbind_all("<Button-5>")

    def _on_mousewheel(self, event):
        if event.num == 5 or event.delta < 0:
            self.canvas.yview_scroll(1, "units")
        elif event.num == 4 or event.delta > 0:
            self.canvas.yview_scroll(-1, "units")

class ModernCard(tk.Frame):
    """现代卡片样式 - 带悬停和点击效果"""
    def __init__(self, master, title="", icon="🎮", on_click=None, **kwargs):
        # 使用tk.Frame以便控制背景色
        super().__init__(master, bg="#FFFFFF", padx=2, pady=2, **kwargs)
        self.on_click = on_click
        self.title = title
        self.is_selected = False
        
        # 颜色配置
        self.colors = {
            "normal_bg": "#FFFFFF",
            "hover_bg": "#E3F2FD",
            "selected_bg": "#BBDEFB",
            "border_normal": "#E0E0E0",
            "border_hover": "#2196F3",
            "border_selected": "#1976D2",
        }
        
        # 内部容器（带边框效果）
        self.inner = tk.Frame(self, bg=self.colors["normal_bg"], padx=15, pady=15,
                             highlightbackground=self.colors["border_normal"],
                             highlightthickness=2, highlightcolor=self.colors["border_hover"])
        self.inner.pack(fill=tk.BOTH, expand=True)
        
        # 图标
        self.icon_label = tk.Label(self.inner, text=icon, font=("Segoe UI Emoji", 36), 
                                   bg=self.colors["normal_bg"])
        self.icon_label.pack(pady=(5, 10))
        
        # 标题
        self.title_label = tk.Label(self.inner, text=title, font=("Microsoft YaHei UI", 12, "bold"),
                                    bg=self.colors["normal_bg"], fg="#333333", wraplength=150)
        self.title_label.pack(pady=(0, 10))
        
        # 绑定悬停效果
        self._bind_hover_events(self)
        self._bind_hover_events(self.inner)
        self._bind_hover_events(self.icon_label)
        self._bind_hover_events(self.title_label)
        
        # 绑定点击事件
        if on_click:
            self._bind_click_events(self)
            self._bind_click_events(self.inner)
            self._bind_click_events(self.icon_label)
            self._bind_click_events(self.title_label)
    
    def _bind_hover_events(self, widget):
        """绑定悬停事件"""
        widget.bind("<Enter>", self._on_enter)
        widget.bind("<Leave>", self._on_leave)
    
    def _bind_click_events(self, widget):
        """绑定点击事件"""
        widget.bind("<Button-1>", self._on_click)
    
    def _on_enter(self, event):
        """鼠标进入"""
        if not self.is_selected:
            self._set_style("hover")
        self.config(cursor="hand2")
    
    def _on_leave(self, event):
        """鼠标离开"""
        if not self.is_selected:
            self._set_style("normal")
        self.config(cursor="")
    
    def _on_click(self, event):
        """点击事件"""
        self.select()
        if self.on_click:
            self.on_click()
    
    def select(self):
        """选中卡片"""
        self.is_selected = True
        self._set_style("selected")
    
    def deselect(self):
        """取消选中"""
        self.is_selected = False
        self._set_style("normal")
    
    def _set_style(self, state):
        """设置样式状态"""
        if state == "hover":
            bg = self.colors["hover_bg"]
            border = self.colors["border_hover"]
        elif state == "selected":
            bg = self.colors["selected_bg"]
            border = self.colors["border_selected"]
        else:  # normal
            bg = self.colors["normal_bg"]
            border = self.colors["border_normal"]
        
        self.inner.config(bg=bg, highlightbackground=border)
        self.icon_label.config(bg=bg)
        self.title_label.config(bg=bg)

class ChatBubble(tk.Frame):
    """聊天消息组件 - 极简设计，无任何边框"""
    def __init__(self, master, role="user", content="", **kwargs):
        # 完全透明，无任何边框属性
        super().__init__(master, bg="#FAFBFC", **kwargs)
        self.config(relief="flat", bd=0, borderwidth=0, highlightthickness=0)
        self.role = role
        self.content = content
        
        # 配置不同角色的样式
        styles = {
            "user": {
                "fg": "#2C3E50",
                "avatar_bg": "#4CAF50",
                "avatar_text": "我",
                "align": "right",
            },
            "assistant": {
                "fg": "#2C3E50",
                "avatar_bg": "#7C4DFF",
                "avatar_text": "AI",
                "align": "left",
            },
            "system": {
                "fg": "#1565C0",
                "avatar_bg": "#2196F3",
                "avatar_text": "ℹ",
                "align": "left",
            },
            "thinking": {
                "fg": "#F57C00",
                "avatar_bg": "#FFB300",
                "avatar_text": "💭",
                "align": "left",
            }
        }
        
        style = styles.get(role, styles["assistant"])
        self.fg_color = style["fg"]
        
        # 消息头部（头像 + 角色名 + 时间）在同一行
        header = tk.Frame(self, bg="#FAFBFC")
        header.config(relief="flat", bd=0, borderwidth=0, highlightthickness=0)
        header.pack(fill=tk.X, padx=15, pady=(10, 5))
        
        # 头像
        avatar_size = 26
        avatar_canvas = tk.Canvas(header, width=avatar_size, height=avatar_size,
                                  bg="#FAFBFC", highlightthickness=0, bd=0)
        avatar_canvas.pack(side=tk.LEFT, padx=(0, 8))
        avatar_canvas.create_oval(1, 1, avatar_size-1, avatar_size-1,
                                  fill=style["avatar_bg"], outline="")
        avatar_canvas.create_text(avatar_size//2, avatar_size//2, text=style["avatar_text"],
                                  fill="#FFFFFF", font=("Microsoft YaHei UI", 9, "bold"))
        
        # 角色名
        role_names = {"user": "我", "assistant": "AI助手", "system": "系统", "thinking": "思考中"}
        role_label = tk.Label(header, text=role_names.get(role, "AI"),
                             font=("Microsoft YaHei UI", 10, "bold"),
                             bg="#FAFBFC", fg=self.fg_color)
        role_label.config(relief="flat", bd=0, borderwidth=0, highlightthickness=0)
        role_label.pack(side=tk.LEFT)
        
        # 时间
        time_label = tk.Label(header, text=datetime.now().strftime("%H:%M"),
                             font=("Microsoft YaHei UI", 8),
                             bg="#FAFBFC", fg="#999999")
        time_label.config(relief="flat", bd=0, borderwidth=0, highlightthickness=0)
        time_label.pack(side=tk.LEFT, padx=(8, 0))
        
        # 消息内容 - 直接放置，无任何容器包装
        self.text_widget = tk.Text(
            self,
            wrap=tk.WORD,
            font=("Microsoft YaHei UI", 11),
            bg="#FAFBFC",
            fg=self.fg_color,
            bd=0,
            borderwidth=0,
            highlightthickness=0,
            highlightbackground="#FAFBFC",
            highlightcolor="#FAFBFC",
            insertborderwidth=0,
            selectborderwidth=0,
            cursor="arrow",
            relief="flat",
            padx=15,
            pady=0,
            spacing1=3,
            spacing3=3,
            exportselection=0
        )
        self.text_widget.pack(fill=tk.BOTH, expand=True)
        
        # 强制移除Text组件的所有可能边框
        self.text_widget.config(
            relief="flat",
            bd=0,
            borderwidth=0,
            highlightthickness=0,
            highlightbackground="#FAFBFC",
            highlightcolor="#FAFBFC",
            insertborderwidth=0,
            selectborderwidth=0
        )
        
        # 初始化Markdown渲染器（设置标签）
        self.markdown_renderer = MarkdownRenderer(self.text_widget)
        
        # 插入初始内容
        if content:
            self.text_widget.insert("1.0", content)
        
        # 自适应高度
        self._auto_resize_height()
        self.text_widget.configure(state="disabled")
        
        # 底部分割线（细线）
        separator = tk.Frame(self, bg="#E8E8E8", height=1)
        separator.config(relief="flat", bd=0, borderwidth=0, highlightthickness=0)
        separator.pack(fill=tk.X, padx=20, pady=(10, 0))
        
        self.inner_text = self.text_widget
    
    def _auto_resize_height(self, force_update=False):
        """自动调整文本框高度"""
        if force_update:
            self.text_widget.update_idletasks()
        # 获取实际行数
        line_count = int(self.text_widget.index('end-1c').split('.')[0])
        height = max(min(line_count, 50), 1)
        self.text_widget.configure(height=height)
    
    def update_content_streaming(self, text):
        """流式更新内容（纯文本，用于流式响应）- 优化版本"""
        self.text_widget.config(state="normal")
        
        # 获取当前内容
        current_content = self.text_widget.get("1.0", "end-1c")
        current_len = len(current_content)
        new_len = len(text)
        
        if new_len > current_len:
            # 只追加新内容，而不是删除重写
            new_text = text[current_len:]
            self.text_widget.insert(tk.END, new_text)
        elif new_len < current_len or text != current_content:
            # 内容变短或不匹配时才重写
            self.text_widget.delete("1.0", tk.END)
            self.text_widget.insert("1.0", text)
        
        # 调整高度（不强制更新UI）
        self._auto_resize_height(force_update=False)
        self.text_widget.config(state="disabled")
    
    def render_markdown(self):
        """渲染完整Markdown（响应完成后调用）"""
        content = self.text_widget.get("1.0", "end-1c")
        if not content.strip():
            return
        self.text_widget.config(state="normal")
        self.text_widget.delete("1.0", tk.END)
        # 使用已初始化的renderer
        self.markdown_renderer.render(content)
        # 强制更新高度
        self._auto_resize_height(force_update=True)
        self.text_widget.config(state="disabled")
    
    def update_content(self, new_content):
        """更新气泡内容（向后兼容）"""
        self.update_content_streaming(new_content)


class CollapsibleToolResult(tk.Frame):
    """可折叠的工具调用结果显示组件"""
    
    def __init__(self, master, tool_name="", status="", details="", **kwargs):
        super().__init__(master, bg="#FAFBFC", **kwargs)
        self.config(relief="flat", bd=0, borderwidth=0, highlightthickness=0)
        
        self.tool_name = tool_name
        self.status = status
        self.details = details
        self.is_expanded = False
        
        # 根据状态设置图标和颜色
        if "完成" in status or "成功" in status or "✅" in status:
            status_icon = "✅"
            status_color = "#27AE60"
        elif "失败" in status or "错误" in status or "❌" in status:
            status_icon = "❌"
            status_color = "#E74C3C"
        else:
            status_icon = "🔧"
            status_color = "#3498DB"
        
        # 头部（可点击展开/折叠）
        self.header = tk.Frame(self, bg="#F0F4F8", cursor="hand2")
        self.header.pack(fill=tk.X, padx=15, pady=(5, 0))
        self.header.config(highlightbackground="#E0E0E0", highlightthickness=1)
        
        # 展开/折叠图标
        self.toggle_label = tk.Label(self.header, text="▶", font=("Segoe UI", 9),
                                    bg="#F0F4F8", fg="#666666")
        self.toggle_label.pack(side=tk.LEFT, padx=(8, 4), pady=6)
        
        # 状态图标
        tk.Label(self.header, text=status_icon, font=("Segoe UI Emoji", 10),
                bg="#F0F4F8").pack(side=tk.LEFT, padx=(0, 5), pady=6)
        
        # 工具名称
        tk.Label(self.header, text=tool_name, font=("Microsoft YaHei UI", 10, "bold"),
                bg="#F0F4F8", fg="#333333").pack(side=tk.LEFT, pady=6)
        
        # 状态文字
        tk.Label(self.header, text=f" - {status}", font=("Microsoft YaHei UI", 9),
                bg="#F0F4F8", fg=status_color).pack(side=tk.LEFT, pady=6)
        
        # 详情容器（默认隐藏）
        self.details_frame = tk.Frame(self, bg="#F8F9FA")
        self.details_frame.config(highlightbackground="#E0E0E0", highlightthickness=1)
        
        # 详情文本
        self.details_text = tk.Text(
            self.details_frame,
            wrap=tk.WORD,
            font=("Cascadia Code", 9),
            bg="#F8F9FA",
            fg="#333333",
            bd=0,
            borderwidth=0,
            highlightthickness=0,
            padx=10,
            pady=8,
            height=1,
            cursor="arrow"
        )
        self.details_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        if details:
            self.details_text.insert("1.0", details)
            # 计算行数
            line_count = min(10, max(2, details.count('\n') + 1))
            self.details_text.config(height=line_count)
        
        self.details_text.config(state="disabled")
        
        # 绑定点击事件
        self.header.bind("<Button-1>", self._toggle)
        self.toggle_label.bind("<Button-1>", self._toggle)
        for child in self.header.winfo_children():
            child.bind("<Button-1>", self._toggle)
        
        # 悬停效果
        self.header.bind("<Enter>", lambda e: self.header.config(bg="#E8EEF4"))
        self.header.bind("<Leave>", lambda e: self.header.config(bg="#F0F4F8"))
        for child in self.header.winfo_children():
            child.bind("<Enter>", lambda e: self.header.config(bg="#E8EEF4"))
            child.bind("<Leave>", lambda e: self.header.config(bg="#F0F4F8"))
    
    def _toggle(self, event=None):
        """切换展开/折叠状态"""
        self.is_expanded = not self.is_expanded
        if self.is_expanded:
            self.toggle_label.config(text="▼")
            self.details_frame.pack(fill=tk.X, padx=15, pady=(0, 5))
            # 更新子widget背景色
            for child in self.header.winfo_children():
                try:
                    child.config(bg="#E8EEF4")
                except:
                    pass
        else:
            self.toggle_label.config(text="▶")
            self.details_frame.pack_forget()
            for child in self.header.winfo_children():
                try:
                    child.config(bg="#F0F4F8")
                except:
                    pass
    
    def expand(self):
        """展开详情"""
        if not self.is_expanded:
            self._toggle()
    
    def collapse(self):
        """折叠详情"""
        if self.is_expanded:
            self._toggle()


# ==================== 主界面 ====================

class GameLauncherApp:
    """游戏开发平台启动器"""
    
    def __init__(self):
        self.project_manager = ProjectManager()
        self.api_client = OpenCodeAPIClient()
        self.server_process = None
        self.message_queue = queue.Queue()
        self.md_renderer = None
        self.current_response = ""
        self.whisper_service = None
        self.thinking_animation_id = None
        self.thinking_dots = 0
        self.is_receiving = False
        self.current_status = "🤔 思考中"
        self.tool_results = []  # 存储工具调用结果 [{tool, status, details}, ...]
        
        # 创建窗口
        if HAS_TTKBOOTSTRAP:
            self.root = ttkb.Window(title=f"{Config.EMOJIS['game']} 小小游戏开发者平台", themename=Config.THEME_NAME)
        else:
            self.root = tk.Tk()
            self.root.title(f"{Config.EMOJIS['game']} 小小游戏开发者平台")
        
        self.root.state('zoomed')
        # 初始化响应状态属性
        self.current_response = ""
        self.current_reasoning = ""
        self.actual_response = ""
        self.is_sending = False
        self.is_receiving = False
        self.tool_results = []

        self._setup_styles()
        self._create_ui()
        self._check_queue()
        self._init_app()
        
        # 绑定粘贴事件
        self.root.bind('<Control-v>', self._on_paste)
        
        # 关闭时清理
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        atexit.register(self._cleanup)
    
    def _on_close(self):
        """关闭窗口时的清理"""
        # 先停止所有后台任务
        if hasattr(self, 'api_client'):
            self.api_client.stop_event.set()
        
        self._cleanup()
        try:
            self.root.destroy()
        except:
            pass
        
        # 强制退出，确保所有线程停止
        import os
        os._exit(0)
    
    def _cleanup(self):
        """清理资源"""
        print("=" * 50)
        print("正在清理资源...")
        
        # 停止事件监听器
        if hasattr(self, 'api_client'):
            print("停止事件监听器...")
            self.api_client.stop_event_listener()
        
        # 停止opencode服务器 (8080端口)
        if self.server_process:
            pid = self.server_process.pid
            print(f"正在停止 opencode 服务器 (PID: {pid}, 端口: {Config.OPENCODE_PORT})...")
            try:
                self.server_process.terminate()
                print("已发送 SIGTERM 信号，等待进程退出...")
                self.server_process.wait(timeout=5)
                print(f"✓ opencode 服务器已停止 (PID: {pid})")
            except subprocess.TimeoutExpired:
                print("服务器未响应 SIGTERM，发送 SIGKILL...")
                try:
                    self.server_process.kill()
                    self.server_process.wait(timeout=2)
                    print(f"✓ opencode 服务器已强制终止 (PID: {pid})")
                except Exception as e:
                    print(f"✗ 强制终止失败: {e}")
            except Exception as e:
                print(f"✗ 停止服务器时出错: {e}")
            self.server_process = None
        else:
            print("服务器进程不存在（可能未启动或已停止）")
        
        # 停止Whisper录音
        if self.whisper_service and self.whisper_service.is_recording:
            print("停止Whisper录音...")
            try:
                self.whisper_service.stop_recording()
            except:
                pass
        
        print("清理完成")
        print("=" * 50)
    
    def _setup_styles(self):
        style = ttk.Style()
        
        # 字体配置
        style.configure(".", font=("Microsoft YaHei UI", 10))
        style.configure("Title.TLabel", font=("Microsoft YaHei UI", 24, "bold"), foreground=Config.COLORS["primary"])
        style.configure("Subtitle.TLabel", font=("Microsoft YaHei UI", 14), foreground="#666")
        
        # 侧边栏按钮样式
        style.configure("Nav.TButton", font=("Microsoft YaHei UI", 12), padding=10, anchor="w")
        
        # 卡片样式
        style.configure("Card.TFrame", background="white", relief="flat", borderwidth=0)
        
        # 状态栏
        style.configure("Status.TFrame", background=Config.COLORS["bg_dark"])
        style.configure("Status.TLabel", background=Config.COLORS["bg_dark"], foreground="white")

    def _create_ui(self):
        """创建现代化的UI界面"""
        # 主容器 (左右布局)
        self.main_container = ttk.Frame(self.root)
        self.main_container.pack(fill=tk.BOTH, expand=True)
        
        # 1. 左侧导航栏
        self._create_sidebar()
        
        # 2. 右侧内容区
        self.content_area = ttk.Frame(self.main_container, padding=20)
        self.content_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 页面容器
        self.pages = {}
        
        # 创建各页面
        self._create_project_page()
        self._create_chat_page()
        self._create_settings_page()
        
        # 默认显示项目页
        self._show_page("project")
        
        # 3. 底部状态栏 (悬浮或固定在底部)
        self._create_status_bar()
    
    def _create_sidebar(self):
        """创建侧边导航栏"""
        sidebar = ttk.Frame(self.main_container, width=250, padding=10)
        sidebar.pack(side=tk.LEFT, fill=tk.Y)
        
        # Logo区域
        logo_frame = ttk.Frame(sidebar)
        logo_frame.pack(fill=tk.X, pady=(20, 40))
        ttk.Label(logo_frame, text=Config.EMOJIS['game'], font=("Segoe UI Emoji", 48)).pack()
        ttk.Label(logo_frame, text="小小游戏\n开发者", font=("Microsoft YaHei UI", 16, "bold"), justify="center").pack(pady=10)
        
        # 导航按钮
        nav_frame = ttk.Frame(sidebar)
        nav_frame.pack(fill=tk.X, expand=True, anchor="n")
        
        def create_nav_btn(text, icon, page_name, style="secondary-outline"):
            btn = ttkb.Button(nav_frame, text=f" {icon}  {text}", bootstyle=style, 
                            command=lambda: self._show_page(page_name), width=20)
            btn.pack(pady=5, ipady=5)
            return btn
            
        if HAS_TTKBOOTSTRAP:
            create_nav_btn("我的项目", Config.EMOJIS['folder'], "project", "primary")
            create_nav_btn("AI 助手", Config.EMOJIS['robot'], "chat", "info")
            create_nav_btn("设置", Config.EMOJIS['settings'], "settings", "secondary")
        else:
            ttk.Button(nav_frame, text="我的项目", command=lambda: self._show_page("project")).pack(fill=tk.X, pady=5)
            ttk.Button(nav_frame, text="AI 助手", command=lambda: self._show_page("chat")).pack(fill=tk.X, pady=5)
            ttk.Button(nav_frame, text="设置", command=lambda: self._show_page("settings")).pack(fill=tk.X, pady=5)
            
        # 底部信息
        ttk.Label(sidebar, text="v1.0.0", font=("Microsoft YaHei UI", 8), foreground="#999").pack(side=tk.BOTTOM)

    def _show_page(self, page_name):
        """切换页面"""
        for name, frame in self.pages.items():
            if name == page_name:
                frame.pack(fill=tk.BOTH, expand=True)
            else:
                frame.pack_forget()
        
        # 切换到聊天页面时，刷新状态
        if page_name == "chat":
            self._refresh_chat_status()

            # 如果有当前项目但没有选择会话，自动切换到该项目的最新会话
            current_project = self.project_manager.get_current_project()
            if current_project and not self.api_client.current_session_id:
                self._refresh_project_sessions()

    def _create_project_page(self):
        page = ttk.Frame(self.content_area)
        self.pages["project"] = page
        
        # 标题栏
        header = ttk.Frame(page)
        header.pack(fill=tk.X, pady=(0, 20))
        ttk.Label(header, text="我的游戏项目", style="Title.TLabel").pack(side=tk.LEFT)
        
        if HAS_TTKBOOTSTRAP:
            ttkb.Button(header, text=f"{Config.EMOJIS['new']} 新建项目", bootstyle="success", 
                       command=self._create_project).pack(side=tk.RIGHT)
            ttkb.Button(header, text=f"{Config.EMOJIS['refresh']} 刷新", bootstyle="info-outline", 
                       command=self._refresh_projects).pack(side=tk.RIGHT, padx=10)
        else:
            ttk.Button(header, text=f"{Config.EMOJIS['new']} 新建项目", 
                      command=self._create_project).pack(side=tk.RIGHT)
            ttk.Button(header, text=f"{Config.EMOJIS['refresh']} 刷新", 
                      command=self._refresh_projects).pack(side=tk.RIGHT, padx=10)
        
        # 项目列表 (使用ScrollableFrame)
        self.project_scroll = ScrollableFrame(page, style_bg="#F7F9FA")
        self.project_scroll.pack(fill=tk.BOTH, expand=True)
        
        self.project_container = self.project_scroll.scrollable_frame
        
        # 底部固定操作栏
        self.project_action_bar = ttk.Frame(page)
        self.project_action_bar.pack(fill=tk.X, pady=10)
        
        # 操作栏内部容器 - 居中显示
        action_inner = ttk.Frame(self.project_action_bar)
        action_inner.pack(expand=True)
        
        # 选中项目的名称标签
        self.selected_project_label = ttk.Label(action_inner, text="请选择一个项目", 
                                                font=("Microsoft YaHei UI", 11, "bold"))
        self.selected_project_label.pack(side=tk.LEFT, padx=(0, 20))
        
        # 操作按钮容器
        btn_container = ttk.Frame(action_inner)
        btn_container.pack(side=tk.LEFT)
        
        if HAS_TTKBOOTSTRAP:
            self.project_open_btn = ttkb.Button(btn_container, text="🚀 打开项目", 
                                               bootstyle="success", state="disabled",
                                               command=lambda: self._select_project(self._selected_project_name))
            self.project_open_btn.pack(side=tk.LEFT, padx=5)
            
            self.project_folder_btn = ttkb.Button(btn_container, text="📂 打开文件夹", 
                                                 bootstyle="info", state="disabled",
                                                 command=lambda: self._open_project_folder(self._selected_project_name))
            self.project_folder_btn.pack(side=tk.LEFT, padx=5)
            
            self.project_delete_btn = ttkb.Button(btn_container, text="🗑️ 删除", 
                                                 bootstyle="danger", state="disabled",
                                                 command=lambda: self._delete_project_by_name(self._selected_project_name))
            self.project_delete_btn.pack(side=tk.LEFT, padx=5)
        else:
            self.project_open_btn = ttk.Button(btn_container, text="打开项目", state="disabled",
                                              command=lambda: self._select_project(self._selected_project_name))
            self.project_open_btn.pack(side=tk.LEFT, padx=5)
            
            self.project_folder_btn = ttk.Button(btn_container, text="打开文件夹", state="disabled",
                                                command=lambda: self._open_project_folder(self._selected_project_name))
            self.project_folder_btn.pack(side=tk.LEFT, padx=5)
            
            self.project_delete_btn = ttk.Button(btn_container, text="删除", state="disabled",
                                                command=lambda: self._delete_project_by_name(self._selected_project_name))
            self.project_delete_btn.pack(side=tk.LEFT, padx=5)
        
        # 当前选中的项目名称
        self._selected_project_name = ""
        
        # 初始化列表
        self._refresh_projects()

    def _get_project_icon(self, project_name: str, index: int) -> str:
        """根据项目名称获取唯一图标"""
        # 使用项目名称的hash值来确定图标，确保同一项目总是显示相同图标
        hash_val = sum(ord(c) for c in project_name)
        icon_index = (hash_val + index) % len(Config.PROJECT_ICONS)
        return Config.PROJECT_ICONS[icon_index]
    
    def _refresh_projects(self):
        """刷新项目卡片列表"""
        # 清空现有卡片
        for widget in self.project_container.winfo_children():
            widget.destroy()
        
        # 保存卡片引用用于选中状态管理
        self.project_cards = {}
        
        # 重置选中状态
        self._selected_project_name = ""
        self._update_project_action_bar()
            
        projects = self.project_manager.list_projects()
        
        if not projects:
            empty_frame = ttk.Frame(self.project_container)
            empty_frame.pack(fill=tk.BOTH, expand=True, pady=50)
            ttk.Label(empty_frame, text="还没有项目哦，快去创建一个吧！✨", font=("Microsoft YaHei UI", 14), foreground="#999").pack()
            return

        # 网格布局
        row = 0
        col = 0
        max_cols = 3
        
        for idx, p in enumerate(projects):
            # 为每个项目分配不同的图标
            icon = self._get_project_icon(p, idx)
            card = ModernCard(self.project_container, title=p, icon=icon, 
                            on_click=lambda name=p: self._on_project_card_click(name))
            card.grid(row=row, column=col, padx=15, pady=15, sticky="nsew")
            
            # 双击快速打开项目
            def bind_double_click(card_widget, name):
                card_widget.bind("<Double-Button-1>", lambda e: self._select_project(name))
                card_widget.inner.bind("<Double-Button-1>", lambda e: self._select_project(name))
                card_widget.icon_label.bind("<Double-Button-1>", lambda e: self._select_project(name))
                card_widget.title_label.bind("<Double-Button-1>", lambda e: self._select_project(name))
            bind_double_click(card, p)
            
            # 保存卡片引用
            self.project_cards[p] = card
            
            col += 1
            if col >= max_cols:
                col = 0
                row += 1
    
    def _on_project_card_click(self, name):
        """点击项目卡片 - 选中项目并更新操作栏"""
        # 更新卡片选中状态
        for card_name, card in self.project_cards.items():
            if card_name == name:
                card.select()
            else:
                card.deselect()
        
        # 更新选中的项目名称
        self._selected_project_name = name
        self._update_project_action_bar()
    
    def _update_project_action_bar(self):
        """更新项目操作栏状态"""
        if self._selected_project_name:
            self.selected_project_label.config(text=f"📁 {self._selected_project_name}")
            self.project_open_btn.config(state="normal")
            self.project_folder_btn.config(state="normal")
            self.project_delete_btn.config(state="normal")
        else:
            self.selected_project_label.config(text="请选择一个项目")
            self.project_open_btn.config(state="disabled")
            self.project_folder_btn.config(state="disabled")
            self.project_delete_btn.config(state="disabled")
    
    def _open_project_folder(self, name):
        """打开项目文件夹"""
        project_path = Config.PROJECTS_DIR / name
        if project_path.exists():
            if platform.system() == "Windows":
                os.startfile(str(project_path))
            elif platform.system() == "Darwin":
                subprocess.run(["open", str(project_path)])
            else:
                subprocess.run(["xdg-open", str(project_path)])

    def _select_project(self, name):
        """选择项目并跳转到AI助手"""
        # 取消其他卡片的选中状态
        if hasattr(self, 'project_cards'):
            for card_name, card in self.project_cards.items():
                if card_name == name:
                    card.select()
                else:
                    card.deselect()
        
        path = self.project_manager.select_project(name)
        if path:
            self.api_client.current_project_dir = str(path)
            
            # 清空当前session，因为切换了项目
            self.api_client.current_session_id = ""
            
            # 清空聊天界面
            self._clear_chat()
            
            self._show_page("chat")
            
            # 更新顶部信息
            self.project_info.config(text=f"📁 {name}")
            
            # 添加系统欢迎消息
            self._add_chat("system", f"🚀 已选择项目: {name}\n正在加载会话历史...")
            
            # 从API获取会话列表并加载历史（这会自动选中第一个session并加载历史）
            self._refresh_project_sessions()

    def _delete_project_by_name(self, name):
        if messagebox.askyesno("确认", f"删除项目 '{name}'?"):
            self.project_manager.delete_project(name)
            self._refresh_projects()
    
    def _refresh_project_sessions(self):
        """切换项目后刷新会话列表并加载第一个会话的历史"""
        def fetch():
            # 检查API连接
            api_connected = PlatformUtils.is_server_running()
            if not api_connected:
                self.root.after(0, lambda: self._add_chat("system", "❌ API未连接，无法加载会话历史"))
                return
            
            # 获取该项目的会话列表
            sessions = self.api_client.list_sessions()
            
            # 获取models
            models = self.api_client.get_models()
            
            # 获取agents
            agents = self.api_client.get_agents()
            
            self.root.after(0, lambda: self._on_project_sessions_loaded(sessions, models, agents))
        
        threading.Thread(target=fetch, daemon=True).start()
    
    def _on_project_sessions_loaded(self, sessions: list, models: list, agents: list):
        """项目会话加载完成后的处理"""
        # 更新API状态
        self.api_status_label.config(text="🟢 API已连接", foreground="green")
        
        # 更新model下拉框
        if models:
            items = [f"{m.get('provider_name', '')}/{m.get('name', '')}" for m in models]
            self.model_combo['values'] = items
            if items:
                # 尝试恢复上次使用的模型
                last_model = self.api_client.get_last_used_model()
                selected_idx = 0
                if last_model:
                    last_provider = last_model.get('provider_id', '')
                    last_model_id = last_model.get('model_id', '')
                    for i, m in enumerate(models):
                        if m.get('provider_id') == last_provider and m.get('id') == last_model_id:
                            selected_idx = i
                            break
                self.model_combo.current(selected_idx)
                self._on_model_change(None)
        
        # 更新agent下拉框，默认选择"build"
        if agents:
            items = [a.get('name', a.get('id', '未知')) for a in agents]
            self.agent_combo['values'] = items
            if items:
                # 默认选择"build" agent
                build_idx = 0
                for i, a in enumerate(agents):
                    if a.get('name', '').lower() == 'build' or a.get('id', '').lower() == 'build':
                        build_idx = i
                        break
                self.agent_combo.current(build_idx)
                self._on_agent_change(None)
        else:
            self.agent_combo['values'] = ['默认']
            self.agent_combo.current(0)
        
        # 更新session下拉框 - 按时间排序，最新的在前面
        if sessions:
            # 按更新时间排序（假设有updatedAt或createdAt字段），最新的在前
            sorted_sessions = sorted(sessions, 
                key=lambda s: s.get('updatedAt', s.get('createdAt', s.get('id', ''))), 
                reverse=True)
            
            items = [f"{s.get('title', s.get('slug', '未命名'))[:15]}" for s in sorted_sessions]
            self.session_combo['values'] = items
            self.session_combo.current(0)
            
            # 更新api_client的sessions为排序后的列表
            self.api_client.sessions = sorted_sessions
            
            # 选中第一个session（最新的）
            first_session = sorted_sessions[0]
            self.api_client.current_session_id = first_session.get('id', '')
            title = first_session.get('title', first_session.get('slug', ''))[:20]
            self.session_info_label.config(text=f"📝 会话: {title}")
            
            # 加载该session的历史消息
            self._load_session_history(first_session.get('id', ''))
        else:
            # 没有会话，清空下拉框
            self.session_combo['values'] = []
            self.session_var.set("")
            self.session_info_label.config(text="📝 会话: 无")
            self._clear_chat()
            self._add_chat("system", "📝 当前项目没有会话历史，开始新的对话吧！")
    
    def _load_session_history(self, session_id: str):
        """加载指定会话的历史消息"""
        def fetch():
            messages = self.api_client.get_session_messages(session_id)
            self.root.after(0, lambda: self._display_session_history(messages))
        
        threading.Thread(target=fetch, daemon=True).start()
    
    def _display_session_history(self, messages: list):
        """显示会话历史消息"""
        # 清空当前聊天
        self._clear_chat()
        
        if not messages:
            self._add_chat("system", "📝 该会话暂无历史消息，开始新的对话吧！")
            return
        
        # 显示历史消息
        for msg in messages:
            info = msg.get('info', {})
            role = info.get('role', 'user')
            
            # 获取消息内容
            parts = msg.get('parts', [])
            content_parts = []
            
            for part in parts:
                if isinstance(part, dict):
                    part_type = part.get('type', '')
                    if part_type == 'text':
                        content_parts.append(part.get('text', ''))
                    elif part_type == 'file':
                        filename = part.get('filename', '文件')
                        content_parts.append(f"[📎 {filename}]")
                elif isinstance(part, str):
                    content_parts.append(part)
            
            content = '\n'.join(content_parts) if content_parts else ''
            
            if content and role in ['user', 'assistant']:
                bubble = ChatBubble(self.chat_container, role=role, content=content)
                bubble.pack(fill=tk.X, pady=5, padx=10)
                self.chat_bubbles.append(bubble)
                
                # 如果是assistant消息，渲染Markdown
                if role == 'assistant':
                    bubble.render_markdown()
        
        # 添加分隔消息
        self._add_chat("system", f"📜 已加载 {len([m for m in messages if m.get('info', {}).get('role') in ['user', 'assistant']])} 条历史消息")
        
        # 滚动到底部
        self.chat_area.canvas.update_idletasks()
        self.chat_area.canvas.yview_moveto(1.0)
    
    def _refresh_chat_status(self):
        """从API获取并更新聊天界面状态信息"""
        def fetch_status():
            # 检查API连接
            api_connected = PlatformUtils.is_server_running()
            
            if api_connected:
                # API已连接，获取详细信息
                # 获取当前项目信息
                project_info = None
                try:
                    result = self.api_client._request('GET', '/project/current')
                    if result:
                        project_info = result
                except:
                    pass
                
                # 获取sessions
                sessions = self.api_client.list_sessions()
                
                # 获取models
                models = self.api_client.get_models()
                
                # 获取agents
                agents = self.api_client.get_agents()
                
                # 更新UI
                self.root.after(0, lambda: self._update_chat_status_ui(api_connected, project_info, sessions, models, agents))
            else:
                # API未连接，更新UI显示未连接状态
                self.root.after(0, lambda: self._update_chat_status_ui(False, None, [], [], []))
                
                # 5秒后重试
                self.root.after(5000, self._refresh_chat_status)
        
        threading.Thread(target=fetch_status, daemon=True).start()
    
    def _update_chat_status_ui(self, api_connected: bool, project_info: dict, sessions: list, models: list, agents: list = None):
        """更新聊天界面状态UI"""
        # 更新API状态
        if api_connected:
            self.api_status_label.config(text="🟢 API已连接", foreground="green")
        else:
            self.api_status_label.config(text="🔴 API未连接 (5秒后重试...)", foreground="orange")
        
        # 更新项目信息
        current_project = self.project_manager.get_current_project()
        if current_project:
            self.project_info.config(text=f"📁 {current_project}")
        else:
            self.project_info.config(text="📁 未选择项目")
        
        # 更新agent下拉框，默认选择"build"
        if agents:
            items = [a.get('name', a.get('id', '未知')) for a in agents]
            self.agent_combo['values'] = items
            if items and not self.agent_var.get():
                # 默认选择"build" agent
                build_idx = 0
                for i, a in enumerate(agents):
                    if a.get('name', '').lower() == 'build' or a.get('id', '').lower() == 'build':
                        build_idx = i
                        break
                self.agent_combo.current(build_idx)
                self._on_agent_change(None)
        else:
            self.agent_combo['values'] = ['默认']
            if not self.agent_var.get():
                self.agent_combo.current(0)
        
        # 更新session下拉框 - 按时间排序，最新的在前面
        if sessions:
            sorted_sessions = sorted(sessions, 
                key=lambda s: s.get('updatedAt', s.get('createdAt', s.get('id', ''))), 
                reverse=True)
            
            items = [f"{s.get('title', s.get('slug', '未命名'))[:15]}" for s in sorted_sessions]
            self.session_combo['values'] = items
            
            # 更新api_client的sessions为排序后的列表
            self.api_client.sessions = sorted_sessions
            
            if items and not self.session_var.get():
                # 如果有当前项目，检查是否有项目相关的会话
                current_project = self.project_manager.get_current_project()
                if current_project:
                    # 让项目会话刷新逻辑处理会话选择
                    pass
                else:
                    # 没有当前项目时才自动选择第一个会话
                    self.session_combo.current(0)
                    self._on_session_change(None)
        
        # 更新当前session信息
        if self.api_client.current_session_id:
            # 找到当前session的信息
            for s in self.api_client.sessions:
                if s.get('id') == self.api_client.current_session_id:
                    title = s.get('title', s.get('slug', ''))[:20]
                    self.session_info_label.config(text=f"📝 会话: {title}")
                    break
        else:
            self.session_info_label.config(text="📝 会话: 无")
        
        # 更新model下拉框
        if models:
            items = [f"{m.get('provider_name', '')}/{m.get('name', '')}" for m in models]
            self.model_combo['values'] = items
            if items and not self.model_var.get():
                # 尝试恢复上次使用的模型
                last_model = self.api_client.get_last_used_model()
                selected_idx = 0
                if last_model:
                    last_provider = last_model.get('provider_id', '')
                    last_model_id = last_model.get('model_id', '')
                    for i, m in enumerate(models):
                        if m.get('provider_id') == last_provider and m.get('id') == last_model_id:
                            selected_idx = i
                            break
                self.model_combo.current(selected_idx)
                self._on_model_change(None)

    def _create_chat_page(self):
        page = ttk.Frame(self.content_area)
        self.pages["chat"] = page
        
        # 顶部信息栏 - 简化为一行
        info_bar = ttk.Frame(page, padding=(0, 0, 0, 5))
        info_bar.pack(fill=tk.X)
        
        # 项目信息
        self.project_info = ttk.Label(info_bar, text="📁 未选择项目", font=("Microsoft YaHei UI", 12, "bold"))
        self.project_info.pack(side=tk.LEFT)
        
        # API连接状态
        self.api_status_label = ttk.Label(info_bar, text="🔴 API未连接", font=("Microsoft YaHei UI", 10))
        self.api_status_label.pack(side=tk.RIGHT, padx=10)
        
        # 当前session信息
        self.session_info_label = ttk.Label(info_bar, text="📝 会话: 无", font=("Microsoft YaHei UI", 10), foreground="#666")
        self.session_info_label.pack(side=tk.RIGHT, padx=10)
        
        # 聊天区域 (ScrollableFrame)
        self.chat_area = ScrollableFrame(page, style_bg="#FAFBFC")
        self.chat_area.pack(fill=tk.BOTH, expand=True, pady=5)
        self.chat_container = self.chat_area.scrollable_frame
        
        # 底部输入区 - 重新设计
        input_area = ttk.Frame(page, padding=10)
        input_area.pack(fill=tk.X)
        
        # 工具栏 - 包含新会话、会话选择、Agent、Model
        tools = ttk.Frame(input_area)
        tools.pack(fill=tk.X, pady=(0, 8))
        
        # 左侧工具按钮
        left_tools = ttk.Frame(tools)
        left_tools.pack(side=tk.LEFT)
        
        if HAS_TTKBOOTSTRAP:
            # 圆角按钮样式
            ttkb.Button(left_tools, text="✨ 新会话", bootstyle="success-outline",
                       command=self._create_session, padding=(10, 5)).pack(side=tk.LEFT, padx=(0, 5))
            self.voice_btn = ttkb.Button(left_tools, text="🎤", bootstyle="warning-outline",
                       command=self._toggle_voice, width=3, padding=(5, 5))
            self.voice_btn.pack(side=tk.LEFT, padx=2)
            ttkb.Button(left_tools, text="📎", bootstyle="secondary-outline",
                       command=self._attach_file, width=3, padding=(5, 5)).pack(side=tk.LEFT, padx=2)
        else:
            ttk.Button(left_tools, text="✨ 新会话", command=self._create_session).pack(side=tk.LEFT, padx=(0, 5))
            self.voice_btn = ttk.Button(left_tools, text="🎤", command=self._toggle_voice, width=3)
            self.voice_btn.pack(side=tk.LEFT, padx=2)
            ttk.Button(left_tools, text="📎", command=self._attach_file, width=3).pack(side=tk.LEFT, padx=2)
        
        self.file_label = ttk.Label(left_tools, text="", font=("Microsoft YaHei UI", 9))
        self.file_label.pack(side=tk.LEFT, padx=5)
        
        # 右侧选择器：会话、Agent、Model
        right_tools = ttk.Frame(tools)
        right_tools.pack(side=tk.RIGHT)
        
        # Model选择
        model_frame = ttk.Frame(right_tools)
        model_frame.pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Label(model_frame, text="🧠", font=("Segoe UI Emoji", 10)).pack(side=tk.LEFT)
        self.model_var = tk.StringVar()
        self.model_combo = ttk.Combobox(model_frame, textvariable=self.model_var, width=36, state="readonly")
        self.model_combo.pack(side=tk.LEFT, padx=2)
        self.model_combo.bind('<<ComboboxSelected>>', self._on_model_change)
        
        # Agent选择
        agent_frame = ttk.Frame(right_tools)
        agent_frame.pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Label(agent_frame, text="🤖", font=("Segoe UI Emoji", 10)).pack(side=tk.LEFT)
        self.agent_var = tk.StringVar()
        self.agent_combo = ttk.Combobox(agent_frame, textvariable=self.agent_var, width=12, state="readonly")
        self.agent_combo.pack(side=tk.LEFT, padx=2)
        self.agent_combo.bind('<<ComboboxSelected>>', self._on_agent_change)
        
        # 会话选择
        session_frame = ttk.Frame(right_tools)
        session_frame.pack(side=tk.RIGHT, padx=(0, 0))
        ttk.Label(session_frame, text="📝", font=("Segoe UI Emoji", 10)).pack(side=tk.LEFT)
        self.session_var = tk.StringVar()
        self.session_combo = ttk.Combobox(session_frame, textvariable=self.session_var, width=15, state="readonly")
        self.session_combo.pack(side=tk.LEFT, padx=2)
        self.session_combo.bind('<<ComboboxSelected>>', self._on_session_change)
        
        # 输入框区域 - 使用Text实现自动高度
        input_container = ttk.Frame(input_area)
        input_container.pack(fill=tk.X, pady=(0, 0))
        
        # 多行输入框
        self.chat_input = tk.Text(
            input_container, 
            font=("Microsoft YaHei UI", 11),
            height=1,
            wrap=tk.WORD,
            bd=1,
            relief="solid",
            padx=10,
            pady=8,
            bg="#FFFFFF",
            fg="#333333"
        )
        self.chat_input.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        self.chat_input.bind('<Return>', self._on_input_enter)
        self.chat_input.bind('<Shift-Return>', self._on_input_newline)
        self.chat_input.bind('<KeyRelease>', self._auto_resize_input)
        
        # 发送/停止按钮 - 圆角样式
        self.is_sending = False  # 标记是否正在发送
        if HAS_TTKBOOTSTRAP:
            self.send_btn = ttkb.Button(input_container, text="🚀 发送", bootstyle="success", 
                                       command=self._toggle_send_stop, padding=(15, 8))
        else:
            self.send_btn = ttk.Button(input_container, text="🚀 发送", command=self._toggle_send_stop)
        self.send_btn.pack(side=tk.RIGHT)
        
        # 思考中指示器 - 三个点动画（在输入框下方）
        self.thinking_indicator = ttk.Label(input_area, text="", font=("Microsoft YaHei UI", 12), foreground="#888888")
        self.thinking_dots = 0
        self.thinking_animation_id = None
        
        # 初始化
        self.chat_bubbles = []
        self._add_chat("system", "🤖 你好！我是AI游戏开发助手！\n💡 提示：可以粘贴图片(Ctrl+V)、上传文件、或语音输入")
    
    def _create_settings_page(self):
        frame = ttk.Frame(self.content_area)
        self.pages["settings"] = frame
        
        # 标题
        ttk.Label(frame, text="设置", style="Title.TLabel").pack(anchor="w", pady=(0, 15))
        
        # 左右布局
        main_container = ttk.Frame(frame)
        main_container.pack(fill=tk.BOTH, expand=True)
        
        # 左侧：设置选项
        left_panel = ttk.Frame(main_container)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        # 项目目录设置
        dir_frame = ttk.LabelFrame(left_panel, text="📁 项目目录", padding=10)
        dir_frame.pack(fill=tk.X, pady=(0, 10))
        
        dir_row = ttk.Frame(dir_frame)
        dir_row.pack(fill=tk.X)
        self.dir_entry = ttk.Entry(dir_row, font=("Microsoft YaHei UI", 10))
        self.dir_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        self.dir_entry.insert(0, str(Config.PROJECTS_DIR))
        if HAS_TTKBOOTSTRAP:
            ttkb.Button(dir_row, text="保存", bootstyle="primary-outline", 
                       command=self._save_settings, padding=(10, 5)).pack(side=tk.LEFT)
        else:
            ttk.Button(dir_row, text="保存", command=self._save_settings).pack(side=tk.LEFT)
        
        # OpenCode Server
        server_frame = ttk.LabelFrame(left_panel, text="🖥️ OpenCode Server", padding=10)
        server_frame.pack(fill=tk.X, pady=(0, 10))
        
        server_row = ttk.Frame(server_frame)
        server_row.pack(fill=tk.X)
        self.server_page_status = ttk.Label(server_row, text="状态: 未知", font=("Microsoft YaHei UI", 10))
        self.server_page_status.pack(side=tk.LEFT, padx=(0, 15))
        if HAS_TTKBOOTSTRAP:
            self.server_start_btn = ttkb.Button(server_row, text="启动", bootstyle="success-outline", 
                                               command=self._start_server, padding=(10, 5))
            self.server_start_btn.pack(side=tk.LEFT, padx=3)
            self.server_stop_btn = ttkb.Button(server_row, text="停止", bootstyle="danger-outline", 
                                              command=self._stop_server, padding=(10, 5))
            self.server_stop_btn.pack(side=tk.LEFT, padx=3)
        else:
            self.server_start_btn = ttk.Button(server_row, text="启动", command=self._start_server)
            self.server_start_btn.pack(side=tk.LEFT, padx=3)
            self.server_stop_btn = ttk.Button(server_row, text="停止", command=self._stop_server)
            self.server_stop_btn.pack(side=tk.LEFT, padx=3)
        
        # Whisper 语音
        whisper_frame = ttk.LabelFrame(left_panel, text="🎤 Whisper 语音", padding=10)
        whisper_frame.pack(fill=tk.X, pady=(0, 10))
        
        whisper_row = ttk.Frame(whisper_frame)
        whisper_row.pack(fill=tk.X)
        self.whisper_status = ttk.Label(whisper_row, text="状态: 未初始化", font=("Microsoft YaHei UI", 10))
        self.whisper_status.pack(side=tk.LEFT, padx=(0, 15))
        if HAS_TTKBOOTSTRAP:
            self.whisper_init_btn = ttkb.Button(whisper_row, text="初始化", bootstyle="info-outline", 
                                               command=self._init_whisper, padding=(10, 5))
        else:
            self.whisper_init_btn = ttk.Button(whisper_row, text="初始化", command=self._init_whisper)
        self.whisper_init_btn.pack(side=tk.LEFT, padx=3)
        
        whisper_info = ttk.Label(whisper_row, text=f"模型: {Config.WHISPER_MODEL} | 设备: {Config.WHISPER_DEVICE.upper()}", 
                                font=("Microsoft YaHei UI", 9), foreground="#666")
        whisper_info.pack(side=tk.RIGHT)
        
        # 调试选项
        debug_frame = ttk.LabelFrame(left_panel, text="🔧 调试选项", padding=10)
        debug_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 第一行调试选项
        debug_row1 = ttk.Frame(debug_frame)
        debug_row1.pack(fill=tk.X, pady=3)
        
        self.api_debug_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(debug_row1, text="📝 API调试日志", variable=self.api_debug_var, 
                       command=self._toggle_api_debug).pack(side=tk.LEFT, padx=5)
        
        self.verbose_debug_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(debug_row1, text="🔍 详细调试(Request/Response)", variable=self.verbose_debug_var,
                       command=self._toggle_verbose_debug).pack(side=tk.LEFT, padx=5)
        
        # 第二行调试选项
        debug_row2 = ttk.Frame(debug_frame)
        debug_row2.pack(fill=tk.X, pady=3)
        
        self.show_thinking_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(debug_row2, text="💭 显示AI思考过程", variable=self.show_thinking_var).pack(side=tk.LEFT, padx=5)
        
        self.show_raw_response_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(debug_row2, text="📋 在聊天中显示原始响应", variable=self.show_raw_response_var).pack(side=tk.LEFT, padx=5)
        
        # 第三行调试选项
        debug_row3 = ttk.Frame(debug_frame)
        debug_row3.pack(fill=tk.X, pady=3)
        
        self.show_message_details_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(debug_row3, text="📊 显示消息详情(Token/时间)", variable=self.show_message_details_var).pack(side=tk.LEFT, padx=5)
        
        # API测试
        api_frame = ttk.LabelFrame(left_panel, text="🧪 API测试", padding=10)
        api_frame.pack(fill=tk.X, pady=(0, 10))
        
        api_btn_row = ttk.Frame(api_frame)
        api_btn_row.pack(fill=tk.X)
        if HAS_TTKBOOTSTRAP:
            ttkb.Button(api_btn_row, text="🧪 测试API", bootstyle="info-outline", 
                       command=self._test_api, padding=(10, 5)).pack(side=tk.LEFT)
        else:
            ttk.Button(api_btn_row, text="🧪 测试API", command=self._test_api).pack(side=tk.LEFT)
        
        # API测试结果
        self.api_test_result = scrolledtext.ScrolledText(api_frame, font=("Consolas", 9), height=6, bg="#F8F9FA")
        self.api_test_result.pack(fill=tk.X, pady=(8, 0))
        
        # 右侧：日志区域
        right_panel = ttk.Frame(main_container, width=400)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        right_panel.pack_propagate(False)
        
        # 日志标签页
        log_notebook = ttk.Notebook(right_panel)
        log_notebook.pack(fill=tk.BOTH, expand=True)
        
        # 服务器日志
        server_log_frame = ttk.Frame(log_notebook, padding=5)
        log_notebook.add(server_log_frame, text="📋 服务器")
        
        self.server_log = scrolledtext.ScrolledText(server_log_frame, font=("Consolas", 9), bg="#1E1E1E", fg="#D4D4D4")
        self.server_log.pack(fill=tk.BOTH, expand=True)
        self.server_log.tag_configure("info", foreground="#4EC9B0")
        self.server_log.tag_configure("error", foreground="#F14C4C")
        self.server_log.tag_configure("success", foreground="#89D185")
        self.server_log.tag_configure("warning", foreground="#CCA700")
        
        # API日志
        api_log_frame = ttk.Frame(log_notebook, padding=5)
        log_notebook.add(api_log_frame, text="🔍 API")
        
        self.api_log = scrolledtext.ScrolledText(api_log_frame, font=("Consolas", 9), bg="#1E1E1E", fg="#D4D4D4")
        self.api_log.pack(fill=tk.BOTH, expand=True)
        self.api_log.tag_configure("info", foreground="#4EC9B0")
        self.api_log.tag_configure("error", foreground="#F14C4C")
        self.api_log.tag_configure("success", foreground="#89D185")
        
        # Whisper日志
        whisper_log_frame = ttk.Frame(log_notebook, padding=5)
        log_notebook.add(whisper_log_frame, text="🎤 Whisper")
        
        self.whisper_log = scrolledtext.ScrolledText(whisper_log_frame, font=("Consolas", 9), bg="#1E1E1E", fg="#D4D4D4")
        self.whisper_log.pack(fill=tk.BOTH, expand=True)
        self.whisper_log.tag_configure("info", foreground="#4EC9B0")
        self.whisper_log.tag_configure("error", foreground="#F14C4C")
        self.whisper_log.tag_configure("success", foreground="#89D185")
        self.whisper_log.tag_configure("warning", foreground="#CCA700")

    def _create_status_bar(self):
        status = ttk.Frame(self.content_area, style="Status.TFrame", padding=5)
        status.pack(side=tk.BOTTOM, fill=tk.X)
        self.status_label = ttk.Label(status, text="😊 准备就绪！", style="Status.TLabel")
        self.status_label.pack(side=tk.LEFT)
    
    def _update_status_display(self, status: str):
        """更新状态显示（工具调用等）"""
        self.status_label.config(text=status)
    
    def _init_app(self):
        self._refresh_projects()
        self._check_and_start_server()
        # 默认初始化Whisper
        self.root.after(2000, self._init_whisper)
    
    def _check_queue(self):
        """处理消息队列 - 一次性处理所有待处理消息，然后更新一次UI"""
        has_updates = False
        status_msg = None
        thinking_text = ""
        
        try:
            # 处理队列中所有消息
            processed_count = 0
            while True:
                msg = self.message_queue.get_nowait()
                t = msg.get("type")
                c = msg.get("content", "")
                processed_count += 1
                
                if t == "chunk":
                    self.actual_response += c
                    has_updates = True
                elif t == "status":
                    # 状态消息（工具调用等）- 记录并更新显示
                    status_msg = c
                    self._update_status_display(status_msg)
                elif t == "tool_result":
                    # 工具调用完成结果 - 立即在聊天中显示可折叠组件
                    tool_data = msg.get("data", {})
                    self.root.after(0, lambda d=tool_data: self._add_tool_result(d))
                elif t == "thinking":
                    # AI思考内容 - 追加显示
                    thinking_text += c
                elif t == "reasoning":
                    # 推理内容 - 流式累加
                    reasoning_content = c
                    if reasoning_content:
                        self.current_reasoning = reasoning_content
                        has_updates = True
                        # 构建包含Thinking标记的推理内容进行流式显示
                        reasoning_display = f"🤔 **Thinking:**\n{self.current_reasoning}"
                        # 如果还没有实际响应，使用推理内容进行流式更新
                        if not self.actual_response:
                            self.current_response = reasoning_display
                            self._update_response_display()
                elif t == "done":
                    # 构建最终响应：推理内容 + 实际响应内容
                    if self.current_reasoning and self.actual_response:
                        self.current_response = f"🤔 **Thinking:**\n{self.current_reasoning}\n\n{self.actual_response}"
                    elif self.current_reasoning:
                        self.current_response = f"🤔 **Thinking:**\n{self.current_reasoning}"
                    else:
                        self.current_response = self.actual_response
                    # 先更新显示，再完成响应
                    if has_updates or self.current_response:
                        self._update_response_display()
                    self._finish_response()
                    # 重置状态，避免后续的队列处理再次更新显示
                    has_updates = False
                    # 注意：不在这里 return，继续处理队列中剩余的消息
                elif t == "error":
                    self.current_response += f"\n❌ 错误: {c}"
                    self._update_response_display()
                    self._finish_response()
                    # 重置状态，避免后续的队列处理再次更新显示
                    has_updates = False
                    # 注意：不在这里 return，继续处理队列中剩余的消息
                        
        except queue.Empty:
            pass

        # 队列处理完毕，更新UI
        if has_updates:
            self._update_response_display()

        # 继续检查队列（100ms更新状态，保证流畅）
        self.root.after(100, self._check_queue)
    
    def _check_and_start_server(self):
        def check():
            port = Config.OPENCODE_PORT
            if PlatformUtils.is_port_in_use(port):
                self.root.after(0, lambda: self._log_server(f"端口 {port} 已被占用，尝试连接现有服务器..."))
                if PlatformUtils.is_server_running():
                    self.root.after(0, lambda: self._update_server_ui(True))
                    self.root.after(500, self._refresh_models)
                    self.root.after(500, self._refresh_sessions)
                else:
                    self.root.after(0, lambda: self._log_server(f"端口 {port} 被占用但非 OpenCode 服务器", "warning"))
                    self.root.after(0, lambda: self._update_server_ui(False))
            else:
                self.root.after(0, self._start_server)
        threading.Thread(target=check, daemon=True).start()
    
    def _update_server_ui(self, running: bool):
        if running:
            # self.server_status.config(text="✅ 服务器: 运行中", foreground="green") # removed
            self.server_page_status.config(text="✅ 运行中", foreground="green")
            self.server_start_btn.config(state="disabled")
            self.server_stop_btn.config(state="normal")
        else:
            # self.server_status.config(text="❌ 服务器: 未运行", foreground="red") # removed
            self.server_page_status.config(text="❌ 未运行", foreground="red")
            self.server_start_btn.config(state="normal")
            self.server_stop_btn.config(state="disabled")
    
    def _log_server(self, msg: str, level: str = "info"):
        ts = datetime.now().strftime("%H:%M:%S")
        self.server_log.insert(tk.END, f"[{ts}] {msg}\n", level)
        self.server_log.see(tk.END)
    
    def _log_api(self, msg: str, level: str = "info"):
        """记录API日志（始终可见）"""
        ts = datetime.now().strftime("%H:%M:%S")
        self.api_log.insert(tk.END, f"[{ts}] {msg}\n", level)
        self.api_log.see(tk.END)
        # 同时更新状态栏
        if level == "error":
            self.status_label.config(text=f"❌ {msg[:50]}")
        elif level == "success":
            self.status_label.config(text=f"✅ {msg[:50]}")
    
    def _log_whisper(self, msg: str, level: str = "info"):
        ts = datetime.now().strftime("%H:%M:%S")
        self.whisper_log.insert(tk.END, f"[{ts}] {msg}\n", level)
        self.whisper_log.see(tk.END)
    
    def _toggle_api_debug(self):
        """切换API调试"""
        if self.api_debug_var.get():
            self.api_client.set_debug_callback(self._log_api)
        else:
            self.api_client.set_debug_callback(None)
    
    def _toggle_verbose_debug(self):
        """切换详细调试"""
        self.api_client.verbose_debug = self.verbose_debug_var.get()
        if self.verbose_debug_var.get():
            # 详细调试需要开启API调试
            self.api_debug_var.set(True)
            self.api_client.set_debug_callback(self._log_api)
    
    def _init_whisper(self):
        """初始化Whisper服务"""
        self.whisper_status.config(text="⏳ 加载中...", foreground="orange")
        self.whisper_init_btn.config(state="disabled")
        
        def init():
            self.whisper_service = WhisperService(log_callback=self._log_whisper)
            success = self.whisper_service.initialize()
            self.root.after(0, lambda: self._update_whisper_ui(success))
        
        threading.Thread(target=init, daemon=True).start()
    
    def _update_whisper_ui(self, success: bool):
        if success:
            self.whisper_status.config(text=f"✅ {self.whisper_service.get_status()}", foreground="green")
        else:
            self.whisper_status.config(text=f"❌ {self.whisper_service.get_status()}", foreground="red")
        self.whisper_init_btn.config(state="normal")
    
    def _toggle_voice(self):
        """切换语音录制"""
        if not self.whisper_service or not self.whisper_service.model:
            messagebox.showwarning("提示", "请先在设置中初始化Whisper服务")
            return
        
        if self.whisper_service.is_recording:
            # 停止录音
            self.voice_btn.config(text="⏳")
            self.voice_btn.config(state="disabled")

            # 显示处理提示
            self._add_chat("system", "🔄 正在转换录音为文字...")

            def process_audio():
                try:
                    text = self.whisper_service.stop_recording()
                    if text:
                        # 清空输入框并插入识别结果
                        self.chat_input.delete("1.0", "end")
                        self.chat_input.insert("1.0", text)
                        self._add_chat("system", f"🎤 语音识别完成: {text[:50]}{'...' if len(text) > 50 else ''}")
                    else:
                        self._add_chat("system", "❌ 语音识别失败")
                except Exception as e:
                    self._add_chat("system", f"❌ 语音识别出错: {str(e)}")
                finally:
                    # 恢复按钮状态
                    self.voice_btn.config(text="🎤")
                    self.voice_btn.config(state="normal")

            # 在后台线程中处理音频，避免阻塞UI
            import threading
            threading.Thread(target=process_audio, daemon=True).start()
        else:
            # 开始录音
            if self.whisper_service.start_recording():
                self.voice_btn.config(text="⏹️")
    
    def _start_server(self):
        self._log_server("正在启动服务器...")
        self.server_page_status.config(text="⏳ 启动中...", foreground="orange")
        
        def start():
            cmd = PlatformUtils.get_opencode_command()
            self.root.after(0, lambda: self._log_server(f"命令: {' '.join(cmd)}"))
            
            try:
                system = PlatformUtils.get_system()
                if system == "windows":
                    si = subprocess.STARTUPINFO()
                    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                    si.wShowWindow = subprocess.SW_HIDE
                    self.server_process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                                          startupinfo=si, creationflags=subprocess.CREATE_NO_WINDOW,
                                                          text=True, bufsize=1, encoding='utf-8', errors='replace')
                else:
                    self.server_process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                                          start_new_session=True, text=True, bufsize=1)
                
                self.root.after(0, lambda: self._log_server(f"进程启动 PID: {self.server_process.pid}", "success"))
                self._read_server_output()
            except Exception as e:
                self.root.after(0, lambda: self._log_server(f"启动失败: {e}", "error"))
                self.root.after(0, lambda: self._update_server_ui(False))
        
        threading.Thread(target=start, daemon=True).start()
    
    def _read_server_output(self):
        def read():
            if self.server_process and self.server_process.stdout:
                for line in iter(self.server_process.stdout.readline, ''):
                    if line:
                        line = line.strip()
                        if line:
                            level = "error" if "error" in line.lower() else ("success" if "listening" in line.lower() else "info")
                            self.root.after(0, lambda l=line, lv=level: self._log_server(l, lv))
                            if "listening" in line.lower():
                                self.root.after(0, lambda: self._update_server_ui(True))
                                self.root.after(1000, self._refresh_models)
                                self.root.after(1000, self._refresh_sessions)
                    if self.server_process.poll() is not None:
                        break
        threading.Thread(target=read, daemon=True).start()
        self.root.after(3000, self._check_server)
    
    def _check_server(self):
        def check():
            running = PlatformUtils.is_server_running()
            self.root.after(0, lambda: self._update_server_ui(running))
        threading.Thread(target=check, daemon=True).start()
        self.root.after(5000, self._check_server)
    
    def _stop_server(self):
        if self.server_process:
            self._log_server("停止服务器...")
            try:
                self.server_process.terminate()
                self.server_process.wait(timeout=5)
            except:
                self.server_process.kill()
            self.server_process = None
            self._update_server_ui(False)
    
    def _create_project(self):
        name = simpledialog.askstring("新建项目", "项目名称:", parent=self.root)
        if name and self.project_manager.create_project(name):
            self._refresh_projects()
    
    def _start_dev(self):
        """点击开始开发 - 自动获取sessions/models并切换到AI页面"""
        self._show_page("chat")
        self._refresh_sessions()
        self._refresh_models()
        project = self.project_manager.get_current_project()
        self._add_chat("system", f"🚀 已选择项目 '{project}'！告诉我你想做什么游戏吧！")
    
    def _refresh_sessions(self):
        def fetch():
            sessions = self.api_client.list_sessions()
            self.root.after(0, lambda: self._update_sessions(sessions))
        threading.Thread(target=fetch, daemon=True).start()
    
    def _update_sessions(self, sessions):
        items = [f"{s.get('title', s.get('slug', ''))} ({s.get('id', '')[:8]}...)" for s in sessions]
        self.session_combo['values'] = items
        if items and not self.session_var.get():
            self.session_combo.current(0)
            self._on_session_change(None)
    
    def _on_session_change(self, event):
        idx = self.session_combo.current()
        if 0 <= idx < len(self.api_client.sessions):
            s = self.api_client.sessions[idx]
            new_session_id = s.get('id', '')
            
            # 只有当session真的改变时才加载历史
            if new_session_id != self.api_client.current_session_id:
                self.api_client.current_session_id = new_session_id
                title = s.get('title', s.get('slug', '未命名'))[:20]
                self.session_info_label.config(text=f"📝 会话: {title}")
                
                # 加载该会话的历史消息
                self._load_session_history(new_session_id)
            else:
                # session没变，只更新显示
                title = s.get('title', s.get('slug', '未命名'))[:20]
                self.session_info_label.config(text=f"📝 会话: {title}")
    
    def _create_session(self):
        self._log_api("创建新会话...", "info")
        def create():
            try:
                s = self.api_client.create_session()
                if s:
                    new_session_id = s.get('id', '')
                    def update_ui():
                        # 刷新会话列表
                        sessions = self.api_client.list_sessions()
                        items = [f"{sess.get('title', sess.get('slug', ''))} ({sess.get('id', '')[:8]}...)" for sess in sessions]
                        self.session_combo['values'] = items
                        
                        # 找到新会话并选中
                        for i, sess in enumerate(sessions):
                            if sess.get('id') == new_session_id:
                                self.session_combo.current(i)
                                self.api_client.current_session_id = new_session_id
                                break
                        
                        # 清空聊天并显示欢迎消息
                        self._clear_chat()
                        self._add_chat("system", "✨ 新会话已创建！告诉我你想做什么吧！")
                        self._log_api(f"新会话: {new_session_id}", "success")
                    
                    self.root.after(0, update_ui)
                else:
                    self.root.after(0, lambda: self._log_api("创建会话失败", "error"))
            except Exception as e:
                self.root.after(0, lambda: self._log_api(f"创建会话异常: {e}", "error"))
        threading.Thread(target=create, daemon=True).start()
    
    def _refresh_models(self):
        def fetch():
            models = self.api_client.get_models()
            self.root.after(0, lambda: self._update_models(models))
        threading.Thread(target=fetch, daemon=True).start()
    
    def _update_models(self, models):
        items = [f"{m.get('provider_name', '')}/{m.get('name', '')}" for m in models]
        self.model_combo['values'] = items
        
        if items:
            # 尝试从服务器获取上次使用的模型
            last_model = self.api_client.get_last_used_model()
            
            selected_idx = 0
            if last_model:
                last_provider = last_model.get('provider_id', '')
                last_model_id = last_model.get('model_id', '')
                
                for i, m in enumerate(models):
                    if m.get('provider_id') == last_provider and m.get('id') == last_model_id:
                        selected_idx = i
                        break
            
            self.model_combo.current(selected_idx)
            self._on_model_change(None)
    
    def _on_model_change(self, event):
        idx = self.model_combo.current()
        if 0 <= idx < len(self.api_client.available_models):
            m = self.api_client.available_models[idx]
            self.api_client.current_model = m.get('id', '')
            self.api_client.current_provider_id = m.get('provider_id', '')
    
    def _refresh_agents(self):
        """刷新Agent列表"""
        def fetch():
            agents = self.api_client.get_agents()
            self.root.after(0, lambda: self._update_agents(agents))
        threading.Thread(target=fetch, daemon=True).start()
    
    def _update_agents(self, agents):
        """更新Agent下拉框，默认选择build"""
        if agents:
            items = [a.get('name', a.get('id', '未知')) for a in agents]
            self.agent_combo['values'] = items
            if items and not self.agent_var.get():
                # 默认选择"build" agent
                build_idx = 0
                for i, a in enumerate(agents):
                    if a.get('name', '').lower() == 'build' or a.get('id', '').lower() == 'build':
                        build_idx = i
                        break
                self.agent_combo.current(build_idx)
                self._on_agent_change(None)
        else:
            # 如果没有agent，显示默认选项
            self.agent_combo['values'] = ['默认']
            self.agent_combo.current(0)
    
    def _on_agent_change(self, event):
        """Agent选择变化"""
        idx = self.agent_combo.current()
        if 0 <= idx < len(self.api_client.available_agents):
            a = self.api_client.available_agents[idx]
            self.api_client.current_agent = a.get('id', '')
        else:
            self.api_client.current_agent = ''
    
    def _on_input_enter(self, event):
        """回车发送消息"""
        self._send_message()
        return "break"  # 阻止默认换行行为
    
    def _on_input_newline(self, event):
        """Shift+回车换行"""
        return  # 允许默认换行行为
    
    def _auto_resize_input(self, event=None):
        """自动调整输入框高度"""
        # 获取内容行数
        content = self.chat_input.get("1.0", "end-1c")
        lines = content.count('\n') + 1
        # 限制最大高度为5行
        height = min(max(lines, 1), 5)
        self.chat_input.config(height=height)
    
    def _attach_file(self):
        """附加文件"""
        path = filedialog.askopenfilename(filetypes=[
            ("所有文件", "*.*"),
            ("图片", "*.png *.jpg *.jpeg *.gif *.webp"),
            ("文本", "*.txt *.md *.py *.js"),
        ])
        if path:
            self.api_client.add_file(file_path=path)
            self.file_label.config(text=f"📎 {Path(path).name}")
    
    def _on_paste(self, event):
        """处理粘贴事件"""
        if not HAS_PIL:
            return
        
        try:
            from PIL import ImageGrab
            img = ImageGrab.grabclipboard()
            if img and isinstance(img, Image.Image):
                buffer = BytesIO()
                img.save(buffer, format='PNG')
                self.api_client.add_file(image_data=buffer.getvalue(), mime_type='image/png')
                self.file_label.config(text="🖼️ 已粘贴图片")
        except:
            pass
    
    def _toggle_send_stop(self):
        """切换发送/停止"""
        if self.is_sending:
            self._stop_receiving()
        else:
            self._send_message()
    
    def _stop_receiving(self):
        """停止接收消息"""
        self._log_api("用户请求停止AI消息生成", "warning")
        
        # 发送abort请求给服务器（异步执行避免阻塞UI）
        def send_abort():
            self.api_client.abort_session()
        threading.Thread(target=send_abort, daemon=True).start()
        
        # 停止客户端事件监听
        self.api_client.stop_event_listener()
        self._stop_thinking_animation()
        self.is_sending = False
        self.is_receiving = False
        
        # 恢复按钮状态
        if HAS_TTKBOOTSTRAP:
            self.send_btn.config(text="🚀 发送", bootstyle="success", command=self._toggle_send_stop)
        else:
            self.send_btn.config(text="🚀 发送", command=self._toggle_send_stop)
        
        # 添加停止提示
        if self.current_response:
            self.current_response += "\n\n⏹️ [已停止]"
            self._update_response_display()
        
        self.current_response = ""
        self._log_api("✅ 已停止", "success")
    
    def _send_message(self, event=None):
        print(f"[DEBUG _send_message] Starting to send message, current_session_id: {self.api_client.current_session_id}")
        msg = self.chat_input.get("1.0", "end-1c").strip()
        print(f"[DEBUG _send_message] Message length: {len(msg)}")
        if not msg and not self.api_client.pending_files:
            print(f"[DEBUG _send_message] No message or files to send")
            return
        
        self.chat_input.delete("1.0", tk.END)
        self.chat_input.config(height=1)  # 重置高度
        self.file_label.config(text="")
        
        # 显示用户消息
        display_msg = msg
        if self.api_client.pending_files:
            display_msg = f"[📎 {len(self.api_client.pending_files)}个文件] {msg}"
        self._add_chat("user", display_msg)

        # 确保滚动到底部
        try:
            self.chat_area.canvas.update_idletasks()
            self.chat_area.canvas.configure(scrollregion=self.chat_area.canvas.bbox("all"))
            self.chat_area.canvas.yview_moveto(1.0)
            print(f"[DEBUG _send_message] Scrolled to bottom after user message")
        except Exception as e:
            print(f"[DEBUG _send_message] Scroll error after user message: {e}")
        
        # 设置发送状态，按钮变为停止
        self.is_sending = True
        if HAS_TTKBOOTSTRAP:
            self.send_btn.config(text="⏹️ 停止", bootstyle="danger")
        else:
            self.send_btn.config(text="⏹️ 停止")
        
        self.current_response = ""
        self.current_reasoning = ""  # 当前推理内容
        self.actual_response = ""  # 实际的文本响应内容
        self.is_receiving = False  # 标记是否开始接收响应
        self.tool_results = []  # 清空工具调用结果
        print(f"[DEBUG _send_message] Reset states: current_response='', is_receiving=False")

        # 显示思考动画
        self._start_thinking_animation()
        
        def send():
            def on_event(t, d):
                if t == 'chunk':
                    # 第一个chunk时停止动画
                    if not self.is_receiving:
                        self.is_receiving = True
                        self.root.after(0, self._stop_thinking_animation)
                    self.message_queue.put({"type": "chunk", "content": d})
                elif t == 'status':
                    # 状态更新（工具调用等）
                    self.message_queue.put({"type": "status", "content": d})
                elif t == 'tool_result':
                    # 工具调用完成结果
                    self.message_queue.put({"type": "tool_result", "data": d})
                elif t == 'thinking':
                    # AI思考内容（可选显示）
                    self.message_queue.put({"type": "thinking", "content": d})
                elif t == 'reasoning':
                    print(f"[DEBUG on_event] reasoning event: '{d[:50]}...', queue_size_before={self.message_queue.qsize()}")
                    self.message_queue.put({"type": "reasoning", "content": d})
                    print(f"[DEBUG on_event] reasoning queued, queue_size_after={self.message_queue.qsize()}")
                elif t == 'done':
                    print(f"[DEBUG on_event] DONE callback triggered with data: {d}, queue_size_before={self.message_queue.qsize()}")
                    self.message_queue.put({"type": "done"})
                    print(f"[DEBUG on_event] done queued, queue_size_after={self.message_queue.qsize()}")
                elif t == 'error':
                    self.root.after(0, self._stop_thinking_animation)
                    self.message_queue.put({"type": "error", "content": d})
            
            if not self.api_client.send_message(msg, callback=on_event):
                self.root.after(0, self._stop_thinking_animation)
                self.message_queue.put({"type": "error", "content": "发送失败"})
        
        threading.Thread(target=send, daemon=True).start()
    
    def _start_thinking_animation(self):
        """开始思考动画 - 在输入框下方显示三个点"""
        self.thinking_dots = 0
        self.thinking_indicator.pack(fill=tk.X, padx=10, pady=(5, 5))
        self._animate_dots()
    
    def _animate_dots(self):
        """三个点来回动画"""
        if not self.is_sending:
            self.thinking_indicator.pack_forget()
            return
            
        self.thinking_dots = (self.thinking_dots + 1) % 4
        dots = "." * self.thinking_dots
        self.thinking_indicator.config(text=f"思考中{dots}")
        self.thinking_animation_id = self.root.after(300, self._animate_dots)
    
    def _stop_thinking_animation(self):
        """停止思考动画"""
        if self.thinking_animation_id:
            try:
                self.root.after_cancel(self.thinking_animation_id)
            except:
                pass
            self.thinking_animation_id = None
        
        # 隐藏指示器
        self.thinking_indicator.pack_forget()
    
    def _update_response_display(self):
        """更新AI响应显示（流式追加纯文本）"""
        try:
            # 使用已构建的响应内容（包含推理和Thinking标记）
            display_content = self.current_response

            # 找到最后一个气泡
            if not self.chat_bubbles or self.chat_bubbles[-1].role != "assistant":
                self._add_chat("assistant", "")

            last_bubble = self.chat_bubbles[-1]
            # 使用新的流式更新方法
            last_bubble.update_content_streaming(display_content)

            # 更新滚动区域并滚动到底部
            try:
                self.chat_area.canvas.configure(scrollregion=self.chat_area.canvas.bbox("all"))
                self.chat_area.canvas.yview_moveto(1.0)
            except Exception as e:
                pass

            # 强制更新UI
            self.root.update_idletasks()
        except Exception as e:
            print(f"更新显示错误: {e}")
    
    def _add_chat(self, role: str, content: str):
        bubble = ChatBubble(self.chat_container, role=role, content=content)
        bubble.pack(fill=tk.X, pady=5, padx=10)
        self.chat_bubbles.append(bubble)

        # 滚动到底部
        try:
            self.chat_area.canvas.update_idletasks()
            self.chat_area.canvas.configure(scrollregion=self.chat_area.canvas.bbox("all"))
            self.chat_area.canvas.yview_moveto(1.0)
        except Exception as e:
            pass
    
    def _clear_chat(self):
        # 清空所有聊天内容（包括工具结果）
        for widget in self.chat_container.winfo_children():
            widget.destroy()
        
        self.chat_bubbles = []

        # 重置滚动区域
        try:
            self.chat_area.canvas.update_idletasks()
            self.chat_area.canvas.configure(scrollregion=self.chat_area.canvas.bbox("all"))
            self.chat_area.canvas.yview_moveto(0.0)  # 滚动到顶部，准备新消息
        except Exception as e:
            print(f"[DEBUG _clear_chat] Reset scroll error: {e}")
    
    def _finish_response(self):
        """完成响应 - 渲染完整Markdown"""
        # 先获取当前内容（在做任何清理之前）
        content_to_render = ""
        last_bubble = None
        if self.chat_bubbles:
            last_bubble = self.chat_bubbles[-1]
            if last_bubble.role == "assistant":
                content_to_render = last_bubble.text_widget.get("1.0", "end-1c").strip()

        # 停止思考动画
        self._stop_thinking_animation()

        # 停止事件监听
        self.api_client.stop_event_listener()
        
        # 重置状态
        self.is_sending = False
        self.is_receiving = False
        
        # 恢复发送按钮状态 - 确保在主线程中执行
        def restore_button():
            try:
                if HAS_TTKBOOTSTRAP:
                    self.send_btn.config(text="🚀 发送", bootstyle="success", command=self._toggle_send_stop)
                else:
                    self.send_btn.config(text="🚀 发送", command=self._toggle_send_stop)
            except Exception as e:
                print(f"恢复按钮状态错误: {e}")
        
        self.root.after(0, restore_button)
        
        # 渲染Markdown
        if last_bubble and content_to_render:
            try:
                last_bubble.render_markdown()
            except Exception as e:
                print(f"Markdown渲染错误: {e}")
        
        self.current_response = ""
        self.current_reasoning = ""
        self.actual_response = ""

        # 更新滚动区域并滚动到底部
        try:
            self.chat_area.canvas.update_idletasks()
            self.chat_area.canvas.configure(scrollregion=self.chat_area.canvas.bbox("all"))
            self.chat_area.canvas.yview_moveto(1.0)
        except Exception as e:
            print(f"滚动更新错误: {e}")
    
    def _add_tool_result(self, tool_data: dict):
        """在聊天中添加可折叠的工具调用结果"""
        if not tool_data:
            return
        
        # 创建并显示可折叠组件
        tool_widget = CollapsibleToolResult(
            self.chat_area.scrollable_frame,
            tool_name=tool_data.get('tool', '工具'),
            status=tool_data.get('status', '完成'),
            details=tool_data.get('details', '')
        )
        tool_widget.pack(fill=tk.X, padx=10, pady=2)
        
        # 更新滚动区域并滚动到底部
        try:
            self.chat_area.canvas.update_idletasks()
            self.chat_area.canvas.configure(scrollregion=self.chat_area.canvas.bbox("all"))
            self.chat_area.canvas.yview_moveto(1.0)
        except:
            pass
    
    def _test_api(self):
        """测试API并显示详细结果"""
        self.api_test_result.delete("1.0", tk.END)
        self.api_test_result.insert(tk.END, "正在测试API...\n\n")
        
        def test():
            results = self.api_client.test_api()
            self.root.after(0, lambda: self._display_api_test_results(results))
        
        threading.Thread(target=test, daemon=True).start()
    
    def _display_api_test_results(self, results: Dict):
        """显示API测试结果"""
        self.api_test_result.delete("1.0", tk.END)
        
        for name, result in results.items():
            status = "✅" if result['success'] else "❌"
            self.api_test_result.insert(tk.END, f"{status} {name} (HTTP {result['status']})\n")
            
            # 显示详细数据
            data = result['data']
            if isinstance(data, dict):
                for key, value in list(data.items())[:5]:
                    if isinstance(value, (list, dict)):
                        value = json.dumps(value, ensure_ascii=False)[:100]
                    self.api_test_result.insert(tk.END, f"   {key}: {str(value)[:80]}\n")
            else:
                self.api_test_result.insert(tk.END, f"   {str(data)[:200]}\n")
            
            self.api_test_result.insert(tk.END, "\n")
    
    def _save_settings(self):
        new_dir = self.dir_entry.get()
        if new_dir:
            Config.PROJECTS_DIR = Path(new_dir)
            self.project_manager.base_dir = Config.PROJECTS_DIR
            self._refresh_projects()
        messagebox.showinfo("成功", "设置已保存！")
    
    def run(self):
        try:
            self.root.mainloop()
        except Exception as e:
            with open("error_log.txt", "w") as f:
                f.write(str(e))
                import traceback
                traceback.print_exc(file=f)

def main():
    try:
        app = GameLauncherApp()
        app.run()
    except Exception as e:
        with open("critical_error_log.txt", "w") as f:
            f.write(str(e))
            import traceback
            traceback.print_exc(file=f)

if __name__ == "__main__":
    main()

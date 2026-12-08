#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
串口调试工具 - Serial Debug Tool v1.9.2
功能：扫描串口、连接、收发数据、十六进制显示、时间戳、终端模式

修改记录:
    v1.9.2 (2026-12-08):
        - 终端模式支持 Tab 键命令补全：
            · Tab 发送 0x09 给对端，补全由对端 Shell 行编辑处理
              （唯一匹配补全、多候选列表 / 响铃提示），回显即时显示，
              与 PuTTY / minicom 行为一致
            · 原 Tab 被文本框默认行为拦截（仅本地插入制表符，未发送）

    v1.9.1 (2026-12-08):
        - 修复终端模式退格键不生效的问题：
            · 对端 tty 擦除字符的回显为 \x08+空格+\x08（光标后退→覆盖→
              后退），原实现原样插入控制字节，无法表现出擦除效果；
              现按终端语义处理：收到 \x08 / 0x7F 删除显示区末尾一个字符
            · 接收数据同时忽略 ANSI 转义序列（\x1b[... 颜色 / 光标控制），
              并丢弃响铃等其他控制字符，避免显示乱码

    v1.9 (2026-12-08):
        - 终端模式改为字符透传（与 PuTTY / minicom 完全一致），取代原先的
          「本地整行缓冲 + 回车才发送」：
            · 可打印字符按下即发送，输入显示完全来自对端回显，不再出现
              本地回显与对端回显叠加造成的字符重复错乱（如 lsll'sls）
            · 退格发送 DEL（0x7F），方向键 / Home / End / Delete 发送转义
              序列，历史命令与行编辑交由对端 Shell 处理
              （本地上翻 / 下翻历史及相关行编辑已移除）
            · Ctrl+C 按终端惯例发送 0x03 中断对端程序（复制改用 Cmd+C）；
              Ctrl+U / Ctrl+W / Esc 发送控制字节（0x15 / 0x17 / 0x1B），
              整行删除 / 删词由对端终端行规程处理
        - 「本地回显」默认关闭（PuTTY 默认行为）：输入由对端回显显示；
          仅当对端设备不回显时才勾选
        - 接收数据换行按通用换行处理（CR / LF / CRLF 均识别为一个换行），
          避免对端只发 CR 或 LF 时显示乱码或缺换行，并消除多余的续行提示

    v1.8 (2026-12-08):
        - 终端模式回车行尾改为可配置（CR / LF / CR+LF / 无），默认 CR，
          符合串口终端 / PuTTY 惯例：
            · 旧版固定发送 CR+LF，对端 Linux Shell 会把多出的 LF 当成
              第二次回车，导致每次回车多一个空行和一个 # 提示符
        - 回车不再本地插入换行：换行与提示符完全由对端回显提供，
          本地回显开启时也不与对端回显叠加出空行（与 PuTTY 一致）
        - 接收数据显示时把对端回显的 CR+LF 归一化为 LF，
          避免 \r 在文本框中产生多余空行或乱码符号
        - 「自动换行」复选框由行尾下拉框取代

    v1.7 (2026-12-08):
        - 终端模式移除本地注入的 ">>> " 提示符，改为真实串口终端行为
          （与 minicom / PuTTY 一致）：
            · 终端本身不再生成任何提示符，提示符由对端设备回送
              （如 MicroPython / Shell 的 >>>、$），回车不再多出 >>> 
            · 按 Enter 仅发送当前输入（按「自动换行」选项附加 \r\n），
              本地回显开启时在显示区换行
        - 修复「本地回显」选项不生效的问题：
            · 关闭后输入字符不再本地显示（由设备回显）
            · 退格 / 清行 / 删词 / 历史命令仅在本地回显开启时改动显示区，
              避免关闭回显时误删接收到的数据
        - 历史命令上翻 / 下翻重写：不再依赖提示符定位，直接替换当前输入

    v1.6 (2026-08-17):
        - 终端模式新增系统快捷键支持（同时绑定 Control / Command 双键，
          覆盖 Windows / Linux / macOS）：
            · Ctrl/Cmd+A   全选终端文本
            · Ctrl/Cmd+C   复制选中内容
            · Ctrl/Cmd+V   从剪贴板粘贴
            · Ctrl/Cmd+X   剪切选中内容
            · Ctrl/Cmd+L   清屏
            · Ctrl/Cmd+U   清除当前输入行
            · Ctrl/Cmd+W   删除前一个单词
            · Ctrl/Cmd+Q   退出程序
            · Esc          清除当前输入
        - 终端底部新增一行快捷键提示文字，方便用户即时查看

    v1.5 (2026-08-11):
        - 终端显示区新增 6 套主题
          （经典绿底 / 经典琥珀 / 黑客矩阵 / 白底黑字 / 黑底白字 / Solarized Dark）
        - 终端选项栏新增「主题」下拉框，切换主题立即生效
        - 每个主题包含：背景色、前景色、插入光标色，以及 rx / tx / system /
          error / prompt 各消息标签的配色
        - 切换主题时已存在的标签颜色同步更新（新输入文本使用新配色）
        - 修复终端模式按 Enter 后只显示 >>> 而响应不显示的问题：
          原实现立即插入新提示符，导致异步到达的响应被追加到提示符同行，
          视觉上像「只显示 >>>」。改为延迟显示新提示符：
            · 按 Enter 只插入换行，置 self.prompt_pending = True
            · 响应（rx/system）到达后，在响应末尾再补新提示符
            · 若响应未到但用户已开始输入/粘贴/翻历史，先补提示符再处理
            · 新增 _show_pending_prompt() 辅助方法统一处理补提示符

    v1.4 (2026-08-11):
        - 串口设置区可点击折叠/展开（标题栏右侧 ▼/▶ 按钮）
        - 终端输入区（发送区 TX）可点击折叠/展开（标题栏右侧 ▼/▶ 按钮）
        - 折叠后接收/终端显示区域自动扩展填充（重构为 Frame + Header 模式，
          确保折叠时区域完全收起，旧 LabelFrame.labelwidget 方案会让边框
          持续占位的问题已修复）

    v1.3:
        - 增加终端模式（集成输入输出、历史命令、回显控制）
        - 自动换行、本地回显选项
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
import queue
import time
from datetime import datetime

try:
    import serial
    import serial.tools.list_ports
    SERIAL_AVAILABLE = True
except ImportError:
    SERIAL_AVAILABLE = False
    print("警告: pyserial未安装，请运行: pip3 install pyserial")


# 终端显示主题（背景、前景、插入光标颜色 + 各消息标签的配色）
TERMINAL_THEMES = {
    "经典绿底 (Classic Green)": {
        "bg":         "#1e1e1e",
        "fg":         "#00ff00",
        "insert_bg":  "#00ff00",
        "tag_colors": {
            "rx":     "#00ff00",  # 接收 - 绿
            "tx":     "#ffff00",  # 发送 - 黄
            "system": "#00bfff",  # 系统 - 蓝
            "error":  "#ff4444",  # 错误 - 红
            "prompt": "#ffffff",  # 提示符 - 白
        },
    },
    "经典琥珀 (Classic Amber)": {
        "bg":         "#1e1e1e",
        "fg":         "#ffb000",
        "insert_bg":  "#ffb000",
        "tag_colors": {
            "rx":     "#ffb000",
            "tx":     "#ffff66",
            "system": "#66ccff",
            "error":  "#ff6666",
            "prompt": "#ffffff",
        },
    },
    "黑客矩阵 (Hacker Matrix)": {
        "bg":         "#000033",
        "fg":         "#00ffff",
        "insert_bg":  "#00ffff",
        "tag_colors": {
            "rx":     "#00ffff",
            "tx":     "#ffff00",
            "system": "#ff00ff",
            "error":  "#ff4444",
            "prompt": "#ffffff",
        },
    },
    "白底黑字 (Light)": {
        "bg":         "#ffffff",
        "fg":         "#333333",
        "insert_bg":  "#333333",
        "tag_colors": {
            "rx":     "#0066cc",
            "tx":     "#cc6600",
            "system": "#888888",
            "error":  "#cc0000",
            "prompt": "#000000",
        },
    },
    "黑底白字 (Mono B&W)": {
        "bg":         "#000000",
        "fg":         "#ffffff",
        "insert_bg":  "#ffffff",
        "tag_colors": {
            "rx":     "#ffffff",
            "tx":     "#ffff00",
            "system": "#00bfff",
            "error":  "#ff4444",
            "prompt": "#ffffff",
        },
    },
    "Solarized Dark": {
        "bg":         "#002b36",
        "fg":         "#93a1a1",
        "insert_bg":  "#93a1a1",
        "tag_colors": {
            "rx":     "#268bd2",
            "tx":     "#b58900",
            "system": "#586e75",
            "error":  "#dc322f",
            "prompt": "#eee8d5",
        },
    },
}


# 终端模式发送行尾选项（串口终端惯例为 CR，换行转换由对端 tty 的 icrnl 完成；
# 切勿默认 CR+LF，否则对端 Linux Shell 会把 LF 当成第二次回车）
LINE_ENDINGS = {
    "CR": "\r",
    "LF": "\n",
    "CR+LF": "\r\n",
    "无": "",
}


class SerialTool:
    def __init__(self, root):
        self.root = root
        self.root.title("串口调试工具 v1.9.2")
        self.root.geometry("950x750")
        
        # 串口对象
        self.serial_conn = None
        self.is_connected = False
        self.receive_thread = None
        self.message_queue = queue.Queue()
        
        # 统计
        self.rx_count = 0
        self.tx_count = 0
        
        # 模式：debug(调试模式) / terminal(终端模式)
        self.mode = tk.StringVar(value="debug")

        # ANSI 转义序列处理状态（跨接收数据包保持：0 普通 / 1 收到 ESC / 2 CSI 中）
        self._esc_state = 0

        # 折叠状态
        self.settings_visible = True
        self.tx_visible = True

        # 设置界面
        self.setup_ui()
        
        # 定时处理消息队列
        self.root.after(50, self.process_queue)
        
        # 刷新串口列表
        self.refresh_ports()
    
    def setup_ui(self):
        """设置界面布局"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="5")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # ===== 顶部：串口设置区 =====
        # 外层 section（始终显示，内部包含标题栏 + 可折叠内容）
        settings_section = ttk.Frame(main_frame)
        settings_section.pack(fill=tk.X, pady=2)

        # 标题栏（始终显示，便于知道此区存在并可点击展开）
        self.settings_header = ttk.Frame(settings_section)
        self.settings_header.pack(fill=tk.X)
        ttk.Label(
            self.settings_header, text="串口设置",
            font=('TkDefaultFont', 9, 'bold')
        ).pack(side=tk.LEFT, padx=5, pady=3)
        self.settings_toggle_btn = ttk.Button(
            self.settings_header, text="▼", width=3, command=self.toggle_settings
        )
        self.settings_toggle_btn.pack(side=tk.RIGHT, padx=5, pady=3)

        # 内容容器（可折叠。用 LabelFrame 提供边框，折叠时整个 LabelFrame
        # 一起 pack_forget，这样 rx_frame 才能完全扩展填充）
        self.settings_content = ttk.LabelFrame(settings_section, padding="5")
        self.settings_content.pack(fill=tk.X, padx=5, pady=(0, 5))

        # 第一行：串口、波特率、数据位、停止位、校验位
        row1 = ttk.Frame(self.settings_content)
        row1.pack(fill=tk.X, pady=2)
        
        ttk.Label(row1, text="串口:").pack(side=tk.LEFT, padx=2)
        self.port_combo = ttk.Combobox(row1, width=12, state="readonly")
        self.port_combo.pack(side=tk.LEFT, padx=2)
        
        ttk.Button(row1, text="🔄刷新", command=self.refresh_ports, width=6).pack(side=tk.LEFT, padx=2)
        
        ttk.Label(row1, text="波特率:").pack(side=tk.LEFT, padx=(10,2))
        self.baud_combo = ttk.Combobox(row1, width=8)
        self.baud_combo['values'] = ('9600', '19200', '38400', '57600', '115200', '230400', '460800', '921600')
        self.baud_combo.set('115200')
        self.baud_combo.pack(side=tk.LEFT, padx=2)
        
        ttk.Label(row1, text="(可自定义输入)", foreground="gray").pack(side=tk.LEFT, padx=2)
        
        ttk.Label(row1, text="数据位:").pack(side=tk.LEFT, padx=(10,2))
        self.databits_combo = ttk.Combobox(row1, width=5, state="readonly")
        self.databits_combo['values'] = ('5', '6', '7', '8')
        self.databits_combo.set('8')
        self.databits_combo.pack(side=tk.LEFT, padx=2)
        
        ttk.Label(row1, text="停止位:").pack(side=tk.LEFT, padx=(10,2))
        self.stopbits_combo = ttk.Combobox(row1, width=5, state="readonly")
        self.stopbits_combo['values'] = ('1', '1.5', '2')
        self.stopbits_combo.set('1')
        self.stopbits_combo.pack(side=tk.LEFT, padx=2)
        
        ttk.Label(row1, text="校验位:").pack(side=tk.LEFT, padx=(10,2))
        self.parity_combo = ttk.Combobox(row1, width=6, state="readonly")
        self.parity_combo['values'] = ('None', 'Odd', 'Even', 'Mark', 'Space')
        self.parity_combo.set('None')
        self.parity_combo.pack(side=tk.LEFT, padx=2)
        
        # 第二行：模式选择和按钮
        row_mode = ttk.Frame(self.settings_content)
        row_mode.pack(fill=tk.X, pady=5)
        
        # 模式选择
        ttk.Label(row_mode, text="工作模式:").pack(side=tk.LEFT, padx=2)
        ttk.Radiobutton(row_mode, text="调试模式", variable=self.mode, value="debug", command=self.switch_mode).pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(row_mode, text="终端模式", variable=self.mode, value="terminal", command=self.switch_mode).pack(side=tk.LEFT, padx=5)
        
        ttk.Separator(row_mode, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=10)
        
        # 打开/关闭串口按钮
        self.open_btn = ttk.Button(row_mode, text="打开串口", command=self.open_port, width=12)
        self.open_btn.pack(side=tk.LEFT, padx=5)
        
        self.close_btn = ttk.Button(row_mode, text="关闭串口", command=self.close_port, width=12, state=tk.DISABLED)
        self.close_btn.pack(side=tk.LEFT, padx=5)
        
        ttk.Separator(row_mode, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=10)
        
        # 调试模式选项
        self.hex_rx_var = tk.BooleanVar(value=False)
        self.hex_tx_var = tk.BooleanVar(value=False)
        self.timestamp_var = tk.BooleanVar(value=True)
        self.auto_scroll_var = tk.BooleanVar(value=True)
        
        self.debug_options_frame = ttk.Frame(row_mode)
        self.debug_options_frame.pack(side=tk.LEFT)
        
        self.ck_hex_rx = ttk.Checkbutton(self.debug_options_frame, text="HEX接收", variable=self.hex_rx_var)
        self.ck_hex_rx.pack(side=tk.LEFT, padx=5)
        
        self.ck_hex_tx = ttk.Checkbutton(self.debug_options_frame, text="HEX发送", variable=self.hex_tx_var)
        self.ck_hex_tx.pack(side=tk.LEFT, padx=5)
        
        self.ck_timestamp = ttk.Checkbutton(self.debug_options_frame, text="时间戳", variable=self.timestamp_var)
        self.ck_timestamp.pack(side=tk.LEFT, padx=5)
        
        self.ck_auto_scroll = ttk.Checkbutton(self.debug_options_frame, text="自动滚动", variable=self.auto_scroll_var)
        self.ck_auto_scroll.pack(side=tk.LEFT, padx=5)
        
        # 终端模式选项
        self.terminal_options_frame = ttk.Frame(row_mode)

        # 本地回显默认关闭：输入由对端设备回显显示（PuTTY 默认行为）；
        # 对端不回显的设备再手动勾选
        self.local_echo_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(self.terminal_options_frame, text="本地回显", variable=self.local_echo_var).pack(side=tk.LEFT, padx=5)

        # 行尾选择：串口终端惯例为 CR（\r），由对端 tty 的 icrnl 转换，
        # 避免 CR+LF 被对端当成两次回车
        ttk.Label(self.terminal_options_frame, text="行尾:").pack(side=tk.LEFT, padx=(10, 2))
        self.line_ending_var = tk.StringVar(value="CR")
        self.ending_combo = ttk.Combobox(
            self.terminal_options_frame,
            values=list(LINE_ENDINGS.keys()),
            width=7,
            state="readonly",
        )
        self.ending_combo.pack(side=tk.LEFT, padx=2)

        # 主题选择（终端显示配色）
        ttk.Label(self.terminal_options_frame, text="主题:").pack(side=tk.LEFT, padx=(10, 2))
        self.theme_combo = ttk.Combobox(
            self.terminal_options_frame,
            values=list(TERMINAL_THEMES.keys()),
            width=22,
            state="readonly",
        )
        self.theme_combo.set("经典绿底 (Classic Green)")
        self.theme_combo.pack(side=tk.LEFT, padx=2)
        self.theme_combo.bind("<<ComboboxSelected>>", self.on_theme_change)
        
        # 第三行：清空按钮
        row2 = ttk.Frame(self.settings_content)
        row2.pack(fill=tk.X, pady=2)
        
        ttk.Button(row2, text="清空接收", command=self.clear_rx, width=10).pack(side=tk.LEFT, padx=5)
        ttk.Button(row2, text="清空发送", command=self.clear_tx, width=10).pack(side=tk.LEFT, padx=5)
        ttk.Button(row2, text="清空统计", command=self.clear_stats, width=10).pack(side=tk.LEFT, padx=5)
        
        # ===== 中部：接收/终端显示区 =====
        self.rx_frame = ttk.LabelFrame(main_frame, text="接收区 (RX) - 调试模式", padding="5")
        self.rx_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 调试模式接收区
        self.debug_rx_frame = ttk.Frame(self.rx_frame)
        self.debug_rx_frame.pack(fill=tk.BOTH, expand=True)
        
        self.rx_text = scrolledtext.ScrolledText(self.debug_rx_frame, height=12, wrap=tk.WORD, font=('Consolas', 10))
        self.rx_text.pack(fill=tk.BOTH, expand=True)
        self.rx_text.config(state=tk.DISABLED)
        
        # 终端模式显示区（输入输出一体）
        self.terminal_frame = ttk.Frame(self.rx_frame)
        
        self.terminal_text = scrolledtext.ScrolledText(
            self.terminal_frame,
            height=20,
            wrap=tk.NONE,
            font=('Consolas', 11),
            bg='#1e1e1e',
            fg='#00ff00',
            insertbackground='#00ff00',
            insertwidth=2
        )
        # 终端文本区占据剩余空间（提示标签在下方以 side=BOTTOM 打包）
        self.terminal_text.pack(fill=tk.BOTH, expand=True)
        self.terminal_text.bind('<Key>', self.terminal_key_press)
        self.terminal_text.bind('<Return>', self.terminal_return)
        self.terminal_text.bind('<BackSpace>', self.terminal_backspace)
        # 方向键 / 编辑键：发送转义序列，由对端 Shell 行编辑处理（与 PuTTY 一致）
        self.terminal_text.bind('<Up>', self.terminal_send_escape(b'\x1b[A'))
        self.terminal_text.bind('<Down>', self.terminal_send_escape(b'\x1b[B'))
        self.terminal_text.bind('<Left>', self.terminal_send_escape(b'\x1b[D'))
        self.terminal_text.bind('<Right>', self.terminal_send_escape(b'\x1b[C'))
        self.terminal_text.bind('<Home>', self.terminal_send_escape(b'\x1b[H'))
        self.terminal_text.bind('<End>', self.terminal_send_escape(b'\x1b[F'))
        self.terminal_text.bind('<Delete>', self.terminal_send_escape(b'\x1b[3~'))
        # Ctrl+C 按终端惯例发送 0x03 中断对端程序；复制 / 粘贴等用 Cmd（macOS）
        self.terminal_text.bind('<Control-c>', self.terminal_ctrl_c)
        self.terminal_text.bind('<Command-c>', self.terminal_copy)
        self.terminal_text.bind('<Command-v>', self.terminal_paste)
        self.terminal_text.bind('<Control-a>', self.terminal_select_all)
        self.terminal_text.bind('<Command-a>', self.terminal_select_all)
        self.terminal_text.bind('<Control-x>', self.terminal_cut)
        self.terminal_text.bind('<Command-x>', self.terminal_cut)
        self.terminal_text.bind('<Control-l>', self.terminal_clear_screen)
        self.terminal_text.bind('<Command-l>', self.terminal_clear_screen)
        # Ctrl+U / Ctrl+W / Esc 发送控制字节，整行删除 / 删词由对端行规程处理
        self.terminal_text.bind('<Control-u>', self.terminal_send_ctrl(b'\x15'))
        self.terminal_text.bind('<Control-w>', self.terminal_send_ctrl(b'\x17'))
        self.terminal_text.bind('<Escape>', self.terminal_send_ctrl(b'\x1b'))
        # Tab：发送 0x09，命令补全由对端 Shell 处理（与 PuTTY/minicom 一致）
        self.terminal_text.bind('<Tab>', self.terminal_send_ctrl(b'\t'))
        self.terminal_text.bind('<Control-q>', self.terminal_quit)
        self.terminal_text.bind('<Command-q>', self.terminal_quit)

        # 终端底部快捷键提示（以 side=BOTTOM 打包，占据底部一行）
        self.terminal_shortcuts_hint = ttk.Label(
            self.terminal_frame,
            text=("快捷键: "
                  "Ctrl+C 中断对端  |  "
                  "Cmd+C 复制  |  "
                  "Cmd+V 粘贴  |  "
                  "Cmd+A 全选  |  "
                  "Ctrl/Cmd+L 清屏  |  "
                  "Ctrl/Cmd+Q 退出  |  "
                  "上下键 对端历史  |  "
                  "Tab 对端补全"),
            foreground="gray",
            font=('TkDefaultFont', 8),
        )
        self.terminal_shortcuts_hint.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=(2, 0))

        # 应用默认终端主题（背景/前景/光标 + 所有 tag 颜色）
        self.apply_terminal_theme(self.theme_combo.get())
        
        # ===== 底部：发送区（调试模式） =====
        # 外层 section（始终显示）
        tx_section = ttk.Frame(main_frame)
        tx_section.pack(fill=tk.X, pady=2)

        # 标题栏（始终显示）
        self.tx_header = ttk.Frame(tx_section)
        self.tx_header.pack(fill=tk.X)
        self.tx_title_label = ttk.Label(
            self.tx_header, text="发送区 (TX)",
            font=('TkDefaultFont', 9, 'bold')
        )
        self.tx_title_label.pack(side=tk.LEFT, padx=5, pady=3)
        self.tx_toggle_btn = ttk.Button(
            self.tx_header, text="▼", width=3, command=self.toggle_tx
        )
        self.tx_toggle_btn.pack(side=tk.RIGHT, padx=5, pady=3)

        # 内容容器（可折叠，用 LabelFrame 提供边框）
        self.tx_content = ttk.LabelFrame(tx_section, padding="5")
        self.tx_content.pack(fill=tk.X, padx=5, pady=(0, 5))

        # 调试模式发送区
        self.debug_tx_frame = ttk.Frame(self.tx_content)
        self.debug_tx_frame.pack(fill=tk.X)
        
        self.tx_text = scrolledtext.ScrolledText(self.debug_tx_frame, height=4, wrap=tk.WORD, font=('Consolas', 10))
        self.tx_text.pack(fill=tk.X, expand=True)
        
        # 发送按钮行
        btn_frame = ttk.Frame(self.debug_tx_frame)
        btn_frame.pack(fill=tk.X, pady=5)
        
        self.auto_send_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(btn_frame, text="自动发送", variable=self.auto_send_var).pack(side=tk.LEFT, padx=5)
        
        ttk.Label(btn_frame, text="间隔(ms):").pack(side=tk.LEFT, padx=2)
        self.interval_entry = ttk.Entry(btn_frame, width=8)
        self.interval_entry.insert(0, '1000')
        self.interval_entry.pack(side=tk.LEFT, padx=2)
        
        ttk.Button(btn_frame, text="发送", command=self.send_data, width=10).pack(side=tk.LEFT, padx=10)
        
        # ===== 状态栏 =====
        status_frame = ttk.Frame(main_frame)
        status_frame.pack(fill=tk.X, pady=2)
        
        self.status_label = ttk.Label(status_frame, text="状态: 未连接", foreground="gray")
        self.status_label.pack(side=tk.LEFT, padx=5)
        
        self.rx_label = ttk.Label(status_frame, text="RX: 0 字节")
        self.rx_label.pack(side=tk.LEFT, padx=20)
        
        self.tx_label = ttk.Label(status_frame, text="TX: 0 字节")
        self.tx_label.pack(side=tk.LEFT, padx=20)
        
        self.mode_label = ttk.Label(status_frame, text="模式: 调试模式", foreground="blue")
        self.mode_label.pack(side=tk.RIGHT, padx=10)
        
        # 自动发送控制
        self.auto_send_running = False
        
        # 初始化模式
        self.switch_mode()

    def toggle_settings(self):
        """切换串口设置区的显示/隐藏"""
        if self.settings_visible:
            self.settings_content.pack_forget()
            self.settings_toggle_btn.config(text="▶")
            self.settings_visible = False
        else:
            self.settings_content.pack(fill=tk.X, padx=5, pady=(0, 5))
            self.settings_toggle_btn.config(text="▼")
            self.settings_visible = True

    def toggle_tx(self):
        """切换终端输入区（发送区）的显示/隐藏"""
        if self.tx_visible:
            self.tx_content.pack_forget()
            self.tx_toggle_btn.config(text="▶")
            self.tx_visible = False
        else:
            self.tx_content.pack(fill=tk.X, padx=5, pady=(0, 5))
            self.tx_toggle_btn.config(text="▼")
            self.tx_visible = True

    def apply_terminal_theme(self, theme_name):
        """应用终端主题：背景、前景、光标颜色 + 所有消息标签颜色"""
        theme = TERMINAL_THEMES.get(theme_name)
        if not theme:
            return
        self.terminal_theme_name = theme_name
        self.terminal_theme = theme

        # 更新终端文本框的整体颜色
        self.terminal_text.config(
            bg=theme["bg"],
            fg=theme["fg"],
            insertbackground=theme["insert_bg"],
        )

        # 同步更新所有已存在的标签颜色（新输入文本使用新配色）
        for tag_key, color in theme["tag_colors"].items():
            self.terminal_text.tag_config(f"tag_{tag_key}", foreground=color)

    def on_theme_change(self, event=None):
        """主题下拉框选择回调：实时切换主题"""
        self.apply_terminal_theme(self.theme_combo.get())

    def switch_mode(self):
        """切换工作模式"""
        mode = self.mode.get()
        
        if mode == "debug":
            # 显示调试模式界面
            self.debug_rx_frame.pack(fill=tk.BOTH, expand=True)
            self.terminal_frame.pack_forget()
            
            self.debug_tx_frame.pack(fill=tk.X)
            
            self.debug_options_frame.pack(side=tk.LEFT)
            self.terminal_options_frame.pack_forget()
            
            self.rx_frame.config(text="接收区 (RX) - 调试模式")
            self.tx_title_label.config(text="发送区 (TX)")
            self.mode_label.config(text="模式: 调试模式")
            
            # 恢复普通文本框
            self.terminal_text.config(state=tk.DISABLED)
            
        else:  # terminal
            # 显示终端模式界面
            self.debug_rx_frame.pack_forget()
            self.terminal_frame.pack(fill=tk.BOTH, expand=True)
            
            self.debug_tx_frame.pack_forget()
            
            self.debug_options_frame.pack_forget()
            self.terminal_options_frame.pack(side=tk.LEFT)
            
            self.rx_frame.config(text="终端")
            self.tx_title_label.config(text="终端输入区（已禁用，请在上方终端中直接输入）")
            self.mode_label.config(text="模式: 终端模式")
            
            # 启用终端输入
            self.terminal_text.config(state=tk.NORMAL)
            self.terminal_text.focus_set()
    
    def refresh_ports(self):
        """刷新可用串口列表"""
        if not SERIAL_AVAILABLE:
            messagebox.showerror("错误", "pyserial未安装，无法扫描串口\n请运行: pip3 install pyserial")
            return
        
        ports = serial.tools.list_ports.comports()
        port_list = [port.device for port in ports]
        
        if port_list:
            self.port_combo['values'] = port_list
            self.port_combo.set(port_list[0])
        else:
            self.port_combo['values'] = []
            self.port_combo.set('')
            messagebox.showinfo("提示", "未检测到可用串口")
    
    def open_port(self):
        """打开串口"""
        if not SERIAL_AVAILABLE:
            messagebox.showerror("错误", "pyserial未安装\n请运行: pip3 install pyserial")
            return
        
        if self.is_connected:
            messagebox.showinfo("提示", "串口已打开")
            return
        
        port = self.port_combo.get()
        if not port:
            messagebox.showwarning("警告", "请选择串口")
            return
        
        # 获取波特率
        baud_str = self.baud_combo.get().strip()
        try:
            baud = int(baud_str)
            if baud <= 0:
                raise ValueError("波特率必须大于0")
        except ValueError as e:
            messagebox.showerror("波特率错误", f"无效的波特率: {baud_str}\n请输入有效的正整数")
            self.baud_combo.focus_set()
            return
        
        try:
            databits = int(self.databits_combo.get())
            stopbits = float(self.stopbits_combo.get())
            parity = self.parity_combo.get()
            
            parity_map = {'None': 'N', 'Odd': 'O', 'Even': 'E', 'Mark': 'M', 'Space': 'S'}
            
            self.serial_conn = serial.Serial(
                port=port,
                baudrate=baud,
                bytesize=databits,
                stopbits=stopbits,
                parity=parity_map[parity],
                timeout=0.1
            )
            
            self.is_connected = True
            
            # 更新按钮状态
            self.open_btn.config(state=tk.DISABLED)
            self.close_btn.config(state=tk.NORMAL)
            
            # 禁用串口选择
            self.port_combo.config(state=tk.DISABLED)
            self.baud_combo.config(state=tk.DISABLED)
            self.databits_combo.config(state=tk.DISABLED)
            self.stopbits_combo.config(state=tk.DISABLED)
            self.parity_combo.config(state=tk.DISABLED)
            
            self.status_label.config(text=f"状态: 已连接 {port} @ {baud}", foreground="green")
            
            # 启动接收线程
            self.receive_thread = threading.Thread(target=self.receive_data, daemon=True)
            self.receive_thread.start()
            
            self.log_message(f"[系统] 已连接到 {port}, 波特率: {baud}", "system")
            
            # 终端模式显示
            if self.mode.get() == "terminal":
                self.terminal_append(f"\n=== 已连接到 {port} @ {baud} ===\n", "system")
            
        except serial.SerialException as e:
            error_msg = str(e)
            messagebox.showerror("打开串口失败", f"无法打开串口 {port}\n\n错误信息: {error_msg}")
            self.log_message(f"[错误] 打开串口失败: {error_msg}", "error")
        except Exception as e:
            messagebox.showerror("打开串口失败", f"发生未知错误\n\n错误信息: {str(e)}")
            self.log_message(f"[错误] {str(e)}", "error")
    
    def close_port(self):
        """关闭串口"""
        if not self.is_connected:
            messagebox.showinfo("提示", "串口未打开")
            return
        
        self.auto_send_running = False
        
        try:
            if self.serial_conn and self.serial_conn.is_open:
                self.serial_conn.close()
        except Exception as e:
            self.log_message(f"[警告] 关闭串口时出错: {str(e)}", "error")
        
        self.serial_conn = None
        self.is_connected = False
        
        # 更新按钮状态
        self.open_btn.config(state=tk.NORMAL)
        self.close_btn.config(state=tk.DISABLED)
        
        # 恢复串口选择
        self.port_combo.config(state="readonly")
        self.baud_combo.config(state=tk.NORMAL)
        self.databits_combo.config(state="readonly")
        self.stopbits_combo.config(state="readonly")
        self.parity_combo.config(state="readonly")
        
        self.status_label.config(text="状态: 未连接", foreground="gray")
        
        self.log_message("[系统] 连接已断开", "system")
        
        # 终端模式显示
        if self.mode.get() == "terminal":
            self.terminal_append("\n=== 连接已断开 ===\n", "system")
    
    def receive_data(self):
        """接收数据线程"""
        while self.is_connected and self.serial_conn:
            try:
                if self.serial_conn.in_waiting > 0:
                    data = self.serial_conn.read(self.serial_conn.in_waiting)
                    self.message_queue.put(('rx', data))
            except Exception as e:
                if self.is_connected:
                    self.message_queue.put(('error', str(e)))
                break
            time.sleep(0.01)
    
    def process_queue(self):
        """处理消息队列"""
        try:
            while True:
                msg_type, data = self.message_queue.get_nowait()
                
                if msg_type == 'rx':
                    self.display_rx_data(data)
                elif msg_type == 'error':
                    self.log_message(f"[错误] {data}", "error")
                    if self.mode.get() == "terminal":
                        self.terminal_append(f"\n[错误] {data}\n", "error")
                    self.root.after(100, self.close_port)
        except queue.Empty:
            pass
        
        self.root.after(50, self.process_queue)
    
    def display_rx_data(self, data):
        """显示接收到的数据"""
        self.rx_count += len(data)
        self.rx_label.config(text=f"RX: {self.rx_count} 字节")
        
        mode = self.mode.get()
        
        if mode == "terminal":
            # 终端模式：直接显示。对端回显通常是 CR+LF（如 Linux tty 的
            # ONLCR），按通用换行归一化（CR / LF / CRLF 都识别为一个换行），
            # 避免 \r 在文本框中产生多余空行或乱码符号
            try:
                text = data.decode('utf-8', errors='replace')
            except:
                text = data.decode('latin-1', errors='replace')
            text = text.replace('\r\n', '\n').replace('\r', '\n')
            self.terminal_append(text, "rx")
        else:
            # 调试模式
            if self.hex_rx_var.get():
                hex_str = ' '.join([f'{b:02X}' for b in data])
                self.log_message(f"[HEX] {hex_str}", "rx")
            else:
                try:
                    text = data.decode('utf-8', errors='replace')
                except:
                    text = data.decode('latin-1', errors='replace')
                self.log_message(text, "rx")
    
    def _process_terminal_text(self, text):
        """对接收文本做终端语义处理（转义状态跨数据包保持）：

        - 退格/删除（0x08 / 0x7F）转为退格标记，由显示侧删除末尾字符
        - 忽略 ANSI 转义序列（\\x1b[... 颜色 / 光标控制）
        - 丢弃其余控制字符（响铃等），保留可打印字符、换行、制表符
        """
        out = []
        for ch in text:
            if self._esc_state == 1:
                # 已收到 ESC：仅识别 CSI（ESC [），其余放弃
                if ch == '[':
                    self._esc_state = 2
                else:
                    self._esc_state = 0
                continue
            if self._esc_state == 2:
                # CSI 序列中，@..~ 为终止字节
                if '@' <= ch <= '~':
                    self._esc_state = 0
                continue
            if ch == '\x1b':
                self._esc_state = 1
            elif ch == '\x08' or ch == '\x7f':
                out.append('\x08')
            elif ch == '\n' or ch == '\t' or ch.isprintable():
                out.append(ch)
            # 其余控制字符直接丢弃
        return ''.join(out)

    def terminal_append(self, text, msg_type="rx"):
        """终端模式追加文本（按终端语义处理退格 / 转义序列 / 控制字符）"""
        self.terminal_text.config(state=tk.NORMAL)

        # 使用当前主题的标签颜色
        tag_colors = self.terminal_theme["tag_colors"]

        tag_name = f"tag_{msg_type}"
        if tag_name not in self.terminal_text.tag_names():
            self.terminal_text.tag_config(
                tag_name,
                foreground=tag_colors.get(msg_type, self.terminal_theme["fg"]),
            )

        # 对端 tty 擦除字符的回显为 \x08 空格 \x08（后退→覆盖→后退），
        # 需按终端语义删除显示区末尾字符，而不是原样插入控制字节
        processed = self._process_terminal_text(text)
        segments = processed.split('\x08')
        if segments[0]:
            self.terminal_text.insert(tk.END, segments[0], tag_name)
        for seg in segments[1:]:
            # 退格：先删除显示区末尾一个字符，再插入后续内容
            if self.terminal_text.compare("end-1c", ">", "1.0"):
                self.terminal_text.delete("end-2c", "end-1c")
            if seg:
                self.terminal_text.insert(tk.END, seg, tag_name)

        if self.auto_scroll_var.get():
            self.terminal_text.see(tk.END)

        self.terminal_text.config(state=tk.NORMAL)

    def _terminal_send(self, data):
        """终端模式发送字节到串口并统计（各按键处理的统一出口）"""
        if not data:
            return
        try:
            self.serial_conn.write(data)
            self.tx_count += len(data)
            self.tx_label.config(text=f"TX: {self.tx_count} 字节")
        except Exception as e:
            self.terminal_append(f"\n[错误] 发送失败: {str(e)}\n", "error")

    def terminal_key_press(self, event):
        """终端按键处理：可打印字符按下立即发送（字符透传，与 PuTTY/minicom 一致）

        带 Control / Option / Command 修饰键的组合交给各自快捷键处理，不透传。
        """
        if not self.is_connected:
            return "break"

        if len(event.char) > 0 and event.char.isprintable():
            # 0x04=Control, 0x08=Mod1(Option), 0x10=Mod2(Command) —— 组合键不透传
            if event.state & 0x1C:
                return None
            self._terminal_send(event.char.encode('utf-8'))
            # 仅开启本地回显时显示字符（默认关闭，输入由对端回显显示）
            if self.local_echo_var.get():
                self.terminal_text.config(state=tk.NORMAL)
                self.terminal_text.insert(tk.END, event.char)
                if self.auto_scroll_var.get():
                    self.terminal_text.see(tk.END)
            return "break"

        return None

    def terminal_return(self, event):
        """终端回车处理：按所选行尾发送（默认 CR）

        与 PuTTY 一致：终端不自行插入换行或提示符，换行与提示符
        均来自对端回显。
        """
        if not self.is_connected:
            return "break"
        self._terminal_send(LINE_ENDINGS[self.line_ending_var.get()].encode('utf-8'))
        return "break"

    def terminal_backspace(self, event):
        """终端退格处理：发送 DEL（0x7F），擦除由对端终端行规程处理"""
        if not self.is_connected:
            return "break"
        self._terminal_send(b'\x7f')
        return "break"

    def terminal_send_escape(self, seq):
        """生成发送终端转义序列的按键处理器（方向键 / Home / End / Delete）"""
        def handler(event):
            if self.is_connected:
                self._terminal_send(seq)
            return "break"
        return handler

    def terminal_send_ctrl(self, byte):
        """生成发送控制字节的按键处理器（Ctrl+U / Ctrl+W / Esc）"""
        def handler(event):
            if self.is_connected:
                self._terminal_send(byte)
            return "break"
        return handler

    def terminal_ctrl_c(self, event):
        """Ctrl+C —— 按终端惯例发送 0x03 中断对端程序（复制请用 Cmd+C）"""
        if self.is_connected:
            self._terminal_send(b'\x03')
        return "break"
    def terminal_copy(self, event):
        """终端复制"""
        try:
            selected_text = self.terminal_text.get(tk.SEL_FIRST, tk.SEL_LAST)
            self.root.clipboard_clear()
            self.root.clipboard_append(selected_text)
        except tk.TclError:
            pass  # 没有选中内容
        return "break"
    
    def terminal_paste(self, event):
        """终端粘贴：立即发送剪贴板中的可打印字符（与 PuTTY 粘贴一致）"""
        if not self.is_connected:
            return "break"
        try:
            text = self.root.clipboard_get()
            # 只发送可打印字符（换行等控制符不透传，避免误执行命令）
            text = ''.join(c for c in text if c.isprintable())
            if text:
                self._terminal_send(text.encode('utf-8'))
                if self.local_echo_var.get():
                    self.terminal_text.config(state=tk.NORMAL)
                    self.terminal_text.insert(tk.END, text)
                    if self.auto_scroll_var.get():
                        self.terminal_text.see(tk.END)
        except tk.TclError:
            pass  # 剪贴板为空
        return "break"

    # ===== v1.6 新增：终端模式系统快捷键处理 =====

    def terminal_select_all(self, event):
        """Ctrl/Cmd+A —— 全选终端文本"""
        self.terminal_text.tag_add(tk.SEL, "1.0", tk.END)
        self.terminal_text.mark_set(tk.INSERT, "1.0")
        self.terminal_text.see(tk.INSERT)
        return "break"

    def terminal_cut(self, event):
        """Ctrl/Cmd+X —— 剪切选中内容到剪贴板"""
        try:
            selected_text = self.terminal_text.get(tk.SEL_FIRST, tk.SEL_LAST)
            self.root.clipboard_clear()
            self.root.clipboard_append(selected_text)
            self.terminal_text.delete(tk.SEL_FIRST, tk.SEL_LAST)
            self.terminal_text.tag_remove(tk.SEL, "1.0", tk.END)
        except tk.TclError:
            pass  # 没有选中内容
        return "break"

    def terminal_clear_screen(self, event):
        """Ctrl/Cmd+L —— 清屏（保留当前连接状态）"""
        self.terminal_text.config(state=tk.NORMAL)
        self.terminal_text.delete("1.0", tk.END)
        return "break"

    def terminal_quit(self, event):
        """Ctrl/Cmd+Q —— 退出程序"""
        # 关闭串口再退出，避免后台线程残留
        try:
            if self.is_connected:
                self.close_port()
        except Exception:
            pass
        self.root.quit()
        return "break"

    def send_data(self):
        """调试模式发送数据"""
        if not self.is_connected:
            messagebox.showwarning("警告", "请先打开串口")
            return
        
        text = self.tx_text.get("1.0", tk.END).strip()
        if not text:
            return
        
        try:
            if self.hex_tx_var.get():
                hex_list = text.split()
                data = bytes([int(h, 16) for h in hex_list])
            else:
                data = text.encode('utf-8')
            
            self.serial_conn.write(data)
            self.tx_count += len(data)
            self.tx_label.config(text=f"TX: {self.tx_count} 字节")
            
            if self.hex_tx_var.get():
                self.log_message(f"[TX HEX] {' '.join([f'{b:02X}' for b in data])}", "tx")
            else:
                self.log_message(f"[TX] {text}", "tx")
            
            # 自动发送
            if self.auto_send_var.get() and not self.auto_send_running:
                self.auto_send_running = True
                self.auto_send()
            
        except Exception as e:
            messagebox.showerror("发送失败", str(e))
            self.log_message(f"[错误] 发送失败: {str(e)}", "error")
    
    def auto_send(self):
        """自动发送"""
        if not self.auto_send_running or not self.is_connected:
            self.auto_send_running = False
            return
        
        try:
            interval = int(self.interval_entry.get())
        except:
            interval = 1000
        
        text = self.tx_text.get("1.0", tk.END).strip()
        if text:
            self.send_data()
        
        if self.auto_send_var.get() and self.is_connected:
            self.root.after(interval, self.auto_send)
        else:
            self.auto_send_running = False
    
    def log_message(self, message, msg_type="info"):
        """调试模式记录消息"""
        self.rx_text.config(state=tk.NORMAL)
        
        if self.timestamp_var.get() and msg_type in ['rx', 'tx', 'system', 'error']:
            timestamp = datetime.now().strftime("[%H:%M:%S.%f")[:-3] + "]"
            message = f"{timestamp} {message}"
        
        tag_name = msg_type
        if msg_type not in self.rx_text.tag_names():
            colors = {
                'rx': 'blue',
                'tx': 'green',
                'system': 'gray',
                'error': 'red',
                'info': 'black'
            }
            self.rx_text.tag_config(tag_name, foreground=colors.get(msg_type, 'black'))
        
        self.rx_text.insert(tk.END, message + "\n", tag_name)
        
        if self.auto_scroll_var.get():
            self.rx_text.see(tk.END)
        
        self.rx_text.config(state=tk.DISABLED)
    
    def clear_rx(self):
        """清空接收区"""
        # 清空调试模式
        self.rx_text.config(state=tk.NORMAL)
        self.rx_text.delete("1.0", tk.END)
        self.rx_text.config(state=tk.DISABLED)
        
        # 清空终端模式
        self.terminal_text.config(state=tk.NORMAL)
        self.terminal_text.delete("1.0", tk.END)
        self.terminal_text.config(state=tk.NORMAL)

    def clear_tx(self):
        """清空发送区"""
        self.tx_text.delete("1.0", tk.END)

    def clear_stats(self):
        """清空统计"""
        self.rx_count = 0
        self.tx_count = 0
        self.rx_label.config(text="RX: 0 字节")
        self.tx_label.config(text="TX: 0 字节")


def main():
    if not SERIAL_AVAILABLE:
        print("\n" + "="*50)
        print("错误: pyserial 库未安装!")
        print("请运行以下命令安装:")
        print("  pip3 install pyserial")
        print("="*50 + "\n")
    
    root = tk.Tk()
    app = SerialTool(root)
    root.mainloop()


if __name__ == "__main__":
    main()
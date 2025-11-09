"""主窗口类，负责基础窗口框架与总体布局。

包含:
1. 主窗口初始化与配置
2. 窗口布局管理（主显示区、侧边栏等）
3. 欢迎界面
4. 窗口状态管理
"""

import tkinter as tk
from tkinter import ttk

from ..components.status_bar import StatusBar
from ..components.sidebar import Sidebar
from ..components.map_panel import MapPanel
from ..components.content_area import ContentArea

class MainWindow:
    def __init__(self):
        self.root = tk.Tk()
        self._setup_window()
        self._init_components()
        
    def _setup_window(self):
        """配置主窗口基本属性"""
        self.root.title("海商 - 贸易模拟游戏")
        self.root.geometry("1280x768")
        self.root.configure(bg="#020d1b")
        
    def _init_components(self):
        """初始化主要UI组件"""
        self.content_area = ContentArea(self.root)
        self.sidebar = Sidebar(self.root) 
        self.status_bar = StatusBar(self.root)
        self.map_panel = MapPanel(self.root)

    def run(self):
        """启动主窗口循环"""
        self.root.mainloop()
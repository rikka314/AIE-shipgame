"""视图基类。为所有具体视图提供基础功能。

提供以下基础功能：
1. 统一的初始化方法
2. 统一的标题栏样式
3. 统一的错误处理
4. 统一的加载状态显示
"""

import tkinter as tk
from typing import Optional, Any, Dict

class BaseView(tk.Frame):
    """所有视图的基类"""
    
    def __init__(self, parent: tk.Widget, title: str) -> None:
        """初始化视图
        
        Args:
            parent: 父级窗口部件
            title: 视图标题
        """
        super().__init__(parent, bg="#0f172a")
        self.title = title
        self._init_view()
    
    def _init_view(self) -> None:
        """初始化视图布局"""
        # 标题栏
        self.header = tk.Frame(self, bg="#1e293b", height=50)
        self.header.pack(fill=tk.X)
        self.header.pack_propagate(False)
        
        # 标题
        tk.Label(
            self.header,
            text=self.title,
            font=("SimHei", 14, "bold"),
            fg="#f1f5f9",
            bg="#1e293b"
        ).pack(side=tk.LEFT, padx=16)
        
        # 工具栏（如果需要）
        self.toolbar = tk.Frame(self.header, bg="#1e293b")
        self.toolbar.pack(side=tk.RIGHT, padx=16)
        
        # 内容区域
        self.content = tk.Frame(self, bg="#0f172a")
        self.content.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)
    
    def show_loading(self, message: str = "加载中...") -> None:
        """显示加载状态
        
        Args:
            message: 加载提示信息
        """
        self._clear_content()
        
        loading = tk.Frame(self.content, bg="#0f172a")
        loading.place(relx=0.5, rely=0.5, anchor="center")
        
        tk.Label(
            loading,
            text="⌛",
            font=("SimHei", 36),
            fg="#38bdf8",
            bg="#0f172a"
        ).pack(pady=(0, 10))
        
        tk.Label(
            loading,
            text=message,
            font=("SimHei", 14),
            fg="#94a3b8",
            bg="#0f172a"
        ).pack()
    
    def show_error(self, title: str, message: str) -> None:
        """显示错误信息
        
        Args:
            title: 错误标题
            message: 错误详细信息
        """
        self._clear_content()
        
        error = tk.Frame(self.content, bg="#0f172a")
        error.place(relx=0.5, rely=0.5, anchor="center")
        
        tk.Label(
            error,
            text="⚠️",
            font=("SimHei", 36),
            fg="#ef4444",
            bg="#0f172a"
        ).pack(pady=(0, 10))
        
        tk.Label(
            error,
            text=title,
            font=("SimHei", 18, "bold"),
            fg="#ef4444",
            bg="#0f172a"
        ).pack(pady=(0, 15))
        
        tk.Label(
            error,
            text=message,
            font=("SimHei", 12),
            fg="#94a3b8",
            bg="#0f172a",
            wraplength=400,
            justify=tk.CENTER
        ).pack()
    
    def show_empty(self, message: str = "暂无数据") -> None:
        """显示空状态
        
        Args:
            message: 提示信息
        """
        self._clear_content()
        
        empty = tk.Frame(self.content, bg="#0f172a")
        empty.place(relx=0.5, rely=0.5, anchor="center")
        
        tk.Label(
            empty,
            text="📭",
            font=("SimHei", 36),
            fg="#64748b",
            bg="#0f172a"
        ).pack(pady=(0, 10))
        
        tk.Label(
            empty,
            text=message,
            font=("SimHei", 14),
            fg="#94a3b8",
            bg="#0f172a"
        ).pack()
    
    def _clear_content(self) -> None:
        """清空内容区域"""
        for widget in self.content.winfo_children():
            widget.destroy()
    
    def add_toolbar_button(self, text: str, command: callable, 
                          primary: bool = False) -> tk.Button:
        """添加工具栏按钮
        
        Args:
            text: 按钮文本
            command: 按钮点击回调
            primary: 是否为主要按钮
            
        Returns:
            创建的按钮部件
        """
        btn = tk.Button(
            self.toolbar,
            text=text,
            font=("SimHei", 10),
            command=command,
            bg="#38bdf8" if primary else "#334155",
            fg="#0f172a" if primary else "#e2e8f0",
            activebackground="#0ea5e9" if primary else "#475569",
            activeforeground="#0f172a" if primary else "#f8fafc",
            relief=tk.FLAT,
            padx=12,
            pady=4,
            cursor="hand2"
        )
        btn.pack(side=tk.RIGHT, padx=4)
        return btn
    
    def create_section(self, title: str, parent: Optional[tk.Widget] = None) -> tk.Frame:
        """创建带标题的内容区块
        
        Args:
            title: 区块标题
            parent: 父级容器，默认为content
            
        Returns:
            创建的Frame容器
        """
        container = tk.Frame(parent or self.content, bg="#1e293b")
        container.pack(fill=tk.X, pady=(0, 16))
        
        tk.Label(
            container,
            text=title,
            font=("SimHei", 12, "bold"),
            fg="#f1f5f9",
            bg="#1e293b"
        ).pack(anchor="w", padx=16, pady=12)
        
        content = tk.Frame(container, bg="#1e293b", padx=16, pady=(0, 16))
        content.pack(fill=tk.X)
        
        return content
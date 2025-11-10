"""状态栏视图。负责显示游戏的关键状态信息。

提供以下功能：
1. 回合数显示
2. 资源状态（金币、钻石等）
3. 研究点数显示
4. 简单的状态提示
"""

import tkinter as tk
from tkinter import ttk
from typing import Dict, Any, Optional

from .base_view import BaseView

class StatusBarView(BaseView):
    """状态栏视图"""
    
    def __init__(self, parent: tk.Widget, **kwargs: Any) -> None:
        """初始化状态栏视图
        
        Args:
            parent: 父级窗口部件
            **kwargs: 额外参数，可包含：
                - status_data: 状态数据
                - on_end_turn: 结束回合回调
                - on_save_game: 保存游戏回调
        """
        super().__init__(parent, title="⚡ 状态栏")
        
        self.status_data = kwargs.get("status_data", {})
        self.on_end_turn = kwargs.get("on_end_turn")
        self.on_save_game = kwargs.get("on_save_game")
        
        # 添加工具栏按钮
        self.add_toolbar_button(
            "💾 保存",
            command=self._handle_save,
            primary=False
        )
        
        self.add_toolbar_button(
            "⏭️ 结束回合",
            command=self._handle_end_turn,
            primary=True
        )
        
        self._init_status_display()
    
    def _init_status_display(self) -> None:
        """初始化状态显示"""
        status_frame = self.create_section("📈 状态信息")
        
        # 创建网格布局
        container = tk.Frame(status_frame, bg="#1e293b")
        container.pack(fill=tk.X, padx=16, pady=8)
        
        # 定义状态项
        status_items = [
            ("round", "🎯 回合", str),
            ("gold", "💰 金币", lambda x: f"{x:,}"),
            ("diamond", "💎 钻石", str),
            ("rp", "🔬 研究点", str),
            ("current_port", "⚓ 当前港口", str)
        ]
        
        # 创建状态显示
        self.status_labels = {}
        
        for i, (key, label, formatter) in enumerate(status_items):
            # 创建状态容器
            box = tk.Frame(container, bg="#1e293b", padx=16, pady=8)
            box.pack(side=tk.LEFT, padx=(0, 20))
            
            # 标签
            tk.Label(
                box,
                text=label,
                font=("SimHei", 10),
                fg="#94a3b8",
                bg="#1e293b"
            ).pack()
            
            # 值
            value_label = tk.Label(
                box,
                text=formatter(self.status_data.get(key, 0)),
                font=("SimHei", 14, "bold"),
                fg="#38bdf8",
                bg="#1e293b"
            )
            value_label.pack()
            
            self.status_labels[key] = (value_label, formatter)
    
    def update_status(self, status_data: Dict[str, Any]) -> None:
        """更新状态数据
        
        Args:
            status_data: 新的状态数据
        """
        self.status_data = status_data
        
        # 更新显示
        for key, (label, formatter) in self.status_labels.items():
            if key in status_data:
                label.configure(text=formatter(status_data[key]))
    
    def _handle_end_turn(self) -> None:
        """处理结束回合"""
        if self.on_end_turn:
            self.on_end_turn()
    
    def _handle_save(self) -> None:
        """处理保存游戏"""
        if self.on_save_game:
            self.on_save_game()
    
    def show_message(self, message: str, is_error: bool = False) -> None:
        """显示状态消息
        
        Args:
            message: 消息内容
            is_error: 是否为错误消息
        """
        # TODO: 实现状态消息显示
        pass
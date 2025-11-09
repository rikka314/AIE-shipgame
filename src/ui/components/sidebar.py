"""侧边栏组件。包含所有主要功能按钮。

功能列表:
1. 世界地图：查看完整的世界地图
2. 舰队管理：管理舰船状态和位置
3. 航线规划：规划船只航线
4. 装卸与转运：管理货物
5. 贸易中心：进行贸易活动
6. 行情总览：查看市场行情
7. 研究所：进行科技研发
8. 建设工坊：建设设施
9. 港口总览：查看所有港口
10. 系统菜单：系统设置
"""

import tkinter as tk
from typing import Callable, Dict, Optional

class Sidebar(tk.Frame):
    def __init__(self, parent: tk.Widget, *, on_button_click: Optional[Callable[[str], None]] = None):
        """初始化侧边栏

        Args:
            parent: 父级窗口部件
            on_button_click: 按钮点击回调函数，接收按钮命令字符串作为参数
        """
        super().__init__(
            parent,
            width=220,
            bg="#0f172a"
        )
        
        self.on_button_click = on_button_click
        self.configure(padx=16, pady=16)
        self.pack_propagate(False)
        
        # 添加标题
        tk.Label(
            self,
            text="行动菜单",
            font=("SimHei", 14, "bold"),
            fg="#e2e8f0",
            bg="#0f172a",
        ).pack(anchor="w", pady=(0, 16))
        
        self._init_buttons()
        
    def _init_buttons(self) -> None:
        """初始化所有侧边栏按钮"""
        buttons = [
            ("🗺️ 世界地图", "map", True),      # 是否为主要按钮
            ("⚓ 舰队管理", "fleet"),
            ("🗺️ 航线规划", "route"),
            ("📦 装卸与转运", "cargo"),
            ("💰 贸易中心", "trade"),
            ("📊 行情总览", "market"),
            ("🔬 研究所", "research"),
            ("🏗️ 建设工坊", "build"),
            ("🏰 港口总览", "ports"),
            ("⚙️ 系统菜单", "system")
        ]
        
        for index, button_info in enumerate(buttons):
            label, command = button_info[:2]
            is_primary = len(button_info) > 2 and button_info[2]
            self._create_sidebar_button(label, command, index, is_primary)
            
    def _create_sidebar_button(self, label: str, command: str, index: int, 
                             is_primary: bool = False) -> None:
        """创建侧边栏按钮

        Args:
            label: 按钮显示文本
            command: 按钮命令标识符
            index: 按钮序号（用于确定间距）
            is_primary: 是否为主要按钮（使用突出样式）
        """
        btn = tk.Button(
            self,
            text=label,
            font=("SimHei", 12, "bold" if is_primary else "normal"),
            width=16,
            pady=8,
            bg="#38bdf8" if is_primary else "#334155",
            fg="#0f172a" if is_primary else "#e2e8f0",
            activebackground="#0ea5e9" if is_primary else "#38bdf8",
            activeforeground="#0f172a",
            relief=tk.FLAT,
            bd=0,
            cursor="hand2",
            command=lambda cmd=command: self._handle_click(cmd)
        )
        btn.pack(fill=tk.X, pady=(16 if index == 0 else 12, 0))
        
    def _handle_click(self, command: str) -> None:
        """处理按钮点击事件

        Args:
            command: 按钮命令标识符
        """
        if self.on_button_click:
            self.on_button_click(command)
    
    def enable_all_buttons(self) -> None:
        """启用所有按钮"""
        for btn in self.winfo_children():
            if isinstance(btn, tk.Button):
                btn.configure(state=tk.NORMAL)
    
    def disable_all_buttons(self) -> None:
        """禁用所有按钮"""
        for btn in self.winfo_children():
            if isinstance(btn, tk.Button):
                btn.configure(state=tk.DISABLED)
    
    def update_button_states(self, states: Dict[str, bool]) -> None:
        """更新特定按钮的状态

        Args:
            states: 按钮状态字典，键为命令标识符，值为是否启用
        """
        for btn in self.winfo_children():
            if isinstance(btn, tk.Button):
                cmd = btn.cget('command')
                if cmd in states:
                    btn.configure(state=tk.NORMAL if states[cmd] else tk.DISABLED)
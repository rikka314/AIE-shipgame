"""状态栏组件。负责显示游戏状态信息和反馈消息。

包含:
1. 游戏信息显示（回合、金币、研究点数等）
2. 状态反馈消息
3. 结束回合按钮
4. 状态更新方法
"""

import tkinter as tk
from typing import Dict, Any

class StatusBar(tk.Frame):
    def __init__(self, parent):
        super().__init__(
            parent,
            bg="#13294b"
        )
        self._init_widgets()
        
    def _init_widgets(self):
        """初始化状态栏各个显示组件"""
        # 游戏信息区域（回合、金币等）
        self.info_frame = tk.Frame(self, bg=self["bg"], pady=4)
        self.info_frame.pack(fill=tk.X)
        
        self.game_info_label = tk.Label(
            self.info_frame,
            text="回合信息加载中，请稍候…",
            font=("SimHei", 12, "bold"),
            fg="#f1f5f9",
            bg=self["bg"],
            anchor="w",
        )
        self.game_info_label.pack(side=tk.LEFT, expand=True, fill=tk.X)
        
        # 结束回合按钮
        self.end_turn_button = tk.Button(
            self.info_frame,
            text="结束回合",
            font=("SimHei", 12, "bold"),
            width=12,
            bg="#facc15",
            fg="#0f172a",
            activebackground="#eab308",
            activeforeground="#0f172a",
            relief=tk.FLAT,
        )
        self.end_turn_button.pack(side=tk.RIGHT, padx=(12, 0))
        
        # 状态信息区域
        self.status_frame = tk.Frame(self, bg=self["bg"], pady=2)
        self.status_frame.pack(fill=tk.X)
        
        self.status_label = tk.Label(
            self.status_frame,
            text="欢迎启航，祝你一帆风顺！",
            font=("SimHei", 11),
            fg="#94a3b8",
            bg=self["bg"],
            anchor="w",
            justify=tk.LEFT,
            wraplength=680,
        )
        self.status_label.pack(fill=tk.X)
        
        # 详细状态区（金币、研究点等）
        self.detail_frame = tk.Frame(self, bg=self["bg"], pady=4)
        self.detail_frame.pack(fill=tk.X)
        
        self.gold_label = self._create_status_label("🔶 金币")
        self.gold_value = self._create_value_label("0")
        self.gold_label.pack(side=tk.LEFT, padx=(0, 4))
        self.gold_value.pack(side=tk.LEFT, padx=(0, 16))
        
        self.rp_label = self._create_status_label("💎 研究点数")
        self.rp_value = self._create_value_label("0")
        self.rp_label.pack(side=tk.LEFT, padx=(0, 4))
        self.rp_value.pack(side=tk.LEFT, padx=(0, 16))
        
        self.turn_label = self._create_status_label("🕒 回合")
        self.turn_value = self._create_value_label("1")
        self.turn_label.pack(side=tk.LEFT, padx=(0, 4))
        self.turn_value.pack(side=tk.LEFT)
        
    def _create_status_label(self, text):
        """创建状态标签"""
        return tk.Label(
            self.detail_frame,
            text=text,
            font=("SimHei", 11),
            fg="#94a3b8",
            bg=self["bg"]
        )
        
    def _create_value_label(self, text):
        """创建数值标签"""
        return tk.Label(
            self.detail_frame,
            text=text,
            font=("SimHei", 11),
            fg="#38bdf8",
            bg=self["bg"]
        )

    def set_status(self, message: str, level: str = "info") -> None:
        """设置状态信息"""
        colors = {
            "info": "#94a3b8",
            "warning": "#fbbf24",
            "error": "#f87171",
        }
        color = colors.get(level, colors["info"])
        self.status_label.configure(text=message, fg=color)
    
    def update_game_info(self, info: Dict[str, Any]) -> None:
        """更新游戏信息"""
        self.update_gold(info.get("gold", 0))
        self.update_rp(info.get("rp", 0))
        self.update_turn(info.get("round", 1))
        
        # 更新综合信息
        port_name = info.get("current_port", "航行中")
        summary = (
            f"回合 {info.get('round', 1)} · 金币 {info.get('gold', 0):,} · "
            f"钻石 {info.get('diamond', 0):,} · RP {info.get('rp', 0):,} · "
            f"当前港口 {port_name}"
        )
        self.game_info_label.configure(text=summary)
    
    def update_gold(self, value):
        """更新金币数值"""
        self.gold_value.configure(text=str(value))
        
    def update_rp(self, value):
        """更新研究点数"""
        self.rp_value.configure(text=str(value))
        
    def update_turn(self, value):
        """更新当前回合数"""
        self.turn_value.configure(text=str(value))
    
    def set_end_turn_command(self, command: callable) -> None:
        """设置结束回合按钮的回调函数"""
        self.end_turn_button.configure(command=command)
    
    def set_end_turn_state(self, state: str) -> None:
        """设置结束回合按钮的状态"""
        self.end_turn_button.configure(state=state)
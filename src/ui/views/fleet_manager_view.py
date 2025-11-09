"""舰队管理视图。负责管理和显示舰队相关信息。

提供以下功能：
1. 舰队状态概览
2. 船只位置跟踪
3. 航线规划入口
4. 船只详细信息
"""

import tkinter as tk
from tkinter import ttk
from typing import Any, Dict, List, Optional, Callable

from .base_view import BaseView

class FleetManagerView(BaseView):
    """舰队管理视图"""
    
    def __init__(self, parent: tk.Widget, **kwargs: Any) -> None:
        """初始化舰队管理视图
        
        Args:
            parent: 父级窗口部件
            **kwargs: 额外参数，可包含：
                - fleet_data: 舰队数据
                - on_route_plan: 航线规划回调
                - on_ship_select: 船只选择回调
        """
        super().__init__(parent, title="⚓ 舰队管理")
        
        self.fleet_data = kwargs.get("fleet_data", [])
        self.on_route_plan = kwargs.get("on_route_plan")
        self.on_ship_select = kwargs.get("on_ship_select")
        
        # 添加工具栏按钮
        self.add_toolbar_button(
            "✨ 刷新",
            command=self.refresh_view,
            primary=False
        )
        
        self.add_toolbar_button(
            "🗺️ 规划航线",
            command=self._handle_route_plan,
            primary=True
        )
        
        self._init_fleet_overview()
        self._init_ship_list()
    
    def _init_fleet_overview(self) -> None:
        """初始化舰队概览"""
        overview = self.create_section("📊 舰队概览")
        
        # 统计数据
        stats_frame = tk.Frame(overview, bg="#1e293b")
        stats_frame.pack(fill=tk.X, padx=16, pady=8)
        
        stats = [
            ("🚢 总船数", len(self.fleet_data)),
            ("⚓ 在港数", sum(1 for ship in self.fleet_data if ship.get("status") == "in_port")),
            ("⛵ 航行中", sum(1 for ship in self.fleet_data if ship.get("status") == "sailing"))
        ]
        
        for label, value in stats:
            stat_box = tk.Frame(stats_frame, bg="#1e293b", padx=16, pady=8)
            stat_box.pack(side=tk.LEFT, padx=(0, 20))
            
            tk.Label(
                stat_box,
                text=label,
                font=("SimHei", 10),
                fg="#94a3b8",
                bg="#1e293b"
            ).pack()
            
            tk.Label(
                stat_box,
                text=str(value),
                font=("SimHei", 16, "bold"),
                fg="#38bdf8",
                bg="#1e293b"
            ).pack()
    
    def _init_ship_list(self) -> None:
        """初始化船只列表"""
        list_frame = self.create_section("📋 船只列表")
        
        # 创建表格
        columns = ("name", "status", "location", "cargo", "route")
        self.ship_tree = ttk.Treeview(
            list_frame,
            columns=columns,
            show="headings",
            height=8
        )
        
        # 设置列标题
        headers = {
            "name": "船名",
            "status": "状态",
            "location": "当前位置",
            "cargo": "货物状态",
            "route": "航线"
        }
        
        for col, heading in headers.items():
            self.ship_tree.heading(col, text=heading)
            width = 120 if col == "cargo" else 100
            self.ship_tree.column(col, width=width, anchor="center")
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(
            list_frame,
            orient=tk.VERTICAL,
            command=self.ship_tree.yview
        )
        self.ship_tree.configure(yscrollcommand=scrollbar.set)
        
        # 布局
        self.ship_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 绑定选择事件
        self.ship_tree.bind("<<TreeviewSelect>>", self._on_ship_select)
        
        # 填充数据
        self._populate_ship_list()
    
    def _populate_ship_list(self) -> None:
        """填充船只列表数据"""
        # 清空现有数据
        for item in self.ship_tree.get_children():
            self.ship_tree.delete(item)
        
        # 添加新数据
        for ship in self.fleet_data:
            status_map = {
                "in_port": "在港",
                "sailing": "航行中",
                "loading": "装货中",
                "unloading": "卸货中"
            }
            
            values = (
                ship.get("name", "未知"),
                status_map.get(ship.get("status"), "未知"),
                ship.get("location", "未知"),
                self._format_cargo_status(ship.get("cargo", {})),
                ship.get("route", "-")
            )
            
            self.ship_tree.insert("", tk.END, values=values)
    
    def _format_cargo_status(self, cargo: Dict[str, Any]) -> str:
        """格式化货物状态显示
        
        Args:
            cargo: 货物数据字典
            
        Returns:
            格式化的货物状态字符串
        """
        total = cargo.get("total", 0)
        capacity = cargo.get("capacity", 0)
        return f"{total}/{capacity} ({(total/capacity*100 if capacity else 0):.0f}%)"
    
    def _on_ship_select(self, event: Any) -> None:
        """处理船只选择事件"""
        selection = self.ship_tree.selection()
        if selection and self.on_ship_select:
            item = self.ship_tree.item(selection[0])
            ship_name = item["values"][0]
            self.on_ship_select(ship_name)
    
    def _handle_route_plan(self) -> None:
        """处理航线规划请求"""
        if self.on_route_plan:
            self.on_route_plan()
    
    def refresh_view(self) -> None:
        """刷新视图"""
        self._init_fleet_overview()
        self._populate_ship_list()
    
    def update_data(self, fleet_data: List[Dict[str, Any]]) -> None:
        """更新舰队数据
        
        Args:
            fleet_data: 新的舰队数据
        """
        self.fleet_data = fleet_data
        self.refresh_view()
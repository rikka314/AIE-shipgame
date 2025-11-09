"""舰队管理视图，显示所有船只的状态与管理界面。

包含:
1. 船只列表(名称、状态、位置、货物、航线)
2. 详细信息显示
3. 船只操作按钮
"""

import tkinter as tk
from tkinter import ttk

class FleetManagerView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#0f172a")
        self._init_ui()
        
    def _init_ui(self):
        self._create_header()
        self._create_fleet_list()
        self._create_controls()
        
    def _create_header(self):
        """创建标题区域"""
        header = tk.Frame(self, bg="#0f172a", pady=16)
        header.pack(fill=tk.X)
        
        tk.Label(
            header,
            text="舰队概览",
            font=("SimHei", 18, "bold"),
            fg="#f8fafc",
            bg="#0f172a",
        ).pack(anchor="w", padx=20)
        
        tk.Label(
            header,
            text="查看舰船状态、载货占比与当前位置",
            font=("SimHei", 11),
            fg="#94a3b8",
            bg="#0f172a",
        ).pack(anchor="w", padx=20, pady=(4, 0))
        
    def _create_fleet_list(self):
        """创建舰队列表"""
        content = tk.Frame(self, bg="#0f172a", padx=20, pady=12)
        content.pack(fill=tk.BOTH, expand=True)
        
        columns = ("name", "status", "location", "cargo", "route")
        self.tree = ttk.Treeview(content, columns=columns, show="headings", height=10)
        
        # 设置列标题
        headings = {
            "name": "舰船",
            "status": "状态",
            "location": "当前位置",
            "cargo": "装载情况",
            "route": "航线计划"
        }
        
        for col, heading in headings.items():
            self.tree.heading(col, text=heading)
            width = 160 if col == "cargo" else 110
            self.tree.column(col, width=width, anchor="center")
            
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(content, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
    def _create_controls(self):
        """创建控制按钮区域"""
        controls = tk.Frame(self, bg="#0f172a", pady=12)
        controls.pack(fill=tk.X)
        
        buttons = [
            ("⚓ 停靠在港", self._dock_ship),
            ("📦 装卸货物", self._cargo_ops),
            ("🗺️ 设置航线", self._set_route),
            ("🔍 查看详情", self._show_details)
        ]
        
        for text, command in buttons:
            tk.Button(
                controls,
                text=text,
                font=("SimHei", 11),
                bg="#2563eb",
                fg="#ffffff",
                activebackground="#1d4ed8",
                activeforeground="#ffffff",
                padx=16,
                pady=6,
                relief=tk.FLAT,
                command=command
            ).pack(side=tk.LEFT, padx=8)
            
    def _dock_ship(self):
        """停靠船只"""
        pass
        
    def _cargo_ops(self):
        """打开装卸货物界面"""
        pass
        
    def _set_route(self):
        """设置航线"""
        pass
        
    def _show_details(self):
        """显示详细信息"""
        pass
        
    def update_fleet_list(self, fleet_data):
        """更新舰队列表数据"""
        self.tree.delete(*self.tree.get_children())
        for ship in fleet_data:
            self.tree.insert("", tk.END, values=(
                ship["name"],
                ship["status"],
                ship["location"],
                ship["cargo"],
                ship["route"]
            ))
"""航线规划视图，用于设置和管理船只航线。

包含:
1. 当前港口显示
2. 目标港口选择
3. 航线预览
4. 确认按钮
"""

import tkinter as tk
from tkinter import ttk

class RouteplannerView(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#0f172a")
        self._init_ui()
        
    def _init_ui(self):
        self._create_header()
        self._create_port_selector()
        self._create_route_preview()
        self._create_controls()
        
    def _create_header(self):
        """创建标题区域"""
        header = tk.Frame(self, bg="#0f172a", pady=16)
        header.pack(fill=tk.X)
        
        tk.Label(
            header,
            text="航线规划",
            font=("SimHei", 18, "bold"),
            fg="#f8fafc",
            bg="#0f172a",
        ).pack(anchor="w", padx=20)
        
        tk.Label(
            header,
            text="为船只规划航行路线",
            font=("SimHei", 11),
            fg="#94a3b8",
            bg="#0f172a",
        ).pack(anchor="w", padx=20, pady=(4, 0))
        
    def _create_port_selector(self):
        """创建港口选择区域"""
        selector = tk.LabelFrame(
            self,
            text=" 目的地选择 ",
            font=("SimHei", 11),
            fg="#94a3b8",
            bg="#1e293b",
            padx=16,
            pady=12
        )
        selector.pack(fill=tk.X, padx=20, pady=12)
        
        # 当前位置
        tk.Label(
            selector,
            text="当前位置：",
            font=("SimHei", 11),
            fg="#94a3b8",
            bg="#1e293b"
        ).grid(row=0, column=0, sticky="e", pady=8)
        
        self.current_port = tk.Label(
            selector,
            text="--",
            font=("SimHei", 11),
            fg="#38bdf8",
            bg="#1e293b"
        )
        self.current_port.grid(row=0, column=1, sticky="w", padx=8)
        
        # 目标港口
        tk.Label(
            selector,
            text="目标港口：",
            font=("SimHei", 11),
            fg="#94a3b8",
            bg="#1e293b"
        ).grid(row=1, column=0, sticky="e", pady=8)
        
        self.port_combo = ttk.Combobox(
            selector,
            font=("SimHei", 11),
            width=20,
            state="readonly"
        )
        self.port_combo.grid(row=1, column=1, sticky="w", padx=8)
        
    def _create_route_preview(self):
        """创建航线预览区域"""
        preview = tk.LabelFrame(
            self,
            text=" 航线预览 ",
            font=("SimHei", 11),
            fg="#94a3b8",
            bg="#1e293b",
            padx=16,
            pady=12
        )
        preview.pack(fill=tk.BOTH, expand=True, padx=20, pady=12)
        
        # 航线信息
        info_frame = tk.Frame(preview, bg="#1e293b")
        info_frame.pack(fill=tk.X, pady=8)
        
        self._add_info_item(info_frame, "预计航程：", "--", 0)
        self._add_info_item(info_frame, "预计时间：", "--", 1)
        self._add_info_item(info_frame, "燃料消耗：", "--", 2)
        
    def _add_info_item(self, parent, label, value, col):
        """添加信息项"""
        tk.Label(
            parent,
            text=label,
            font=("SimHei", 11),
            fg="#94a3b8",
            bg="#1e293b"
        ).grid(row=0, column=col*2, padx=8)
        
        tk.Label(
            parent,
            text=value,
            font=("SimHei", 11),
            fg="#38bdf8",
            bg="#1e293b"
        ).grid(row=0, column=col*2+1, padx=8)
        
    def _create_controls(self):
        """创建控制按钮区域"""
        controls = tk.Frame(self, bg="#0f172a", pady=12)
        controls.pack(fill=tk.X)
        
        tk.Button(
            controls,
            text="确认航线",
            font=("SimHei", 11),
            bg="#2563eb",
            fg="#ffffff",
            activebackground="#1d4ed8",
            activeforeground="#ffffff",
            padx=16,
            pady=6,
            relief=tk.FLAT,
            command=self._confirm_route
        ).pack(side=tk.RIGHT, padx=20)
        
    def _confirm_route(self):
        """确认航线"""
        pass
        
    def set_current_port(self, port_name):
        """设置当前港口"""
        self.current_port.configure(text=port_name)
        
    def set_available_ports(self, ports):
        """设置可选港口列表"""
        self.port_combo["values"] = ports
        
    def update_preview(self, distance, time, fuel):
        """更新航线预览信息"""
        pass
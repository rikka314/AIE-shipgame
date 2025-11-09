"""世界地图视图。负责完整地图显示和交互功能。

提供以下功能：
1. 交互式地图显示
2. 港口和船只标记
3. 多种地图查看方式
4. 实时数据更新
"""

import tkinter as tk
from typing import Optional, Dict, Any, List

from .base_view import BaseView
from ..components.map_panel import MapPanel

class WorldMapView(BaseView):
    """世界地图视图"""
    
    def __init__(self, parent: tk.Widget, **kwargs: Any) -> None:
        """初始化世界地图视图
        
        Args:
            parent: 父级窗口部件
            **kwargs: 额外参数，可包含：
                - on_map_generate: 生成地图回调
                - port_data: 港口数据
                - ship_data: 船只数据
        """
        super().__init__(parent, title="🗺️ 世界地图")
        
        self.on_map_generate = kwargs.get("on_map_generate")
        self.port_data = kwargs.get("port_data", [])
        self.ship_data = kwargs.get("ship_data", [])
        
        self._init_map_panel()
        self._init_stats_panel()
        self._update_stats()
    
    def _init_map_panel(self) -> None:
        """初始化地图面板"""
        self.map_panel = MapPanel(
            self.content,
            on_map_generate=self.on_map_generate
        )
        self.map_panel.pack(fill=tk.BOTH, expand=True)
        
    def _init_stats_panel(self) -> None:
        """初始化统计面板"""
        stats = self.create_section("📊 地图数据统计")
        
        # 创建统计数据显示
        frame = tk.Frame(stats, bg="#1e293b")
        frame.pack(fill=tk.X)
        
        self.stats_labels = {}
        
        stats_data = [
            ("ports", "📍 港口数量"),
            ("ships", "🚢 船只数量"),
            ("owned_ports", "🏠 自有港口")
        ]
        
        for i, (key, label) in enumerate(stats_data):
            container = tk.Frame(frame, bg="#1e293b", padx=20, pady=10)
            container.pack(side=tk.LEFT)
            
            tk.Label(
                container,
                text=label,
                font=("SimHei", 10),
                fg="#94a3b8",
                bg="#1e293b"
            ).pack()
            
            value_label = tk.Label(
                container,
                text="0",
                font=("SimHei", 14, "bold"),
                fg="#38bdf8",
                bg="#1e293b"
            )
            value_label.pack()
            
            self.stats_labels[key] = value_label
    
    def _update_stats(self) -> None:
        """更新统计数据"""
        stats = {
            "ports": len(self.port_data),
            "ships": len(self.ship_data),
            "owned_ports": len([p for p in self.port_data if p.get("is_owned", False)])
        }
        
        for key, value in stats.items():
            if key in self.stats_labels:
                self.stats_labels[key].configure(text=str(value))
        
        # 同步更新地图面板的统计
        self.map_panel.update_stats(stats["ports"], stats["ships"])
    
    def update_data(self, port_data: Optional[List[Dict]] = None,
                   ship_data: Optional[List[Dict]] = None) -> None:
        """更新地图数据
        
        Args:
            port_data: 新的港口数据
            ship_data: 新的船只数据
        """
        if port_data is not None:
            self.port_data = port_data
        if ship_data is not None:
            self.ship_data = ship_data
        
        self._update_stats()
        # 刷新地图
        self.map_panel.refresh_map()
    
    def destroy(self) -> None:
        """销毁视图时清理资源"""
        if hasattr(self, 'map_panel'):
            self.map_panel.destroy()
        super().destroy()
"""主内容区域组件。负责管理和切换各个功能模块的显示。

包含以下视图：
1. 欢迎界面（默认）
2. 世界地图
3. 舰队管理
4. 航线规划
5. 装卸与转运
6. 贸易中心
7. 行情总览
8. 研究所
9. 建设工坊
10. 港口总览
11. 系统菜单

每个视图都是独立的模块，由ContentArea统一管理和切换。
"""

import tkinter as tk
from typing import Optional, Dict, Any, Type, TypeVar

# 导入所有视图类
from ..views import (
    WorldMapView,
    FleetManagerView,
    RoutePlannerView,
    CargoView,
    TradeView,
    MarketView,
    ResearchView,
    BuildView,
    PortsView,
    SystemView,
    BaseView  # 所有视图的基类
)

T = TypeVar('T', bound='ContentArea')

class ContentArea(tk.Frame):
    """主内容区域组件"""
    
    def __init__(self, parent: tk.Widget) -> None:
        """初始化主内容区域"""
        super().__init__(
            parent,
            bg="#020d1b"  # 深色背景
        )
        
        # 当前显示的视图
        self.current_view: Optional[BaseView] = None
        
        # 视图映射表
        self.view_map: Dict[str, Type[BaseView]] = {
            "map": WorldMapView,
            "fleet": FleetManagerView,
            "route": RoutePlannerView,
            "cargo": CargoView,
            "trade": TradeView,
            "market": MarketView,
            "research": ResearchView,
            "build": BuildView,
            "ports": PortsView,
            "system": SystemView
        }
        
        # 显示欢迎界面
        self._show_welcome()
        
    def _clear_current_view(self) -> None:
        """清除当前视图"""
        if self.current_view:
            self.current_view.destroy()
            self.current_view = None
        
        # 清除所有子部件
        for widget in self.winfo_children():
            widget.destroy()
            
    def _show_welcome(self) -> None:
        """显示欢迎界面"""
        self._clear_current_view()
        
        # 创建欢迎界面容器
        welcome = tk.Frame(self, bg="#020d1b")
        welcome.place(relx=0.5, rely=0.5, anchor="center")
        
        # 主标题
        tk.Label(
            welcome,
            text="🚢 航海贸易游戏",
            font=("SimHei", 24, "bold"),
            fg="#38bdf8",
            bg="#020d1b"
        ).pack(pady=(0, 20))
        
        # 欢迎信息
        tk.Label(
            welcome,
            text="欢迎来到大航海时代！",
            font=("SimHei", 14),
            fg="#94a3b8",
            bg="#020d1b"
        ).pack(pady=10)
        
        # 提示框
        info_frame = tk.Frame(welcome, bg="#1e293b", padx=30, pady=20)
        info_frame.pack(pady=30)
        
        tk.Label(
            info_frame,
            text="💡 提示",
            font=("SimHei", 12, "bold"),
            fg="#f1f5f9",
            bg="#1e293b"
        ).pack(anchor="w", pady=(0, 10))
        
        tips = [
            "• 点击右侧「🗺️ 地图」查看世界地图",
            "• 使用侧边栏按钮管理舰队和贸易",
            "• 点击顶部「结束回合」推进游戏进程"
        ]
        
        for tip in tips:
            tk.Label(
                info_frame,
                text=tip,
                font=("SimHei", 11),
                fg="#cbd5e1",
                bg="#1e293b",
                anchor="w"
            ).pack(anchor="w", pady=3)
            
    def show_view(self, view_name: str, **kwargs: Any) -> None:
        """切换显示不同的功能视图

        Args:
            view_name: 视图名称（与view_map中的键对应）
            **kwargs: 传递给视图的额外参数
        """
        self._clear_current_view()
        
        # 获取对应的视图类
        view_class = self.view_map.get(view_name)
        
        if view_class:
            try:
                # 创建视图实例
                self.current_view = view_class(self, **kwargs)
                self.current_view.pack(fill=tk.BOTH, expand=True)
            except Exception as e:
                self.show_error(
                    "视图加载失败",
                    f"无法加载 {view_name} 视图：{str(e)}"
                )
        else:
            # 如果没有对应的视图，回到欢迎界面
            self._show_welcome()
            
    def show_error(self, title: str, message: str) -> None:
        """显示错误信息

        Args:
            title: 错误标题
            message: 错误详细信息
        """
        self._clear_current_view()
        
        # 创建错误信息容器
        error = tk.Frame(self, bg="#0f172a")
        error.place(relx=0.5, rely=0.5, anchor="center")
        
        # 错误图标和标题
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
        
        # 错误信息
        tk.Label(
            error,
            text=message,
            font=("SimHei", 12),
            fg="#94a3b8",
            bg="#0f172a",
            wraplength=400,
            justify=tk.CENTER
        ).pack()
        
        # 返回按钮
        tk.Button(
            error,
            text="返回主页",
            font=("SimHei", 12),
            command=self._show_welcome,
            bg="#334155",
            fg="#e2e8f0",
            activebackground="#475569",
            activeforeground="#f8fafc",
            relief=tk.FLAT,
            padx=20,
            pady=8
        ).pack(pady=30)
    
    def show_loading(self, message: str = "加载中...") -> None:
        """显示加载提示

        Args:
            message: 加载提示信息
        """
        self._clear_current_view()
        
        loading = tk.Frame(self, bg="#0f172a")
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
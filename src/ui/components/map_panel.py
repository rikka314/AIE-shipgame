"""地图面板组件。处理世界地图的显示与交互。

提供以下功能：
1. 交互式地图视图 
2. 地图控制按钮（浏览器/独立窗口）
3. 地图状态显示（港口数/船只数）
4. 折叠/展开功能
5. 各种地图标记（港口、船只等）的展示
"""

import os
import sys
import webbrowser
import subprocess
from pathlib import Path
import tkinter as tk
from typing import Callable, Optional, Dict, Any

class MapPanel(tk.Frame):
    """世界地图面板组件"""
    
    def __init__(self, parent: tk.Widget, *, 
                 on_map_generate: Optional[Callable[[], Path]] = None) -> None:
        """初始化地图面板
        
        Args:
            parent: 父级窗口部件
            on_map_generate: 生成地图HTML文件的回调函数
        """
        super().__init__(
            parent,
            bg="#0f172a"
        )
        
        self.map_visible = False
        self.on_map_generate = on_map_generate
        self.map_path: Optional[Path] = None
        
        self._init_header()
        self._init_content()
        
    def _init_header(self) -> None:
        """初始化标题栏"""
        self.header = tk.Frame(self, bg="#1e293b", height=40)
        self.header.pack(fill=tk.X)
        self.header.pack_propagate(False)
        
        # 切换按钮
        self.toggle_btn = tk.Button(
            self.header,
            text="▼ 世界地图（点击展开）",
            font=("SimHei", 11, "bold"),
            bg="#1e293b",
            fg="#f1f5f9",
            activebackground="#334155",
            activeforeground="#f1f5f9",
            relief=tk.FLAT,
            cursor="hand2",
            command=self.toggle_map
        )
        self.toggle_btn.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 按钮组
        btn_frame = tk.Frame(self.header, bg="#1e293b")
        btn_frame.pack(side=tk.RIGHT, padx=10)
        
        # 添加控制按钮
        controls = [
            ("🔄 刷新", "#10b981", self.refresh_map),
            ("🌐 浏览器", "#3b82f6", self._open_in_browser),
            ("🗺️ 独立窗口", "#22c55e", self._open_in_viewer)
        ]
        
        for text, color, command in controls:
            self._add_control_button(btn_frame, text, color, command)
        
    def _init_content(self) -> None:
        """初始化地图内容区域"""
        self.content = tk.Frame(self, bg="#0f172a")
        
        # 提示信息
        info_frame = tk.Frame(self.content, bg="#0f172a")
        info_frame.pack(expand=True, pady=50)
        
        tk.Label(
            info_frame,
            text="🗺️ 世界地图（Folium 交互式）",
            font=("SimHei", 14, "bold"),
            fg="#38bdf8",
            bg="#0f172a"
        ).pack(pady=10)
        
        tk.Label(
            info_frame,
            text="由于技术限制，交互式地图需要在独立窗口或浏览器中查看\n"
                 "点击上方按钮打开完整的可交互世界地图",
            font=("SimHei", 10),
            fg="#94a3b8",
            bg="#0f172a",
            justify=tk.CENTER
        ).pack(pady=10)
        
        # 统计数据
        stats_frame = tk.Frame(info_frame, bg="#1e293b", padx=20, pady=15)
        stats_frame.pack(pady=20)
        
        self.port_count = self._create_stat_widget(stats_frame, "📍 港口数量", 0, 0)
        self.ship_count = self._create_stat_widget(stats_frame, "🚢 船只数量", 0, 1)
        
    def _add_control_button(self, parent: tk.Widget, text: str, color: str, 
                          command: Callable[[], None]) -> None:
        """添加控制按钮
        
        Args:
            parent: 父级容器
            text: 按钮文本
            color: 按钮颜色
            command: 按钮点击回调
        """
        tk.Button(
            parent,
            text=text,
            font=("SimHei", 9),
            bg=color,
            fg="white",
            activebackground=color,
            activeforeground="white",
            relief=tk.FLAT,
            padx=8,
            pady=4,
            cursor="hand2",
            command=command
        ).pack(side=tk.LEFT, padx=2)
        
    def _create_stat_widget(self, parent: tk.Widget, label: str, 
                          row: int, col: int) -> tk.Label:
        """创建统计数据显示组件
        
        Args:
            parent: 父级容器
            label: 标签文本
            row: 行号
            col: 列号
            
        Returns:
            显示数值的Label部件
        """
        tk.Label(
            parent,
            text=label,
            font=("SimHei", 10),
            fg="#94a3b8",
            bg="#1e293b"
        ).grid(row=row, column=col, padx=20, pady=5)
        
        value_label = tk.Label(
            parent,
            text="0",
            font=("SimHei", 16, "bold"),
            fg="#38bdf8" if col == 0 else "#10b981",
            bg="#1e293b"
        )
        value_label.grid(row=row + 1, column=col, padx=20, pady=5)
        return value_label
        
    def toggle_map(self) -> None:
        """切换地图显示状态"""
        if self.map_visible:
            self.content.pack_forget()
            self.toggle_btn.configure(text="▼ 世界地图（点击展开）")
        else:
            self.content.pack(fill=tk.BOTH, expand=True)
            self.toggle_btn.configure(text="▲ 世界地图（点击折叠）")
        self.map_visible = not self.map_visible
    
    def refresh_map(self) -> None:
        """刷新地图数据"""
        try:
            if self.on_map_generate:
                self.map_path = self.on_map_generate()
                # 如果地图当前处于打开状态，重新打开以显示新数据
                if hasattr(self, '_map_viewer_process'):
                    self._open_in_viewer()
        except Exception as e:
            self._show_error(f"地图刷新失败: {str(e)}")
        
    def _open_in_browser(self) -> None:
        """在浏览器中打开地图"""
        try:
            if self.map_path is None and self.on_map_generate:
                self.map_path = self.on_map_generate()
            if self.map_path and self.map_path.exists():
                webbrowser.open(self.map_path.as_uri())
            else:
                raise FileNotFoundError("地图文件不存在")
        except Exception as e:
            self._show_error(f"无法在浏览器中打开地图: {str(e)}")
        
    def _open_in_viewer(self) -> None:
        """在独立窗口中打开地图"""
        try:
            if self.map_path is None and self.on_map_generate:
                self.map_path = self.on_map_generate()
                
            if not self.map_path or not self.map_path.exists():
                raise FileNotFoundError("地图文件不存在")
                
            viewer_script = Path(__file__).parent.parent / "map_viewer.py"
            if not viewer_script.exists():
                raise FileNotFoundError("找不到地图查看器脚本")
                
            # 关闭已存在的查看器进程
            if hasattr(self, '_map_viewer_process'):
                try:
                    self._map_viewer_process.terminate()
                except:
                    pass
                
            # 启动新的查看器进程
            self._map_viewer_process = subprocess.Popen(
                [sys.executable, str(viewer_script), str(self.map_path)],
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )
        except Exception as e:
            self._show_error(f"无法打开独立地图窗口: {str(e)}")
            
    def _show_error(self, message: str) -> None:
        """显示错误消息"""
        tk.messagebox.showerror("地图错误", message)
        
    def update_stats(self, port_count: int, ship_count: int) -> None:
        """更新统计数据
        
        Args:
            port_count: 港口数量
            ship_count: 船只数量
        """
        self.port_count.configure(text=str(port_count))
        self.ship_count.configure(text=str(ship_count))
    
    def destroy(self) -> None:
        """销毁组件时关闭地图查看器"""
        if hasattr(self, '_map_viewer_process'):
            try:
                self._map_viewer_process.terminate()
            except:
                pass
        super().destroy()
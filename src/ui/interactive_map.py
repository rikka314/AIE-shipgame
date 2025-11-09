# -*- coding: utf-8 -*-
"""
交互式地图组件（增强版 Canvas）
完全兼容原 MapCanvas，保持相同的坐标系统和交互逻辑
直接嵌入在主界面中，无需独立窗口
"""
import tkinter as tk
from typing import Any, Callable, Dict, List, Optional, Tuple

PortCallback = Callable[[Dict[str, Any]], None]
ShipCallback = Callable[[Dict[str, Any]], None]


class InteractiveMap(tk.Canvas):
    """增强版地图画布，完全兼容 MapCanvas，直接嵌入主界面"""

    def __init__(
        self,
        master: tk.Widget,
        width: int = 860,
        height: int = 560,
        *,
        world_size: Tuple[float, float] = (780.0, 460.0),
        on_port_click: Optional[PortCallback] = None,
        on_ship_click: Optional[ShipCallback] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            master,
            width=width,
            height=height,
            bg="#020d1b",
            highlightthickness=0,
            **kwargs,
        )
        self.world_width, self.world_height = world_size
        self.scale = 1.0
        self.min_scale = 0.45
        self.max_scale = 3.5
        self.offset_x = 0.0
        self.offset_y = 0.0
        self.viewport_width = width
        self.viewport_height = height
        self._initialized_view = False

        self.ports: List[Dict[str, Any]] = []
        self.port_lookup: Dict[str, Dict[str, Any]] = {}
        self.ships: List[Dict[str, Any]] = []
        self.ship_lookup: Dict[str, Dict[str, Any]] = {}
        self.tracked_ship_id: Optional[str] = None

        self.on_port_click: PortCallback = on_port_click or (lambda info: None)
        self.on_ship_click: ShipCallback = on_ship_click or (lambda info: None)

        self._drag_start: Optional[Tuple[float, float]] = None
        self._drag_origin: Optional[Tuple[float, float]] = None

        # 大陆形状数据（虚拟坐标）
        self._continents = [
            [(80, 280), (170, 220), (320, 210), (400, 280), (300, 360), (140, 340)],
            [(420, 220), (500, 160), (620, 170), (660, 230), (610, 320), (500, 300)],
            [(300, 360), (360, 380), (430, 440), (360, 470), (280, 420)],
        ]

        # 事件绑定
        self.bind("<Configure>", self._on_configure)
        self.bind("<ButtonPress-1>", self._on_drag_start)
        self.bind("<B1-Motion>", self._on_drag_move)
        self.bind("<ButtonRelease-1>", self._on_drag_end)
        self.bind("<MouseWheel>", self._on_mousewheel)
        self.bind("<Button-4>", self._on_mousewheel)  # Linux scroll up
        self.bind("<Button-5>", self._on_mousewheel)  # Linux scroll down

        self._redraw()

    # ===== 数据接口 =====
    
    def set_ports(self, ports: List[Dict[str, Any]]) -> None:
        """设置港口数据"""
        self.ports = ports
        self.port_lookup = {item["id"]: item for item in ports}
        self._redraw()

    def set_ships(self, ships: List[Dict[str, Any]]) -> None:
        """设置船只数据"""
        self.ships = ships
        self.ship_lookup = {item["id"]: item for item in ships}
        self._redraw()

    def set_tracked_ship(self, ship_id: Optional[str]) -> None:
        """设置追踪的船只"""
        self.tracked_ship_id = ship_id
        self._redraw()

    def clear_tracked_ship(self) -> None:
        """清除追踪"""
        self.tracked_ship_id = None
        self._redraw()

    def focus_on_port(self, port_id: str) -> None:
        """聚焦到港口"""
        port = self.port_lookup.get(port_id)
        if not port:
            return
        self._center_on_world_point(port["x"], port["y"])
        self._redraw()

    def focus_on_ship(self, ship_id: str, *, track: bool = False) -> None:
        """聚焦到船只"""
        ship = self.ship_lookup.get(ship_id)
        if not ship:
            return
        self._center_on_world_point(ship["x"], ship["y"])
        if track:
            self.tracked_ship_id = ship_id
        self._redraw()

    # ===== 事件处理 =====
    
    def _on_configure(self, event: tk.Event) -> None:
        """窗口大小变化"""
        self.viewport_width = event.width
        self.viewport_height = event.height
        if not self._initialized_view:
            self._center_map()
            self._initialized_view = True
        self._redraw()

    def _on_drag_start(self, event: tk.Event) -> None:
        """开始拖动"""
        tags = self.gettags("current")
        if tags and any(tag.startswith("port:") or tag.startswith("ship:") for tag in tags):
            self._drag_start = None
            self._drag_origin = None
            return
        self._drag_start = (event.x, event.y)
        self._drag_origin = (self.offset_x, self.offset_y)

    def _on_drag_move(self, event: tk.Event) -> None:
        """拖动中"""
        if not self._drag_start or not self._drag_origin:
            return
        start_x, start_y = self._drag_start
        origin_x, origin_y = self._drag_origin
        dx = event.x - start_x
        dy = event.y - start_y
        self.offset_x = origin_x + dx
        self.offset_y = origin_y + dy
        self._redraw()

    def _on_drag_end(self, _event: tk.Event) -> None:
        """结束拖动"""
        self._drag_start = None
        self._drag_origin = None

    def _on_mousewheel(self, event: tk.Event) -> None:
        """鼠标滚轮缩放"""
        if event.delta == 0 and getattr(event, "num", None) is None:
            return
        direction = 0
        if hasattr(event, "delta") and event.delta:
            direction = 1 if event.delta > 0 else -1
        elif getattr(event, "num", None) in (4, 5):
            direction = 1 if event.num == 4 else -1
        if direction == 0:
            return

        factor = 1.1 if direction > 0 else 0.9
        new_scale = max(self.min_scale, min(self.max_scale, self.scale * factor))
        if new_scale == self.scale:
            return

        mouse_x = event.x
        mouse_y = event.y
        world_x = (mouse_x - self.offset_x) / self.scale
        world_y = (mouse_y - self.offset_y) / self.scale

        self.scale = new_scale
        self.offset_x = mouse_x - world_x * self.scale
        self.offset_y = mouse_y - world_y * self.scale
        self._redraw()

    # ===== 绘制逻辑 =====
    
    def _redraw(self) -> None:
        """重绘整个地图"""
        self.delete("all")
        self._draw_background()
        self._draw_graticule()
        self._draw_continents()
        self._draw_ports()
        self._draw_ships()

    def _draw_background(self) -> None:
        """绘制背景"""
        self.create_rectangle(
            0,
            0,
            self.viewport_width,
            self.viewport_height,
            fill="#031830",
            outline="",
        )

    def _draw_graticule(self) -> None:
        """绘制网格线"""
        step = 120
        for x in range(0, int(self.world_width) + 1, step):
            cx0, cy0 = self._world_to_canvas(x, 0)
            cx1, cy1 = self._world_to_canvas(x, self.world_height)
            self.create_line(cx0, cy0, cx1, cy1, fill="#0a2748", width=1)
        for y in range(0, int(self.world_height) + 1, step):
            cx0, cy0 = self._world_to_canvas(0, y)
            cx1, cy1 = self._world_to_canvas(self.world_width, y)
            self.create_line(cx0, cy0, cx1, cy1, fill="#0a2748", width=1)

    def _draw_continents(self) -> None:
        """绘制大陆"""
        for shape in self._continents:
            points: List[float] = []
            for x, y in shape:
                cx, cy = self._world_to_canvas(x, y)
                points.extend([cx, cy])
            self.create_polygon(
                *points,
                fill="#123d70",
                outline="#0f2f55",
                width=2,
            )

    def _draw_ports(self) -> None:
        """绘制港口标记"""
        for port in self.ports:
            cx, cy = self._world_to_canvas(port["x"], port["y"])
            radius = 9
            fill = "#38bdf8" if port.get("is_owned") else "#4ade80"
            if port.get("type") == 3:
                fill = "#facc15"
            outline = "#0f172a"

            marker = self.create_oval(
                cx - radius,
                cy - radius,
                cx + radius,
                cy + radius,
                fill=fill,
                outline=outline,
                width=2,
                tags=("port", f"port:{port['id']}", "interactive"),
            )
            self.tag_bind(marker, "<Button-1>", lambda _e, pid=port["id"]: self._handle_port_click(pid))

            font_size = max(8, int(10 * self.scale))
            label = self.create_text(
                cx,
                cy - radius - 6,
                text=port["name"],
                font=("SimHei", font_size),
                fill="#e2e8f0",
                tags=("port-label",),
            )
            if self.scale < 0.8:
                self.itemconfigure(label, state="hidden")

    def _draw_ships(self) -> None:
        """绘制船只标记"""
        for ship in self.ships:
            cx, cy = self._world_to_canvas(ship["x"], ship["y"])
            base_radius = 7
            is_tracked = ship["id"] == self.tracked_ship_id
            radius = base_radius + (3 if is_tracked else 0)

            fill = "#38bdf8" if ship.get("owner_type") == "player" else "#fb923c"
            outline = "#0f172a"
            marker = self.create_oval(
                cx - radius,
                cy - radius,
                cx + radius,
                cy + radius,
                fill=fill,
                outline=outline,
                width=2,
                tags=("ship", f"ship:{ship['id']}", "interactive"),
            )
            self.tag_bind(marker, "<Button-1>", lambda _e, sid=ship["id"]: self._handle_ship_click(sid))

            if is_tracked:
                self.create_oval(
                    cx - radius - 4,
                    cy - radius - 4,
                    cx + radius + 4,
                    cy + radius + 4,
                    outline="#facc15",
                    width=2,
                )

    # ===== 回调处理 =====
    
    def _handle_port_click(self, port_id: str) -> None:
        """港口点击处理"""
        port = self.port_lookup.get(port_id)
        if port:
            self.on_port_click(port)

    def _handle_ship_click(self, ship_id: str) -> None:
        """船只点击处理"""
        ship = self.ship_lookup.get(ship_id)
        if ship:
            self.on_ship_click(ship)

    # ===== 工具函数 =====
    
    def _world_to_canvas(self, x: float, y: float) -> Tuple[float, float]:
        """世界坐标转画布坐标"""
        return (x * self.scale) + self.offset_x, (y * self.scale) + self.offset_y

    def _center_on_world_point(self, x: float, y: float) -> None:
        """居中到指定世界坐标"""
        self.offset_x = (self.viewport_width / 2) - (x * self.scale)
        self.offset_y = (self.viewport_height / 2) - (y * self.scale)

    def _center_map(self) -> None:
        """居中显示地图"""
        self.offset_x = (self.viewport_width - self.world_width * self.scale) / 2
        self.offset_y = (self.viewport_height - self.world_height * self.scale) / 2

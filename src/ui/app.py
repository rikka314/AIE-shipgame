# -*- coding: utf-8 -*-
import json
import math
import time
import tkinter as tk
from collections import defaultdict
from pathlib import Path
from tkinter import messagebox, ttk
from typing import Any, Dict, List, Optional

from src.config.constants import DEFAULT_SAVE_NAME, HERO_SELECTIONS, SHIP_CARGO_LIMIT
from src.config.parameters import load_default_global_parameters
from src.models.cargo import Cargo
from src.models.port import Port
from src.services.generators import create_player_state, create_ports, create_ship
from src.services.persistence import (
    delete_save,
    list_saved_games,
    load_game_state,
    save_exists,
    save_game_state,
)
from src.ui.map_canvas import MapCanvas


class GameGUI:
    """主界面控制器，负责呈现与调度所有交互。"""

    def __init__(self) -> None:
        # Window setup
        self.root = tk.Tk()
        self.root.title("航海贸易游戏")
        self.root.geometry("1000x750")
        self.root.configure(bg="#0f172a")
        self.root.resizable(True, True)
        self.fullscreen = True
        self.root.attributes("-fullscreen", True)
        self.root.bind("<F11>", self.toggle_fullscreen)
        self.root.bind("<Escape>", self.exit_fullscreen)

        # Session state
        self.current_save: str | None = None
        self.selected_mode: str = "单人冒险"
        self.selected_mode: str = "单人冒险"
        self.hero_index: int = 0
        self.is_new_save: bool = False
        self.param_store = load_default_global_parameters()
        self.current_save_data: Dict[str, Any] = {}

        self.ports = create_ports()
        self.ship = create_ship(self.ports[0])
        self.selected_start_port: Port | None = self.ship.current_port
        self.player_data = create_player_state()
        self.player_data.setdefault("rp", 120)
        self.player_data.setdefault("research_point", self.player_data["rp"])
        self.player_data.setdefault("sail_speed", 14.0)

        self.ship_route: Dict[str, Any] = {"status": "idle"}

        self.map_widget: MapCanvas | None = None
        self.status_message: str = ""
        self.status_level: str = "info"
        self.trade_status_var: tk.StringVar | None = None
        self.trade_status_label: tk.Label | None = None
        self.active_top_tab: str = "port"
        self.top_tab_content: tk.Frame | None = None
        self.top_tab_buttons: dict[str, tk.Button] = {}
        self.main_container: tk.Frame | None = None
        self.owned_port_names: set[str] = set()
        self.ai_fleets: List[Dict[str, Any]] = []
        self.tracked_ship_id: Optional[str] = None
        self.status_summary_label: tk.Label | None = None
        self.status_feedback_label: tk.Label | None = None
        self.end_turn_button: tk.Button | None = None
        self.turn_summary_window: tk.Toplevel | None = None
        self.last_turn_summary: dict[str, Any] | None = None
        self.route_planner_prefill: Optional[str] = None
        self.trade_port_prefill: Optional[str] = None
        self.port_storages: dict[str, List[Cargo]] = defaultdict(list)
        self.active_orders: List[Dict[str, Any]] = []
        self.order_counter: int = 0
        self.market_reference = self._load_market_reference()
        self.goods_catalog = self._load_goods_catalog()
        self.research_topics = self._load_research_topics()
        self.research_levels: dict[str, int] = {topic["id"]: 0 for topic in self.research_topics}
        self.research_queue: List[Dict[str, Any]] = []
        self.build_projects = self._load_build_projects()
        self.build_queue: List[Dict[str, Any]] = []
        self.ORDER_STATUS_PENDING = "待交付"
        self.ORDER_STATUS_DELIVERED = "已到货"
        self.ORDER_STATUS_CANCELLED = "已取消"
        self.order_prepay_ratio = float(self.param_store.get("orders", "prepay_ratio", 0.5))
        self.order_penalty_ratio = float(self.param_store.get("orders", "penalty_ratio", 1.0 / 3.0))
        self.remote_sale_requirement = self.param_store.get("orders", "remote_sale_requirement", "ship_present")
        self.permit_latency_turns = int(self.param_store.get("orders", "permit_latency_turns", 1))

        port_economy = self.param_store.group("port_economy")
        storage_cfg: Dict[str, Any] | None = None
        dock_cfg: Dict[str, Any] | None = None
        if port_economy:
            storage_def = port_economy.parameters.get("foreign_storage_fee")
            dock_def = port_economy.parameters.get("foreign_dock_fee_rates")
            storage_cfg = storage_def.value if storage_def else None
            dock_cfg = dock_def.value if dock_def else None

        base_storage = 0.02
        if isinstance(storage_cfg, dict):
            base_storage = float(storage_cfg.get("base_rate", base_storage))
        self.foreign_storage_fee_per_item = base_storage

        dock_fee_default = 6.0
        if isinstance(dock_cfg, dict):
            dock_fee_default = float(dock_cfg.get("medium", dock_cfg.get("light", dock_cfg.get("heavy", dock_fee_default))))
        self.foreign_dock_fee = dock_fee_default


        self._update_owned_ports(self.ship.current_port)

        self.ensure_test_save()
        self.show_start_page()
        self.root.mainloop()

    def set_status(self, message: str, level: str = "info") -> None:
        self.status_message = message
        self.status_level = level
        self._apply_status_feedback()
        self.update_status_header()

    def _apply_status_feedback(self) -> None:
        if not self.status_feedback_label:
            return
        color_map = {
            "info": "#94a3b8",
            "warning": "#fbbf24",
            "error": "#f87171",
        }
        color = color_map.get(self.status_level, "#94a3b8")
        self.status_feedback_label.configure(text=self.status_message, fg=color)

    def update_status_header(self) -> None:
        if not self.status_summary_label:
            return
        round_no = self.player_data.get("round", 1)
        gold = self.player_data.get("gold", 0)
        diamond = self.player_data.get("diamond", 0)
        rp = self.player_data.get("rp", 0)
        port_name = self.ship.current_port.name if self.ship.current_port else "航行中"
        summary = (
            f"回合 {round_no} · 金币 {gold:,} · 钻石 {diamond:,} · RP {rp:,} · 当前港口 {port_name}"
        )
        self.status_summary_label.configure(text=summary)

    def update_trade_status(self, message: str, level: str = "info") -> None:
        if not self.trade_status_var or not self.trade_status_label:
            return
        colors = {
            "info": ("#dcedc8", "#1b5e20"),
            "warning": ("#ffe0b2", "#e65100"),
            "error": ("#ffcdd2", "#c62828"),
        }
        bg, fg = colors.get(level, colors["info"])
        self.trade_status_var.set(message)
        self.trade_status_label.configure(bg=bg, fg=fg)
    def toggle_fullscreen(self, _event=None) -> None:
        """Toggle fullscreen mode using F11."""
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)
        if not self.fullscreen:
            self.root.state("zoomed")

    def exit_fullscreen(self, _event=None) -> None:
        """Exit fullscreen mode when Escape is pressed."""
        if not self.fullscreen:
            return
        self.fullscreen = False
        self.root.attributes("-fullscreen", False)
        self.root.state("zoomed")


    # 通用工具 -----------------------------------------------------------------
    def clear_all_widgets(self) -> None:
        for widget in self.root.winfo_children():
            widget.destroy()
        # Reset cached widget references so stale Tk handles are not reused
        self.status_feedback_label = None
        self.status_summary_label = None
        self.trade_status_label = None
        self.trade_status_var = None

    def show_main_interface(self) -> None:
        """渲染主界面骨架：顶部信息 + 地图区 + 右侧操作栏。"""
        self.clear_all_widgets()
        self.root.configure(bg="#0f172a")
        self.top_tab_content = None
        self.top_tab_buttons.clear()
        self.map_widget = None

        self.main_container = tk.Frame(self.root, bg="#0f172a")
        self.main_container.pack(fill=tk.BOTH, expand=True)

        top_wrapper = tk.Frame(self.main_container, bg="#13294b")
        top_wrapper.pack(fill=tk.X, padx=24, pady=(24, 12))
        self._build_top_info_bar(top_wrapper)

        body_frame = tk.Frame(self.main_container, bg="#0f172a")
        body_frame.pack(fill=tk.BOTH, expand=True, padx=24, pady=(0, 24))

        map_frame = tk.Frame(body_frame, bg="#020d1b")
        map_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 12))
        map_frame.pack_propagate(False)
        self.map_widget = MapCanvas(
            map_frame,
            width=760,
            height=520,
            on_port_click=self.open_port_card,
            on_ship_click=self.open_ship_card,
        )
        self.map_widget.pack(fill=tk.BOTH, expand=True)
        self.refresh_map_view()

        sidebar = tk.Frame(body_frame, bg="#13294b", width=220, padx=16, pady=16)
        sidebar.pack(side=tk.RIGHT, fill=tk.Y)
        sidebar.pack_propagate(False)
        tk.Label(
            sidebar,
            text="行动菜单",
            font=("SimHei", 14, "bold"),
            fg="#e2e8f0",
            bg="#13294b",
        ).pack(anchor="w")
        self._build_sidebar_buttons(sidebar)

    def _build_top_info_bar(self, container: tk.Frame) -> None:
        header_frame = tk.Frame(container, bg=container["bg"], pady=4)
        header_frame.pack(fill=tk.X)
        self.status_summary_label = tk.Label(
            header_frame,
            text="回合信息加载中，请稍候…",
            font=("SimHei", 12, "bold"),
            fg="#f1f5f9",
            bg=container["bg"],
            anchor="w",
        )
        self.status_summary_label.pack(side=tk.LEFT, expand=True, fill=tk.X)

        self.end_turn_button = tk.Button(
            header_frame,
            text="结束回合",
            font=("SimHei", 12, "bold"),
            width=12,
            command=self.end_turn,
            bg="#facc15",
            fg="#0f172a",
            activebackground="#eab308",
            activeforeground="#0f172a",
            relief=tk.FLAT,
        )
        self.end_turn_button.pack(side=tk.RIGHT, padx=(12, 0))

        message_frame = tk.Frame(container, bg=container["bg"], pady=2)
        message_frame.pack(fill=tk.X)
        self.status_feedback_label = tk.Label(
            message_frame,
            text="欢迎启航，祝你一帆风顺！",
            font=("SimHei", 11),
            fg="#94a3b8",
            bg=container["bg"],
            anchor="w",
            justify=tk.LEFT,
            wraplength=680,
        )
        self.status_feedback_label.pack(fill=tk.X)

        tabs_frame = tk.Frame(container, bg=container["bg"])
        tabs_frame.pack(fill=tk.X, pady=(12, 0))
        self.top_tab_buttons.clear()
        tab_defs = [
            ("port", "港口"),
            ("trade", "贸易"),
            ("market", "行情"),
        ]
        for key, label in tab_defs:
            btn = tk.Button(
                tabs_frame,
                text=label,
                font=("SimHei", 12, "bold"),
                bd=0,
                relief=tk.FLAT,
                padx=16,
                pady=6,
                command=lambda k=key: self.switch_top_info_tab(k),
                bg="#1e293b",
                fg="#cbd5f5",
                activebackground="#38bdf8",
                activeforeground="#0f172a",
            )
            btn.pack(side=tk.LEFT, padx=(0, 8))
            self.top_tab_buttons[key] = btn

        if self.top_tab_content is not None:
            self.top_tab_content.destroy()
        self.top_tab_content = tk.Frame(container, bg="#10243e", padx=16, pady=12)
        self.top_tab_content.pack(fill=tk.X, pady=(12, 0))
        self.switch_top_info_tab(self.active_top_tab)
        self.update_status_header()
        self._apply_status_feedback()

    def end_turn(self) -> None:
        if self.end_turn_button:
            self.end_turn_button.configure(state=tk.DISABLED)
        try:
            summary = self._simulate_turn()
            self._apply_turn_results(summary)
            self.refresh_map_view()
            self.update_status_header()
            self._show_turn_summary(summary)
        except Exception as exc:
            if self.end_turn_button:
                self.end_turn_button.configure(state=tk.NORMAL)
            raise exc

    def switch_top_info_tab(self, tab_key: str) -> None:
        tabs = {"port", "trade", "market"}
        if tab_key not in tabs:
            tab_key = "port"
        self.active_top_tab = tab_key

        for key, btn in self.top_tab_buttons.items():
            if key == tab_key:
                btn.configure(bg="#38bdf8", fg="#0f172a")
            else:
                btn.configure(bg="#1e293b", fg="#cbd5f5")

        if not self.top_tab_content:
            return

        for child in self.top_tab_content.winfo_children():
            child.destroy()

        renderers = {
            "port": self._render_port_info_tab,
            "trade": self._render_trade_info_tab,
            "market": self._render_market_info_tab,
        }
        renderer = renderers.get(tab_key)
        if renderer:
            renderer()


    def _render_port_info_tab(self) -> None:
        frame = self.top_tab_content
        frame.configure(bg="#10243e")
        current_port = self.ship.current_port
        if not current_port:
            tk.Label(
                frame,
                text="当前无停靠港口，舰队位于航行状态",
                font=("SimHei", 12),
                fg="#f8fafc",
                bg=frame["bg"],
                anchor="w",
            ).pack(fill=tk.X)
            return

        type_map = {1: "基地", 2: "贸易", 3: "暗港"}
        owned_flag = "自有港口" if current_port.name in self.owned_port_names else "外港"

        header = tk.Frame(frame, bg=frame["bg"], pady=4)
        header.pack(fill=tk.X)
        tk.Label(
            header,
            text=f"{current_port.name}",
            font=("SimHei", 13, "bold"),
            fg="#f8fafc",
            bg=frame["bg"],
            anchor="w",
        ).pack(anchor="w")
        tk.Label(
            header,
            text=f"{current_port.country} · {type_map.get(current_port.type, '港口')} · {owned_flag}",
            font=("SimHei", 11),
            fg="#94a3b8",
            bg=frame["bg"],
            anchor="w",
        ).pack(anchor="w", pady=(2, 0))

        stats = tk.Frame(frame, bg=frame["bg"], pady=6)
        stats.pack(fill=tk.X)

        storage = self._get_port_storage(current_port.name)
        storage_count = len(storage)
        storage_preview = ", ".join(cargo.name for cargo in storage[:3]) or ""
        if storage_count > 3:
            storage_preview += ""

        ship_status = "在航" if self.ship_route.get("status") == "locked" else "在港"
        cargo_status = self._collect_player_ships()[0]["cargo"]

        tk.Label(
            stats,
            text=f"船队状态：{ship_status} 船舱负载：{cargo_status}",
            font=("SimHei", 11),
            fg="#e2e8f0",
            bg=frame["bg"],
            anchor="w",
        ).pack(anchor="w")
        tk.Label(
            stats,
            text=f"港口仓储：{storage_count} 样例：{storage_preview}",
            font=("SimHei", 11),
            fg="#e2e8f0",
            bg=frame["bg"],
            anchor="w",
        ).pack(anchor="w")

        owned_ports = ", ".join(sorted(self.owned_port_names)) if self.owned_port_names else ""
        tk.Label(
            stats,
            text=f"己方港口：{owned_ports}",
            font=("SimHei", 11),
            fg="#94a3b8",
            bg=frame["bg"],
            anchor="w",
        ).pack(anchor="w", pady=(2, 0))

    def _render_trade_info_tab(self) -> None:
        frame = self.top_tab_content
        frame.configure(bg="#10243e")

        summary = tk.Frame(frame, bg=frame["bg"], pady=4)
        summary.pack(fill=tk.X)

        total_orders = len(self.active_orders)
        pending_orders = sum(1 for o in self.active_orders if o.get("status") == "待交")
        arrived_orders = sum(1 for o in self.active_orders if o.get("status") == "已到")
        cancelled_orders = sum(1 for o in self.active_orders if o.get("status") == "已取")

        tk.Label(
            summary,
            text=f"在途订单：{pending_orders} 已到货：{arrived_orders} 已取消：{cancelled_orders} 合计：{total_orders}",
            font=("SimHei", 11),
            fg="#e2e8f0",
            bg=frame["bg"],
            anchor="w",
        ).pack(anchor="w")

        ship_cargo = len(self.ship.current_cargo)
        warehouses = sum(len(items) for items in self.port_storages.values())
        tk.Label(
            summary,
            text=f"船舱货物：{ship_cargo} 港口仓库：{warehouses} ",
            font=("SimHei", 11),
            fg="#e2e8f0",
            bg=frame["bg"],
            anchor="w",
        ).pack(anchor="w", pady=(2, 0))

        if self.active_orders:
            preview = tk.Frame(frame, bg=frame["bg"], pady=4)
            preview.pack(fill=tk.X)
            tk.Label(
                preview,
                text="最近订单：",
                font=("SimHei", 11, "bold"),
                fg="#f8fafc",
                bg=frame["bg"],
                anchor="w",
            ).pack(anchor="w")
            for order in self.active_orders[:3]:
                desc = (
                    f"#{order['id']} {order['goods_name']} x{order['quantity']} {order['port_name']}"
                    f" 状态：{order['status']}"
                )
                tk.Label(
                    preview,
                    text=desc,
                    font=("SimHei", 11),
                    fg="#e2e8f0",
                    bg=frame["bg"],
                    anchor="w",
                ).pack(anchor="w")
            if total_orders > 3:
                tk.Label(
                    preview,
                    text="…",
                    font=("SimHei", 11),
                    fg="#94a3b8",
                    bg=frame["bg"],
                    anchor="w",
                ).pack(anchor="w")
        else:
            tk.Label(
                frame,
                text="尚未签订任何订单，可通过右侧“贸易”按钮创建",
                font=("SimHei", 11),
                fg="#94a3b8",
                bg=frame["bg"],
                anchor="w",
            ).pack(anchor="w", pady=(4, 0))

    def _render_market_info_tab(self) -> None:
        frame = self.top_tab_content
        frame.configure(bg="#10243e")

        if not self.market_reference:
            tk.Label(
                frame,
                text="尚无行情数据，请稍后再试",
                font=("SimHei", 12),
                fg="#f8fafc",
                bg=frame["bg"],
                anchor="w",
            ).pack(fill=tk.X)
            return

        goods_ids = list(self.market_reference.keys())
        goods_ids.sort()
        header = tk.Frame(frame, bg=frame["bg"], pady=4)
        header.pack(fill=tk.X)
        tk.Label(
            header,
            text=f"已跟踪商品：{len(goods_ids)} ",
            font=("SimHei", 11, "bold"),
            fg="#f8fafc",
            bg=frame["bg"],
            anchor="w",
        ).pack(anchor="w")
        tk.Label(
            header,
            text="价格即时影响下一回合供给，注意跨港套利窗口",
            font=("SimHei", 11),
            fg="#94a3b8",
            bg=frame["bg"],
            anchor="w",
        ).pack(anchor="w")

        grid = tk.Frame(frame, bg=frame["bg"], pady=6)
        grid.pack(fill=tk.X)

        top_goods = goods_ids[:3]
        for gid in top_goods:
            data = self.market_reference.get(gid, {})
            name = self.goods_catalog.get(gid, {}).get("name", {}).get("zh_cn", gid)
            base_price = float(data.get("base_price", 0.0))
            injection = float(data.get("injection_baseline", 0.0))
            demand = float(data.get("demand_baseline", 0.0))
            row = tk.Frame(grid, bg=frame["bg"])
            row.pack(fill=tk.X)
            tk.Label(
                row,
                text=f"{name} 基准{base_price:.2f} 注入 {injection:.1f} 需{demand:.1f}",
                font=("SimHei", 11),
                fg="#e2e8f0",
                bg=frame["bg"],
                anchor="w",
            ).pack(anchor="w")

        if len(goods_ids) > 3:
            tk.Label(
                frame,
                text="…",
                font=("SimHei", 11),
                fg="#94a3b8",
                bg=frame["bg"],
                anchor="w",
            ).pack(anchor="w", pady=(2, 0))
    def _build_sidebar_buttons(self, parent: tk.Frame) -> None:
        buttons = [
            ("舰队 Fleet", self.open_fleet_manager),
            ("航线 Route", self.open_route_planner_placeholder),
            ("装卸 Cargo", self.open_cargo_ops_placeholder),
            ("贸易 Trade", self.open_trade_center_placeholder),
            ("行情 Market", self.open_market_overview_placeholder),
            ("研究 Research", self.open_research_lab_placeholder),
            ("建设 Build", self.open_build_workshop_placeholder),
            ("港口 Ports", self.open_ports_directory_placeholder),
            ("系统 System", self.open_system_menu_placeholder),
        ]
        for index, (label, handler) in enumerate(buttons):
            tk.Button(
                parent,
                text=label,
                font=("SimHei", 12),
                width=16,
                pady=8,
                command=handler,
                bg="#334155",
                fg="#e2e8f0",
                activebackground="#38bdf8",
                activeforeground="#0f172a",
                relief=tk.FLAT,
                bd=0,
            ).pack(fill=tk.X, pady=(16 if index == 0 else 12, 0))

    def _open_placeholder_window(self, title: str) -> None:
        win = tk.Toplevel(self.root)
        win.title(title)
        win.geometry("420x260")
        win.configure(bg="#0f172a")

        tk.Label(
            win,
            text=f"{title}\n功能建设中，敬请期待",
            font=("SimHei", 14, "bold"),
            bg="#0f172a",
            fg="#e2e8f0",
            justify=tk.CENTER,
        ).pack(expand=True, fill=tk.BOTH, padx=24, pady=(36, 12))

        tk.Button(
            win,
            text="关闭",
            font=("SimHei", 12),
            width=12,
            command=win.destroy,
            bg="#38bdf8",
            fg="#0f172a",
            activebackground="#0ea5e9",
            activeforeground="#0f172a",
            relief=tk.FLAT,
        ).pack(pady=(0, 24))

    def open_fleet_manager(self) -> None:
        self._show_fleet_manager_window()

    def open_route_planner_placeholder(self) -> None:
        self._show_route_planner_window()

    def open_cargo_ops_placeholder(self) -> None:
        self._show_cargo_operations_window()

    def open_trade_center_placeholder(self) -> None:
        self._show_trade_center_window()

    def open_market_overview_placeholder(self) -> None:
        self._show_market_overview_window()

    def open_research_lab_placeholder(self) -> None:
        self._show_research_lab_window()

    def open_build_workshop_placeholder(self) -> None:
        self._show_build_workshop_window()

    def open_ports_directory_placeholder(self) -> None:
        self._show_ports_directory_window()

    def open_system_menu_placeholder(self) -> None:
        self._show_system_menu_window()

    # 地图与实体呈-----------------------------------------------------------
    def _show_fleet_manager_window(self) -> None:
        win = tk.Toplevel(self.root)
        win.title("舰队管理")
        win.geometry("560x460")
        win.configure(bg="#0f172a")

        header = tk.Frame(win, bg="#0f172a", pady=16)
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
        tk.Label(
            header,
            text="提示：当回合出售的货量会影响下一回合的市场供给与定价",
            font=("SimHei", 10),
            fg="#facc15",
            bg="#0f172a",
        ).pack(anchor="w", padx=20, pady=(2, 0))

        content = tk.Frame(win, bg="#0f172a", padx=20, pady=12)
        content.pack(fill=tk.BOTH, expand=True)

        columns = ("name", "status", "location", "cargo", "route")
        tree = ttk.Treeview(content, columns=columns, show="headings", height=10)
        headings = {
            "name": "舰船",
            "status": "状",
            "location": "当前位置",
            "cargo": "装载情况",
            "route": "航线计划",
        }
        for key, label in headings.items():
            tree.heading(key, text=label)
            tree.column(key, anchor="center", stretch=True, width=110 if key != "cargo" else 160)
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = tk.Scrollbar(content, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        def populate() -> None:
            for item in tree.get_children():
                tree.delete(item)
            for ship_info in self._collect_player_ships():
                tree.insert(
                    "",
                    tk.END,
                    values=(
                        ship_info["name"],
                        ship_info["status"],
                        ship_info["location"],
                        ship_info["cargo"],
                        ship_info["route"],
                    ),
                )

        populate()

        footer = tk.Frame(win, bg="#0f172a", pady=12)
        footer.pack(fill=tk.X)
        tk.Button(
            footer,
            text="规划航线",
            font=("SimHei", 12),
            width=12,
            command=lambda: [win.lift(), self.open_route_planner_placeholder()],
            bg="#38bdf8",
            fg="#0f172a",
            activebackground="#0ea5e9",
            activeforeground="#0f172a",
            relief=tk.FLAT,
        ).pack(side=tk.LEFT, padx=(20, 0))
        tk.Button(
            footer,
            text="刷新",
            font=("SimHei", 12),
            width=10,
            command=lambda: [populate(), self.refresh_map_view()],
            bg="#334155",
            fg="#e2e8f0",
            activebackground="#1e293b",
            activeforeground="#e2e8f0",
            relief=tk.FLAT,
        ).pack(side=tk.RIGHT, padx=(0, 20))

    def _show_route_planner_window(self) -> None:
        current_port = self.ship.current_port
        if current_port is None:
            messagebox.showwarning("无法规划航线", "当前舰队没有停靠港口，暂无法规划航线")
            return

        available_ports = [port for port in self.ports if port.name != current_port.name]
        if not available_ports:
            messagebox.showinfo("航线规划", "地图中没有可选的目的港口")
            return

        default_destination = self.route_planner_prefill if self.route_planner_prefill in {p.name for p in available_ports} else available_ports[0].name
        self.route_planner_prefill = None

        win = tk.Toplevel(self.root)
        win.title("航线规划")
        win.geometry("480x360")
        win.configure(bg="#0f172a")

        header = tk.Frame(win, bg="#0f172a", pady=16)
        header.pack(fill=tk.X)
        tk.Label(
            header,
            text=f"当前港口：{current_port.name}",
            font=("SimHei", 14, "bold"),
            fg="#f8fafc",
            bg="#0f172a",
        ).pack(anchor="w", padx=20)

        if self.ship_route.get("status") == "locked":
            tk.Label(
                header,
                text=f"航线锁定：{self.ship_route.get('origin')} {self.ship_route.get('destination')}（剩{self.ship_route.get('eta', 0)} 回合",
                font=("SimHei", 11),
                fg="#fbbf24",
                bg="#0f172a",
            ).pack(anchor="w", padx=20, pady=(6, 0))

        form = tk.Frame(win, bg="#0f172a", padx=20, pady=12)
        form.pack(fill=tk.BOTH, expand=True)

        tk.Label(form, text="选择目的港：", font=("SimHei", 12), fg="#e2e8f0", bg="#0f172a").grid(row=0, column=0, sticky="w")
        dest_var = tk.StringVar(value=default_destination)
        dest_combo = ttk.Combobox(
            form,
            textvariable=dest_var,
            values=[port.name for port in available_ports],
            state="readonly",
        )
        dest_combo.grid(row=0, column=1, padx=(8, 0), sticky="ew")
        form.grid_columnconfigure(1, weight=1)

        info_var = tk.StringVar(value="请选择目的港口")
        info_label = tk.Label(form, textvariable=info_var, font=("SimHei", 11), fg="#94a3b8", bg="#0f172a")
        info_label.grid(row=1, column=0, columnspan=2, pady=(10, 0), sticky="w")

        action_frame = tk.Frame(win, bg="#0f172a", pady=12)
        action_frame.pack(fill=tk.X)

        confirm_btn = tk.Button(
            action_frame,
            text="确认航线",
            font=("SimHei", 12),
            width=12,
            bg="#38bdf8",
            fg="#0f172a",
            activebackground="#0ea5e9",
            activeforeground="#0f172a",
            relief=tk.FLAT,
        )
        confirm_btn.pack(side=tk.LEFT, padx=(20, 0))

        if self.ship_route.get("status") == "locked":
            tk.Button(
                action_frame,
                text="标记抵达",
                font=("SimHei", 12),
                width=12,
                command=lambda: [self._complete_current_route(), win.destroy()],
                bg="#34d399",
                fg="#062b1f",
                activebackground="#059669",
                activeforeground="#ecfdf5",
                relief=tk.FLAT,
            ).pack(side=tk.RIGHT, padx=(0, 20))

        def update_summary(*_args: Any) -> None:
            dest_name = dest_var.get()
            dest_port = self._find_port_by_name(dest_name)
            if not dest_port or dest_port.name == current_port.name:
                info_var.set("请选择与当前港口不同的目的地")
                return
            distance = self._compute_distance(current_port, dest_port)
            speed = max(1.0, float(self.player_data.get("sail_speed", 12.0)))
            eta = max(1, math.ceil(distance / speed))
            info_var.set(f"航程{distance:.1f} DU，预{eta} 回合抵达")
            confirm_btn.configure(state=tk.NORMAL)

        def confirm_route() -> None:
            if self.ship_route.get("status") == "locked":
                messagebox.showinfo("航线锁定", "当前航线正在执行，需到港后再规划。")
                return
            dest_name = dest_var.get()
            dest_port = self._find_port_by_name(dest_name)
            if not dest_port or dest_port.name == current_port.name:
                messagebox.showwarning("无效目标", "请选择与当前港口不同的目的港口")
                return
            distance = self._compute_distance(current_port, dest_port)
            speed = max(1.0, float(self.player_data.get("sail_speed", 12.0)))
            eta = max(1, math.ceil(distance / speed))
            self.ship_route = {
                "status": "locked",
                "origin": current_port.name,
                "destination": dest_port.name,
                "distance": distance,
                "speed": speed,
                "eta": eta,
            }
            self.set_status(f"航线已锁定：{current_port.name} {dest_port.name}，预{eta} 回合抵达", "info")
            win.destroy()
            self.refresh_map_view()

        confirm_btn.configure(command=confirm_route)
        if self.ship_route.get("status") == "locked":
            confirm_btn.configure(state=tk.DISABLED)

        update_summary()
        dest_var.trace_add("write", update_summary)

    def _complete_current_route(self) -> None:
        if self.ship_route.get("status") != "locked":
            return
        dest_name = self.ship_route.get("destination")
        dest_port = self._find_port_by_name(dest_name)
        if dest_port:
            self.ship.current_port = dest_port
            self.set_status(f"已抵{dest_port.name}", "info")
        else:
            self.set_status("航线已清除", "warning")
        self.ship_route = {"status": "idle"}
        self.refresh_map_view()

    def refresh_map_view(self) -> None:
        if not self.map_widget:
            return
        port_markers = [
            {
                "id": port.name,
                "name": port.name,
                "country": port.country,
                "type": port.type,
                "x": float(port.pos[0]),
                "y": float(port.pos[1]),
                "is_owned": port.name in self.owned_port_names,
                "description": port.desc,
            }
            for port in self.ports
        ]
        ship_markers = self._build_ship_markers()
        self.map_widget.set_ports(port_markers)
        self.map_widget.set_ships(ship_markers)
        self.map_widget.set_tracked_ship(self.tracked_ship_id)

    def _build_ship_markers(self) -> List[Dict[str, Any]]:
        markers: List[Dict[str, Any]] = []
        if self.ship.current_port:
            px, py = self.ship.current_port.pos
            markers.append(
                {
                    "id": "player-flagship",
                    "name": self.selected_hero or "旗舰",
                    "owner": self.selected_hero or "玩家",
                    "owner_type": "player",
                    "x": float(px),
                    "y": float(py),
                    "port_name": self.ship.current_port.name,
                    "status": "停泊",
                }
            )

        offsets = [(18, -14), (-18, -10), (14, 12), (-14, 14), (0, 24)]
        for idx, fleet in enumerate(self.ai_fleets):
            port = self._find_port_by_name(fleet.get("port_name"))
            if not port:
                continue
            base_x, base_y = port.pos
            dx, dy = offsets[idx % len(offsets)]
            markers.append(
                {
                    "id": fleet["id"],
                    "name": fleet["name"],
                    "owner": fleet.get("name"),
                    "owner_type": fleet.get("owner_type", "ai"),
                    "x": float(base_x + dx),
                    "y": float(base_y + dy),
                    "port_name": port.name,
                    "status": "停泊",
                }
            )
        return markers

    def open_port_card(self, port_info: Dict[str, Any]) -> None:
        win = tk.Toplevel(self.root)
        win.title(f"{port_info['name']} - 港口详情")
        win.geometry("360x320")
        win.configure(bg="#0f172a")

        type_label = {1: "基地", 2: "贸易", 3: "暗港"}.get(port_info.get("type"), "未知类型")
        owned_mark = "自有港口" if port_info.get("is_owned") else "外港"

        header = tk.Frame(win, bg="#0f172a", pady=18)
        header.pack(fill=tk.X)
        tk.Label(
            header,
            text=port_info["name"],
            font=("SimHei", 18, "bold"),
            fg="#f8fafc",
            bg="#0f172a",
        ).pack()
        tk.Label(
            header,
            text=f"{port_info.get('country', '未知')} · {type_label} · {owned_mark}",
            font=("SimHei", 12),
            fg="#94a3b8",
            bg="#0f172a",
        ).pack(pady=(6, 0))

        body = tk.Frame(win, bg="#0f172a", padx=24)
        body.pack(fill=tk.BOTH, expand=True)
        tk.Label(
            body,
            text=port_info.get("description", "暂无描述"),
            font=("SimHei", 12),
            fg="#cbd5f5",
            bg="#0f172a",
            wraplength=300,
            justify=tk.LEFT,
        ).pack(anchor="w", pady=(0, 16))

        tk.Button(
            body,
            text="定位到地",
            font=("SimHei", 12),
            width=14,
            command=lambda: self._focus_port_on_map(port_info["id"], win),
            bg="#38bdf8",
            fg="#0f172a",
            activebackground="#0ea5e9",
            activeforeground="#0f172a",
            relief=tk.FLAT,
        ).pack(anchor="w", pady=(0, 8))

        if port_info.get("is_owned"):
            tk.Button(
                body,
                text="打开装卸面板",
                font=("SimHei", 12),
                width=14,
                command=self.open_cargo_ops_placeholder,
                bg="#34d399",
                fg="#062b1f",
                activebackground="#059669",
                activeforeground="#ecfdf5",
                relief=tk.FLAT,
            ).pack(anchor="w", pady=(0, 8))

        tk.Button(
            body,
            text="关闭",
            font=("SimHei", 12),
            width=12,
            command=win.destroy,
            bg="#1e293b",
            fg="#cbd5f5",
            activebackground="#475569",
            activeforeground="#f8fafc",
            relief=tk.FLAT,
        ).pack(anchor="e", pady=(24, 0))

    def open_ship_card(self, ship_info: Dict[str, Any]) -> None:
        win = tk.Toplevel(self.root)
        win.title(f"{ship_info['name']} - 船只详情")
        win.geometry("360x300")
        win.configure(bg="#0f172a")

        owner_type_label = {"player": "玩家舰队", "ai": "AI 舰队", "npc": "NPC 船只"}.get(
            ship_info.get("owner_type"), "未知阵营"
        )
        header = tk.Frame(win, bg="#0f172a", pady=18)
        header.pack(fill=tk.X)
        tk.Label(
            header,
            text=ship_info["name"],
            font=("SimHei", 18, "bold"),
            fg="#f8fafc",
            bg="#0f172a",
        ).pack()
        tk.Label(
            header,
            text=f"{owner_type_label} · 当前{ship_info.get('status', '未知状态')}",
            font=("SimHei", 12),
            fg="#94a3b8",
            bg="#0f172a",
        ).pack(pady=(6, 0))

        body = tk.Frame(win, bg="#0f172a", padx=24)
        body.pack(fill=tk.BOTH, expand=True)
        tk.Label(
            body,
            text=f"所属：{ship_info.get('owner', '未知')}",
            font=("SimHei", 12),
            fg="#cbd5f5",
            bg="#0f172a",
        ).pack(anchor="w", pady=(0, 8))
        tk.Label(
            body,
            text=f"位置：{ship_info.get('port_name', '未知港口')}",
            font=("SimHei", 12),
            fg="#cbd5f5",
            bg="#0f172a",
        ).pack(anchor="w", pady=(0, 8))

        actions = tk.Frame(body, bg="#0f172a")
        actions.pack(anchor="w", pady=(8, 16))

        tk.Button(
            actions,
            text="定位到地",
            font=("SimHei", 12),
            width=12,
            command=lambda: self._focus_ship_on_map(ship_info["id"]),
            bg="#38bdf8",
            fg="#0f172a",
            activebackground="#0ea5e9",
            activeforeground="#0f172a",
            relief=tk.FLAT,
        ).pack(side=tk.LEFT, padx=(0, 12))

        track_text = "取消跟踪" if self.tracked_ship_id == ship_info["id"] else "跟踪此船"
        tk.Button(
            actions,
            text=track_text,
            font=("SimHei", 12),
            width=12,
            command=lambda: self._toggle_ship_tracking(ship_info["id"]),
            bg="#34d399" if self.tracked_ship_id != ship_info["id"] else "#ef4444",
            fg="#062b1f" if self.tracked_ship_id != ship_info["id"] else "#f8fafc",
            activebackground="#059669" if self.tracked_ship_id != ship_info["id"] else "#dc2626",
            activeforeground="#ecfdf5",
            relief=tk.FLAT,
        ).pack(side=tk.LEFT)

        tk.Button(
            body,
            text="关闭",
            font=("SimHei", 12),
            width=12,
            command=win.destroy,
            bg="#1e293b",
            fg="#cbd5f5",
            activebackground="#475569",
            activeforeground="#f8fafc",
            relief=tk.FLAT,
        ).pack(anchor="e")

    def _focus_port_on_map(self, port_id: str, win: Optional[tk.Toplevel] = None) -> None:
        if self.map_widget:
            self.map_widget.focus_on_port(port_id)
        if win:
            win.lift()

    def _focus_ship_on_map(self, ship_id: str) -> None:
        if self.map_widget:
            self.map_widget.focus_on_ship(ship_id, track=False)

    def _toggle_ship_tracking(self, ship_id: str) -> None:
        if self.tracked_ship_id == ship_id:
            self.tracked_ship_id = None
            if self.map_widget:
                self.map_widget.clear_tracked_ship()
        else:
            self.tracked_ship_id = ship_id
            if self.map_widget:
                self.map_widget.focus_on_ship(ship_id, track=True)
        self.refresh_map_view()

    def _can_sell_in_port(self, port: Port) -> bool:
        if port.name in self.owned_port_names:
            return True
        if self.remote_sale_requirement != "ship_present":
            return True
        return bool(self.ship.current_port and self.ship.current_port.name == port.name)

    def _update_owned_ports(self, primary_port: Optional[Port]) -> None:
        self.owned_port_names = set()
        if primary_port:
            self.owned_port_names.add(primary_port.name)
        self.ai_fleets = self._seed_ai_fleets(primary_port)

    def _collect_player_ships(self) -> List[Dict[str, str]]:
        ships: List[Dict[str, str]] = []
        capacity_total = SHIP_CARGO_LIMIT["max_normal"] + SHIP_CARGO_LIMIT["max_forbidden"]
        normal = sum(1 for c in self.ship.current_cargo if c.type == 0)
        forbidden = sum(1 for c in self.ship.current_cargo if c.type == 1)

        if self.ship_route.get("status") == "locked":
            status = "在航"
            location = f"前往 {self.ship_route.get('destination')}"
            route_desc = f"{self.ship_route.get('origin')} {self.ship_route.get('destination')}（剩{self.ship_route.get('eta', 0)} 回合"
        else:
            status = "在港" if self.ship.current_port else "离港"
            location = self.ship.current_port.name if self.ship.current_port else "航行"
            route_desc = "-"

        ships.append(
            {
                "name": self.selected_hero or "旗舰",
                "status": status,
                "location": location,
                "cargo": f"{len(self.ship.current_cargo)}/{capacity_total} {normal}/{SHIP_CARGO_LIMIT['max_normal']} {forbidden}/{SHIP_CARGO_LIMIT['max_forbidden']}",
                "route": route_desc,
            }
        )
        return ships

    def _compute_distance(self, origin: Port, destination: Port) -> float:
        dx = float(destination.pos[0]) - float(origin.pos[0])
        dy = float(destination.pos[1]) - float(origin.pos[1])
        return math.sqrt(dx * dx + dy * dy)

    def _get_port_storage(self, port_name: str) -> List[Cargo]:
        return self.port_storages.setdefault(port_name, [])

    def _resolve_config_path(self, relative: str) -> Path:
        base = Path(__file__).resolve().parents[2]
        return base / Path(relative)

    def _load_market_reference(self) -> Dict[str, Dict[str, Any]]:
        path = self._resolve_config_path("src/config/economy/market_catalog.json")
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        goods: Dict[str, Dict[str, Any]] = {}
        for item in data.get("goods", []):
            goods_id = item.get("goods_id")
            if goods_id:
                goods[goods_id] = item
        return goods

    def _load_goods_catalog(self) -> Dict[str, Dict[str, Any]]:
        path = self._resolve_config_path("src/config/economy/goods_catalog.json")
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        return {item["id"]: item for item in data.get("goods", []) if "id" in item}

    def _load_research_topics(self) -> List[Dict[str, Any]]:
        path = self._resolve_config_path("src/config/research/research_catalog.json")
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return []
        return data.get("topics", [])

    def _load_build_projects(self) -> List[Dict[str, Any]]:
        return [
            {
                "id": "upgrade_warehouse",
                "name": "仓库扩容",
                "cost_wu": 12,
                "cost_gold": 160,
                "benefit": "+80 VU 仓容",
                "notes": "提升当前港口仓储容量",
            },
            {
                "id": "expand_dock",
                "name": "码头扩容",
                "cost_wu": 10,
                "cost_gold": 200,
                "benefit": "+1 免费停靠上限",
                "notes": "提升自有港口免费停泊船只数量上限",
            },
            {
                "id": "research_lab",
                "name": "研究所升级",
                "cost_wu": 8,
                "cost_gold": 120,
                "benefit": "+1 并行研究槽位",
                "notes": "丰富研究设施，提高并行研究能力",
            },
            {
                "id": "build_ship",
                "name": "建造新",
                "cost_wu": 18,
                "cost_gold": 420,
                "benefit": "新增一艘基础货船",
                "notes": "获取额外船只以扩充航线能力",
            },
        ]

    def _seed_ai_fleets(self, primary_port: Optional[Port]) -> List[Dict[str, Any]]:
        fleets: List[Dict[str, Any]] = []
        for idx, port in enumerate(self.ports):
            if primary_port and port.name == primary_port.name:
                continue
            fleets.append(
                {
                    "id": f"ai-fleet-{idx + 1}",
                    "name": f"AI 船队 {idx + 1}",
                    "port_name": port.name,
                    "owner_type": "ai",
                }
            )
        return fleets

    def _simulate_turn(self) -> Dict[str, Any]:
        current_round = int(self.player_data.get("round", 1))
        summary: Dict[str, Any] = {
            "current_round": current_round,
            "next_round": current_round + 1,
            "research": [],
            "build": [],
            "orders": [],
            "voyages": [],
            "cargo": [],
            "market": [],
            "financial_events": [],
        }

        if self.research_queue:
            for record in self.research_queue[-5:]:
                summary["research"].append(f"[{record.get('timestamp', '--:--:--')}] {record.get('message', '')}")
        else:
            summary["research"].append("本回合研究记录暂无更新")

        build_speed = 4
        completed_projects: List[Dict[str, Any]] = []
        for project in list(self.build_queue):
            project.setdefault("remaining", project.get("cost_wu", 0))
            remaining_before = project["remaining"]
            work = min(build_speed, project["remaining"])
            project["remaining"] = max(0, project["remaining"] - build_speed)
            summary["build"].append(
                f"{project['name']} 施工进度 +{work} WU，剩{project['remaining']} WU"
            )
            if project["remaining"] <= 0:
                effect_msg = self._apply_build_effect(project)
                if effect_msg:
                    summary["build"].append(effect_msg)
                completed_projects.append(project)
        if not self.build_queue and not completed_projects:
            summary["build"].append("本回合没有新的建设进度")
        for project in completed_projects:
            if project in self.build_queue:
                self.build_queue.remove(project)

        delivered_orders: List[Dict[str, Any]] = []
        for order in self.active_orders:
            status = order.get("status", "待交")
            if status == self.ORDER_STATUS_PENDING:
                if order.get("turns_remaining") is None:
                    order["turns_remaining"] = order.get("lead_time", 0)
                if order["turns_remaining"] > 0:
                    order["turns_remaining"] -= 1
                if order["turns_remaining"] <= 0:
                    order["status"] = self.ORDER_STATUS_DELIVERED
                    order["turns_remaining"] = 0
                    order["permit_status"] = "已结"
                    order["delivered_round"] = current_round
                    delivered_orders.append(order)
                    cargo = self._create_cargo_from_order(order)
                    storage = self._get_port_storage(order["port_name"])
                    storage.append(cargo)
                    summary["orders"].append(
                        f"订单 #{order['id']}（{order['goods_name']} x{order['quantity']}）已送达 {order['port_name']}，货物已入库"
                    )
                    summary["cargo"].append(
                        f"{order['port_name']} 仓库新增 {order['goods_name']} 批次"
                    )
                else:
                    summary["orders"].append(
                        f"订单 #{order['id']} 正在生产，距离交付还{order['turns_remaining']} 回合"
                    )
            elif status == "已取":
                summary["orders"].append(
                    f"订单 #{order['id']} 已取消，留存违约信息供复盘"
                )
            elif status == "已到":
                summary["orders"].append(
                    f"订单 #{order['id']} 已在 {order['port_name']} 入库，可在贸易模块处理"
                )

        if not summary["orders"]:
            summary["orders"].append("本回合无订单进展变动")

        if self.ship_route.get("status") == "locked":
            self.ship_route.setdefault("eta", max(1, self.ship_route.get("eta", 0)))
            self.ship_route["eta"] = max(0, self.ship_route["eta"] - 1)
            destination = self.ship_route.get("destination")
            if self.ship_route["eta"] <= 0:
                dest_port = self._find_port_by_name(destination)
                if dest_port:
                    self.ship.current_port = dest_port
                    summary["voyages"].append(f"旗舰抵达 {dest_port.name}")
                else:
                    summary["voyages"].append("旗舰航程结束")
                self.ship_route = {"status": "idle"}
            else:
                summary["voyages"].append(
                    f"旗舰正前往 {destination}，剩{self.ship_route['eta']} 回合抵达"
                )
        else:
            summary["voyages"].append("本回合旗舰未执行航行任务")
        if not summary["voyages"]:
            summary["voyages"].append("本回合舰队状态保持不变")

        if not summary["cargo"]:
            summary["cargo"].append("本回合未发生新的仓储或货物流转事件")

        if self.market_reference:
            goods_ids = sorted(self.market_reference.keys())
            summary["market"].append(
                f"跟踪 {len(goods_ids)} 种商品，价格将在下一回合根据供需重新评估"
            )
        else:
            summary["market"].append("尚无市场参考数据")
        summary['market'].append('当回合售出的货物会计入下一回合的供给基数')
        if not summary["market"]:
            summary["market"].append("本回合暂无行情记录")

        financial_events: List[Dict[str, Any]] = []
        total_storage_fee = 0
        for port_name, items in self.port_storages.items():
            if port_name and port_name not in self.owned_port_names and items:
                fee = len(items) * self.foreign_storage_fee_per_item
                if fee:
                    total_storage_fee += fee
                    financial_events.append(
                        {
                            "label": f"{port_name} 仓储",
                            "amount": -fee,
                            "currency": "gold",
                        }
                    )
        dock_fee = 0
        if self.ship.current_port and self.ship.current_port.name not in self.owned_port_names:
            dock_fee = self.foreign_dock_fee
            financial_events.append(
                {
                    "label": f"{self.ship.current_port.name} 停泊",
                    "amount": -dock_fee,
                    "currency": "gold",
                }
            )

        summary["financial_events"] = financial_events
        net_gold = sum(ev["amount"] for ev in financial_events if ev["currency"] == "gold")
        net_diamond = sum(ev["amount"] for ev in financial_events if ev["currency"] == "diamond")
        summary["financial_net"] = {"gold": net_gold, "diamond": net_diamond}
        financial_lines: List[str] = []
        for ev in financial_events:
            currency_label = "金币" if ev["currency"] == "gold" else "钻石"
            financial_lines.append(f"{ev['label']}：{ev['amount']:+,} {currency_label}")
        if not financial_lines:
            financial_lines.append("本回合无额外费用或收入")
        summary["financial_lines"] = financial_lines

        return summary

    def _create_cargo_from_order(self, order: Dict[str, Any]) -> Cargo:
        goods_id = order.get("goods_id")
        goods = self.goods_catalog.get(goods_id, {})
        name = goods.get("name", {}).get("zh_cn", order.get("goods_name", "合约货物"))
        base_price = float(
            self.market_reference.get(goods_id, {}).get(
                "base_price",
                goods.get("estimated_price", 10.0),
            )
        )
        buy_gold = max(1, int(round(base_price)))
        sell_gold = max(1, int(round(base_price * 0.85)))
        return Cargo(
            name=f"{name}批次",
            type=0,
            buy_gold=buy_gold,
            buy_diamond=0,
            sell_gold=sell_gold,
            sell_diamond=0,
        )

    def _apply_build_effect(self, project: Dict[str, Any]) -> str:
        target_port = project.get("target_port") or (
            self.ship.current_port.name if self.ship.current_port else "未指定港"
        )
        if project["id"] == "upgrade_warehouse":
            return f"{project['name']} 完成：{target_port} 仓储能力获得提升（数值待与核心系统同步）"
        if project["id"] == "expand_dock":
            return f"{project['name']} 完成：{target_port} 免费停靠上限提升（需与核心数值对接）"
        if project["id"] == "research_lab":
            return "研究所升级完成，新的并行研究槽位可用"
        if project["id"] == "build_ship":
            return "新船建造完毕，舰队即将迎来新力量（待与舰船系统整合）"
        return f"{project['name']} 已完工"

    def _apply_turn_results(self, summary: Dict[str, Any]) -> None:
        self.last_turn_summary = summary
        self.player_data["round"] = summary["next_round"]
        net = summary.get("financial_net", {"gold": 0, "diamond": 0})
        self.player_data["gold"] = max(0, self.player_data.get("gold", 0) + net.get("gold", 0))
        self.player_data["diamond"] = max(
            0, self.player_data.get("diamond", 0) + net.get("diamond", 0)
        )
        self.set_status(f"{summary['current_round']} 回合结算完成", "info")
        self.switch_top_info_tab(self.active_top_tab)

    def _show_turn_summary(self, summary: Dict[str, Any]) -> None:
        if self.turn_summary_window and self.turn_summary_window.winfo_exists():
            self.turn_summary_window.destroy()

        win = tk.Toplevel(self.root)
        win.title(f"回合 {summary['current_round']} 结算摘要")
        win.geometry("700x560")
        win.configure(bg="#0f172a")
        win.transient(self.root)
        win.grab_set()
        self.turn_summary_window = win

        header = tk.Frame(win, bg="#0f172a", pady=10)
        header.pack(fill=tk.X)
        tk.Label(
            header,
            text=f"回合 {summary['current_round']} 结算完成",
            font=("SimHei", 16, "bold"),
            fg="#f8fafc",
            bg="#0f172a",
        ).pack(anchor="w", padx=20)
        tk.Label(
            header,
            text=f"进入{summary['next_round']} 回合，请在继续指挥前检查下列更新",
            font=("SimHei", 11),
            fg="#94a3b8",
            bg="#0f172a",
        ).pack(anchor="w", padx=20)

        canvas = tk.Canvas(win, bg="#0f172a", highlightthickness=0)
        scrollbar = tk.Scrollbar(win, orient=tk.VERTICAL, command=canvas.yview)
        content_frame = tk.Frame(canvas, bg="#0f172a")
        content_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=content_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(20, 0), pady=(0, 12))
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 20), pady=(0, 12))

        sections = [
            ("研究 / 情报", summary.get("research", []), self.open_research_lab_placeholder),
            ("建设 / 工程", summary.get("build", []), self.open_build_workshop_placeholder),
            ("订单 / 贸易", summary.get("orders", []), self.open_trade_center_placeholder),
            ("航线 / 船舶", summary.get("voyages", []), self.open_route_planner_placeholder),
            ("货物 / 仓储", summary.get("cargo", []), self.open_cargo_ops_placeholder),
            ("行情 / 市场", summary.get("market", []), self.open_market_overview_placeholder),
        ]

        for title, items, action in sections:
            section_frame = tk.LabelFrame(
                content_frame,
                text=title,
                font=("SimHei", 12, "bold"),
                bg="#0f172a",
                fg="#e2e8f0",
                padx=12,
                pady=8,
            )
            section_frame.pack(fill=tk.X, padx=4, pady=(0, 12))
            if items:
                for line in items:
                    tk.Label(
                        section_frame,
                        text=line,
                        font=("SimHei", 11),
                        fg="#cbd5f5",
                        bg="#0f172a",
                        anchor="w",
                        justify=tk.LEFT,
                        wraplength=600,
                    ).pack(anchor="w", pady=2)
                if action:
                    tk.Button(
                        section_frame,
                        text="查看详情",
                        font=("SimHei", 10),
                        width=10,
                        command=lambda func=action: (self._close_turn_summary(), func()),
                        bg="#38bdf8",
                        fg="#0f172a",
                        activebackground="#0ea5e9",
                        activeforeground="#0f172a",
                        relief=tk.FLAT,
                    ).pack(anchor="e", pady=(6, 0))
            else:
                tk.Label(
                    section_frame,
                    text="本回合无更新",
                    font=("SimHei", 11),
                    fg="#94a3b8",
                    bg="#0f172a",
                    anchor="w",
                ).pack(anchor="w")

        finance_frame = tk.LabelFrame(
            content_frame,
            text="费用与收",
            font=("SimHei", 12, "bold"),
            bg="#0f172a",
            fg="#e2e8f0",
            padx=12,
            pady=8,
        )
        finance_frame.pack(fill=tk.X, padx=4, pady=(0, 12))
        for line in summary.get("financial_lines", []):
            tk.Label(
                finance_frame,
                text=line,
                font=("SimHei", 11),
                fg="#f1f5f9",
                bg="#0f172a",
                anchor="w",
            ).pack(anchor="w", pady=2)
        net = summary.get("financial_net", {"gold": 0, "diamond": 0})
        tk.Label(
            finance_frame,
            text=f"本回合净变动：金{net.get('gold', 0):+,} 钻石 {net.get('diamond', 0):+,}",
            font=("SimHei", 11, "bold"),
            fg="#facc15" if net.get("gold", 0) < 0 else "#34d399",
            bg="#0f172a",
            anchor="w",
        ).pack(anchor="w", pady=(6, 0))

        footer = tk.Frame(win, bg="#0f172a", pady=12)
        footer.pack(fill=tk.X)
        tk.Button(
            footer,
            text="关闭",
            font=("SimHei", 12),
            width=12,
            command=self._close_turn_summary,
            bg="#38bdf8",
            fg="#0f172a",
            activebackground="#0ea5e9",
            activeforeground="#0f172a",
            relief=tk.FLAT,
        ).pack(side=tk.RIGHT, padx=(0, 20))

        win.protocol("WM_DELETE_WINDOW", self._close_turn_summary)
        win.focus_set()

    def _close_turn_summary(self) -> None:
        if self.turn_summary_window and self.turn_summary_window.winfo_exists():
            self.turn_summary_window.grab_release()
            self.turn_summary_window.destroy()
        self.turn_summary_window = None
        if self.end_turn_button:
            self.end_turn_button.configure(state=tk.NORMAL)

    def draw_round_button(
        self,
        parent: tk.Widget,
        x: int,
        y: int,
        w: int,
        h: int,
        text: str,
        color: str,
        fg: str,
        command,
        font=("SimHei", 20),
        icon: str | None = None,
    ) -> tk.Canvas:
        radius = max(4, min(w, h) // 2)
        canvas = tk.Canvas(parent, width=w, height=h, highlightthickness=0, bg=parent["bg"])

        canvas.create_arc((0, 0, radius * 2, radius * 2), start=90, extent=90, fill=color, outline=color)
        canvas.create_arc((w - radius * 2, 0, w, radius * 2), start=0, extent=90, fill=color, outline=color)
        canvas.create_arc((0, h - radius * 2, radius * 2, h), start=180, extent=90, fill=color, outline=color)
        canvas.create_arc((w - radius * 2, h - radius * 2, w, h), start=270, extent=90, fill=color, outline=color)
        canvas.create_rectangle((radius, 0, w - radius, h), fill=color, outline=color)
        canvas.create_rectangle((0, radius, w, h - radius), fill=color, outline=color)

        if icon:
            canvas.create_text(w // 2 - 18, h // 2, text=icon, font=("Arial", 18), fill=fg)
            canvas.create_text(w // 2 + 18, h // 2, text=text, font=font, fill=fg)
        else:
            canvas.create_text(w // 2, h // 2, text=text, font=font, fill=fg)
        canvas.place(x=x, y=y)
        canvas.bind("<Button-1>", lambda _event: command())
        return canvas

    def ensure_test_save(self) -> None:
        if save_exists(DEFAULT_SAVE_NAME):
            return

        baseline = create_player_state()
        baseline["gold"] = max(baseline.get("gold", 0), 300)
        baseline["rank"] = "少尉"

        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        payload: Dict[str, Any] = {
            "save_name": DEFAULT_SAVE_NAME,
            "created_at": timestamp,
            "updated_at": timestamp,
            "hero": HERO_SELECTIONS[0] if HERO_SELECTIONS else None,
            "player_data": baseline,
            "ship_cargo": [],
            "current_port": self.ports[0].name if self.ports else None,
        }
        save_game_state(DEFAULT_SAVE_NAME, payload)

    def reset_session(self) -> None:
        self.current_save = None
        self.selected_hero = None
        self.hero_index = 0
        self.is_new_save = False
        self.current_save_data = {}
        self.player_data = create_player_state()
        self.ship = create_ship(self.ports[0])
        self.selected_start_port = self.ship.current_port
        self.tracked_ship_id = None
        self.ship_route = {"status": "idle"}
        self.route_planner_prefill = None
        self.trade_port_prefill = None
        self.active_orders.clear()
        self.build_queue.clear()
        self.research_queue.clear()
        self.port_storages.clear()
        self.last_turn_summary = None
        self._update_owned_ports(self.ship.current_port)
        self.map_widget = None

    def show_start_page(self) -> None:
        self.reset_session()
        self.clear_all_widgets()
        self.root.configure(bg="#0f172a")

        wrapper = tk.Frame(self.root, bg="#0f172a")
        wrapper.pack(expand=True, fill=tk.BOTH)

        tk.Label(
            wrapper,
            text="航海贸易",
            font=("SimHei", 40, "bold"),
            bg="#0f172a",
            fg="#e2e8f0",
        ).pack(pady=(120, 50))

        tk.Button(
            wrapper,
            text="新游",
            font=("SimHei", 18, "bold"),
            width=16,
            height=2,
            bg="#38bdf8",
            fg="#0f172a",
            activebackground="#0ea5e9",
            activeforeground="#0f172a",
            command=self.open_new_game_dialog,
        ).pack(pady=12)

        tk.Button(
            wrapper,
            text="继续游戏",
            font=("SimHei", 18, "bold"),
            width=16,
            height=2,
            bg="#34d399",
            fg="#064e3b",
            activebackground="#10b981",
            activeforeground="#064e3b",
            command=self.open_continue_game_window,
        ).pack(pady=12)

    def open_new_game_dialog(self) -> None:
        dialog = tk.Toplevel(self.root)
        dialog.title("创建新存")
        dialog.geometry("360x200")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        tk.Label(dialog, text="输入用户名：", font=("SimHei", 13)).pack(pady=(24, 6))
        entry = tk.Entry(dialog, font=("SimHei", 14))
        entry.pack(pady=4)
        entry.focus_set()

        error_var = tk.StringVar(value="")
        tk.Label(dialog, textvariable=error_var, font=("SimHei", 11), fg="#e11d48").pack(pady=(4, 0))

        def confirm() -> None:
            name = entry.get().strip()
            if not name:
                error_var.set("用户名不能为")
                return
            if any(ch in '<>:"/\\|?*' for ch in name):
                error_var.set("名称包含非法字符")
                return
            if save_exists(name):
                error_var.set("该存档已存在，请换一个名")
                return

            dialog.destroy()
            self.start_new_game(name)

        tk.Button(dialog, text="取消", font=("SimHei", 12), width=10, command=dialog.destroy).pack(side=tk.LEFT, padx=36, pady=24)
        tk.Button(dialog, text="确定", font=("SimHei", 12), width=10, command=confirm).pack(side=tk.RIGHT, padx=36, pady=24)

        dialog.bind("<Return>", lambda _event: confirm())
        dialog.bind("<Escape>", lambda _event: dialog.destroy())

    def start_new_game(self, save_name: str) -> None:
        self.current_save = save_name
        self.is_new_save = True
        self.player_data = create_player_state()
        self.ship = create_ship(self.ports[0])
        self.ship.current_cargo.clear()
        self.selected_start_port = self.ship.current_port
        self.tracked_ship_id = None
        self.ship_route = {"status": "idle"}
        self.route_planner_prefill = None
        self.trade_port_prefill = None
        self.active_orders.clear()
        self.build_queue.clear()
        self.research_queue.clear()
        self.port_storages.clear()
        self.last_turn_summary = None
        self._update_owned_ports(self.ship.current_port)
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        payload = {
            "save_name": save_name,
            "created_at": timestamp,
            "updated_at": timestamp,
            "hero": None,
            "player_data": dict(self.player_data),
            "ship_cargo": [],
            "current_port": self.ship.current_port.name if self.ship.current_port else None,
        }
        self.current_save_data = payload
        save_game_state(save_name, payload)
        self.show_hero_select()

    def open_continue_game_window(self) -> None:
        saves = list_saved_games()
        if not saves:
            messagebox.showinfo("没有存档", "未找到任何存档，请先开始新游戏")
            return

        win = tk.Toplevel(self.root)
        win.title("继续游戏")
        win.geometry("420x420")
        win.resizable(False, False)

        canvas = tk.Canvas(win, bg="#f8fafc", highlightthickness=0)
        scrollbar = tk.Scrollbar(win, orient=tk.VERTICAL, command=canvas.yview)
        frame = tk.Frame(canvas, bg="#f8fafc")

        frame.bind(
            "<Configure>",
            lambda event: canvas.configure(scrollregion=canvas.bbox("all")),
        )

        canvas.create_window((0, 0), window=frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(16, 0), pady=16)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 16), pady=16)

        def _on_mousewheel(event: tk.Event) -> None:
            canvas.yview_scroll(int(-event.delta / 120), "units")

        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        win.bind("<Destroy>", lambda _event: canvas.unbind_all("<MouseWheel>"))

        for info in saves:
            name = info["name"]
            created_at = info.get("created_at") or "未知"
            player = info.get("player_data") or {}
            rank = player.get("rank", "未知")
            gold = player.get("gold", 0)

            card = tk.Frame(frame, bg="#ffffff", bd=1, relief=tk.SOLID, padx=16, pady=12)
            card.pack(fill=tk.X, pady=8)

            tk.Label(card, text=name, font=("SimHei", 14, "bold"), bg="#ffffff", fg="#0f172a").pack(anchor="w")
            tk.Label(card, text=f"创建时间：{created_at}", font=("SimHei", 11), bg="#ffffff", fg="#475569").pack(anchor="w", pady=(4, 0))
            tk.Label(card, text=f"段位：{rank}", font=("SimHei", 11), bg="#ffffff", fg="#475569").pack(anchor="w")
            tk.Label(card, text=f"金币：{gold}", font=("SimHei", 11), bg="#ffffff", fg="#475569").pack(anchor="w")

            def select_save(_event: tk.Event, save=name) -> None:  # type: ignore[override]
                win.destroy()
                self.load_saved_game(save)

            card.bind("<Button-1>", select_save)
            for child in card.winfo_children():
                child.bind("<Button-1>", select_save)

    def load_saved_game(self, save_name: str) -> None:
        try:
            payload = load_game_state(save_name)
        except FileNotFoundError:
            messagebox.showerror("加载失败", f"存档「{save_name}」不存在")
            return

        self.current_save = save_name
        self.current_save_data = payload
        self.player_data = dict(payload.get("player_data", create_player_state()))
        self.selected_hero = payload.get("hero")
        self.is_new_save = False

        self.ship = create_ship(self.ports[0])
        target_port = self._find_port_by_name(payload.get("current_port"))
        self.ship.current_port = target_port
        self.selected_start_port = target_port
        self.ship.current_cargo = [
            Cargo.from_dict(item) for item in payload.get("ship_cargo", [])
        ]
        self.tracked_ship_id = None
        self.last_turn_summary = None
        self.ship_route = {"status": "idle"}
        self.route_planner_prefill = None
        self.trade_port_prefill = None
        self.active_orders.clear()
        self.build_queue.clear()
        self.research_queue.clear()
        self.port_storages.clear()
        self._update_owned_ports(target_port)

        if self.selected_hero:
            self.show_main_interface()
        else:
            self.show_hero_select()

    def _find_port_by_name(self, name: str | None) -> Port:
        if not name:
            return self.ports[0]
        for port in self.ports:
            if port.name == name:
                return port
        return self.ports[0]

    def show_hero_select(self) -> None:
        self.clear_all_widgets()
        self.root.configure(bg="#f4f6fb")

        header = tk.Frame(self.root, bg="#f4f6fb")
        header.pack(fill=tk.X, pady=(60, 20))

        title = f"存档「{self.current_save}」"
        tk.Label(header, text=title, font=("SimHei", 22, "bold"), bg="#f4f6fb", fg="#1d3557").pack()
        tk.Label(header, text="选择你的英雄", font=("SimHei", 14), bg="#f4f6fb", fg="#457b9d").pack(pady=(8, 0))

        heroes = HERO_SELECTIONS or ["默认英雄"]
        if self.selected_hero in heroes:
            self.hero_index = heroes.index(self.selected_hero)
        else:
            self.hero_index %= len(heroes)

        current_hero = heroes[self.hero_index]

        center = tk.Frame(self.root, bg="#f4f6fb")
        center.pack(expand=True, fill=tk.BOTH)

        def change_hero(offset: int) -> None:
            self.hero_index = (self.hero_index + offset) % len(heroes)
            self.selected_hero = heroes[self.hero_index]
            self.show_hero_select()

        tk.Button(
            center,
            text="<",
            font=("SimHei", 22, "bold"),
            width=3,
            command=lambda: change_hero(-1),
        ).grid(row=0, column=0, padx=40)

        tk.Label(
            center,
            text=current_hero,
            font=("SimHei", 28, "bold"),
            bg="#f4f6fb",
            fg="#102a43",
        ).grid(row=0, column=1, padx=80)

        tk.Button(
            center,
            text=">",
            font=("SimHei", 22, "bold"),
            width=3,
            command=lambda: change_hero(1),
        ).grid(row=0, column=2, padx=40)

        center.grid_columnconfigure(1, weight=1)

        footer = tk.Frame(self.root, bg="#f4f6fb")
        footer.pack(fill=tk.X, pady=(0, 40), padx=80)

        tk.Button(
            footer,
            text="返回",
            font=("SimHei", 12),
            width=10,
            command=self.cancel_hero_selection,
        ).pack(side=tk.LEFT)

        tk.Button(
            footer,
            text="继续",
            font=("SimHei", 12),
            width=10,
            command=lambda: self.confirm_hero(current_hero),
        ).pack(side=tk.RIGHT)

    def cancel_hero_selection(self) -> None:
        if self.is_new_save and self.current_save:
            delete_save(self.current_save)
        self.show_start_page()

    def confirm_hero(self, hero_name: str) -> None:
        self.selected_hero = hero_name
        payload = self.build_save_payload()
        slot = self.current_save or hero_name
        self.current_save = slot
        if "created_at" not in payload and self.current_save_data.get("created_at"):
            payload["created_at"] = self.current_save_data["created_at"]
        payload.setdefault("created_at", time.strftime("%Y-%m-%d %H:%M:%S"))
        payload["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        save_game_state(slot, payload)
        self.current_save_data = dict(payload)
        if self.is_new_save:
            self.set_status(f"船长 {hero_name}，请选择起始港口", "info")
            self.show_start_port_select()
        else:
            self.is_new_save = False
            self.set_status(f"船长 {hero_name}，欢迎登舰", "info")
            self.show_main_interface()

    def show_start_port_select(self) -> None:
        self.clear_all_widgets()
        self.root.configure(bg="#eef2ff")

        header = tk.Frame(self.root, bg="#eef2ff")
        header.pack(fill=tk.X, pady=(60, 20))

        save_name = self.current_save or "新建存档"
        hero_name = self.selected_hero or "未命名船"
        tk.Label(
            header,
            text=f"存档「{save_name}",
            font=("SimHei", 20, "bold"),
            bg="#eef2ff",
            fg="#1d4ed8",
        ).pack()
        tk.Label(
            header,
            text=f"{hero_name}，请选择起始港口",
            font=("SimHei", 14),
            bg="#eef2ff",
            fg="#334155",
        ).pack(pady=(8, 0))

        hint = tk.Label(
            header,
            text="不同港口拥有不同定位，启航后仍可访问其他港口",
            font=("SimHei", 11),
            bg="#eef2ff",
            fg="#64748b",
        )
        hint.pack(pady=(4, 0))

        grid = tk.Frame(self.root, bg="#eef2ff")
        grid.pack(expand=True, fill=tk.BOTH, padx=80, pady=20)
        for col in range(2):
            grid.grid_columnconfigure(col, weight=1)

        selected_port = self.selected_start_port or self.ship.current_port
        type_map = {1: "基地", 2: "贸易", 3: "暗港"}

        for idx, port in enumerate(self.ports):
            is_selected = bool(selected_port and selected_port.name == port.name)
            border_color = "#2563eb" if is_selected else "#cbd5f5"
            card = tk.Frame(
                grid,
                bg="#ffffff",
                highlightbackground=border_color,
                highlightthickness=2 if is_selected else 1,
                bd=0,
                padx=18,
                pady=14,
            )
            card.grid(row=idx // 2, column=idx % 2, padx=12, pady=12, sticky="nsew")

            tk.Label(
                card,
                text=port.name,
                font=("SimHei", 18, "bold"),
                bg="#ffffff",
                fg="#1e293b",
            ).pack(anchor="w")
            tk.Label(
                card,
                text=f"{type_map.get(port.type, '港口')} · {port.country}",
                font=("SimHei", 11),
                bg="#ffffff",
                fg="#475569",
            ).pack(anchor="w", pady=(6, 0))
            tk.Label(
                card,
                text=port.desc,
                font=("SimHei", 11),
                bg="#ffffff",
                fg="#64748b",
                wraplength=260,
                justify=tk.LEFT,
            ).pack(anchor="w", pady=(6, 14))

            tk.Button(
                card,
                text="从这里出",
                font=("SimHei", 11),
                width=14,
                command=lambda p=port: self.confirm_start_port(p),
            ).pack(anchor="e")

            def _select_port(_event=None, chosen=port) -> None:
                self.confirm_start_port(chosen)

            card.bind("<Button-1>", _select_port)
            for child in card.winfo_children():
                if child.winfo_class() != "Button":
                    child.bind("<Button-1>", _select_port)

        footer = tk.Frame(self.root, bg="#eef2ff")
        footer.pack(fill=tk.X, pady=(0, 40), padx=80)

        tk.Button(
            footer,
            text="返回英雄选择",
            font=("SimHei", 11),
            width=14,
            command=self.show_hero_select,
        ).pack(side=tk.LEFT)

    def confirm_start_port(self, port: Port) -> None:
        self.selected_start_port = port
        self.ship.current_port = port
        payload = self.build_save_payload()
        if "created_at" not in payload and self.current_save_data.get("created_at"):
            payload["created_at"] = self.current_save_data["created_at"]
        payload.setdefault("created_at", time.strftime("%Y-%m-%d %H:%M:%S"))
        payload["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        slot = self.current_save or port.name
        self.current_save = slot
        save_game_state(slot, payload)
        self.current_save_data = dict(payload)
        self.is_new_save = False
        self.tracked_ship_id = None
        self.ship_route = {"status": "idle"}
        self.route_planner_prefill = None
        self.trade_port_prefill = None
        self.active_orders.clear()
        self.build_queue.clear()
        self.research_queue.clear()
        self.port_storages.clear()
        self.last_turn_summary = None
        self._update_owned_ports(port)
        self.set_status(f"船队已从 {port.name} 启航", "info")
        self.show_main_interface()

    def build_save_payload(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "save_name": self.current_save,
            "hero": self.selected_hero,
            "player_data": dict(self.player_data),
            "ship_cargo": [cargo.to_dict() for cargo in self.ship.current_cargo],
            "current_port": self.ship.current_port.name if self.ship.current_port else None,
        }
        if self.current_save_data.get("created_at"):
            payload["created_at"] = self.current_save_data["created_at"]
        return payload

    def _show_cargo_operations_window(self) -> None:
        current_port = self.ship.current_port
        if current_port is None:
            messagebox.showwarning("无法装卸", "当前舰队不在港口，无法进行装卸与转运操作")
            return

        storage = self._get_port_storage(current_port.name)
        current_port.generate_available_cargo()

        win = tk.Toplevel(self.root)
        win.title(f"{current_port.name} - 装卸与转")
        win.geometry("780x540")
        win.configure(bg="#0f172a")

        funds_var = tk.StringVar()

        def refresh_funds() -> None:
            funds_var.set(
                f"资金：金{self.player_data.get('gold', 0)} 钻石 {self.player_data.get('diamond', 0)}"
            )
            self.update_status_header()

        header = tk.Frame(win, bg="#0f172a", pady=14)
        header.pack(fill=tk.X)
        tk.Label(
            header,
            text=f"当前位置：{current_port.name}",
            font=("SimHei", 14, "bold"),
            fg="#f8fafc",
            bg="#0f172a",
        ).pack(anchor="w", padx=20)
        tk.Label(
            header,
            textvariable=funds_var,
            font=("SimHei", 11),
            fg="#94a3b8",
            bg="#0f172a",
        ).pack(anchor="w", padx=20, pady=(4, 0))
        refresh_funds()

        body = tk.Frame(win, bg="#0f172a", padx=20, pady=10)
        body.pack(fill=tk.BOTH, expand=True)

        storage_frame = tk.LabelFrame(body, text="港口仓库（己方）", font=("SimHei", 12, "bold"), fg="#e2e8f0", bg="#0f172a")
        storage_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        ship_frame = tk.LabelFrame(body, text="船舱货物", font=("SimHei", 12, "bold"), fg="#e2e8f0", bg="#0f172a")
        ship_frame.grid(row=0, column=1, sticky="nsew")

        market_frame = tk.LabelFrame(body, text="港口市场", font=("SimHei", 12, "bold"), fg="#e2e8f0", bg="#0f172a", pady=8)
        market_frame.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(12, 0))

        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=1)

        storage_list = tk.Listbox(storage_frame, height=14, font=("SimHei", 11), bg="#111c2f", fg="#e2e8f0")
        storage_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(12, 0), pady=12)
        storage_scroll = tk.Scrollbar(storage_frame, orient=tk.VERTICAL, command=storage_list.yview)
        storage_scroll.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 12), pady=12)
        storage_list.configure(yscrollcommand=storage_scroll.set)

        ship_list = tk.Listbox(ship_frame, height=14, font=("SimHei", 11), bg="#111c2f", fg="#e2e8f0")
        ship_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(12, 0), pady=12)
        ship_scroll = tk.Scrollbar(ship_frame, orient=tk.VERTICAL, command=ship_list.yview)
        ship_scroll.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 12), pady=12)
        ship_list.configure(yscrollcommand=ship_scroll.set)

        def format_cargo(item: Cargo) -> str:
            ctype = "违禁" if item.type == 1 else "普"
            return f"{item.name} · {ctype} · 售价 {item.sell_gold} 金币 / {item.sell_diamond} 钻石"

        def refresh_lists() -> None:
            storage_list.delete(0, tk.END)
            for cargo in storage:
                storage_list.insert(tk.END, format_cargo(cargo))

            ship_list.delete(0, tk.END)
            normal = sum(1 for c in self.ship.current_cargo if c.type == 0)
            forbidden = sum(1 for c in self.ship.current_cargo if c.type == 1)
            for cargo in self.ship.current_cargo:
                ship_list.insert(tk.END, format_cargo(cargo))
            capacity_total = SHIP_CARGO_LIMIT["max_normal"] + SHIP_CARGO_LIMIT["max_forbidden"]
            header_text = f"船舱货物（总数 {len(self.ship.current_cargo)}/{capacity_total} 普{normal}/{SHIP_CARGO_LIMIT['max_normal']} 违禁 {forbidden}/{SHIP_CARGO_LIMIT['max_forbidden']}"
            ship_frame.configure(text=header_text)

        def load_from_storage() -> None:
            if not storage_list.curselection():
                messagebox.showinfo("提示", "请先在仓库列表中选择一项货物")
                return
            idx = storage_list.curselection()[0]
            cargo = storage.pop(idx)
            if not self.ship.load_cargo(cargo):
                storage.insert(idx, cargo)
                messagebox.showwarning("装载失败", "船舱空间不足，装载失败")
                return
            self.set_status(f"装载 {cargo.name} 完成", "info")
            refresh_lists()
            refresh_funds()

        def sell_from_storage() -> None:
            if not storage_list.curselection():
                messagebox.showinfo("提示", "请先在仓库列表中选择一项货物")
                return
            idx = storage_list.curselection()[0]
            if not self._can_sell_in_port(current_port):
                messagebox.showwarning("远端出售受限", f"{current_port.name} 出售需要己方船只在港")
                return
            cargo = storage.pop(idx)
            if cargo.type == 0:
                self.player_data["gold"] += cargo.sell_gold
            else:
                self.player_data["diamond"] += cargo.sell_diamond
            self.set_status(f"已售出 {cargo.name}", "info")
            refresh_lists()
            refresh_funds()

        def unload_to_storage() -> None:
            if not ship_list.curselection():
                messagebox.showinfo("提示", "请先在船舱列表中选择一项货物")
                return
            idx = ship_list.curselection()[0]
            cargo = self.ship.current_cargo.pop(idx)
            storage.append(cargo)
            self.set_status(f"{cargo.name} 已转入港口仓库", "info")
            refresh_lists()

        def sell_from_ship() -> None:
            if not ship_list.curselection():
                messagebox.showinfo("提示", "请先在船舱列表中选择一项货物")
                return
            idx = ship_list.curselection()[0]
            if not self._can_sell_in_port(current_port):
                messagebox.showwarning("远端出售受限", f"{current_port.name} 出售需要己方船只在港")
                return
            cargo = self.ship.current_cargo.pop(idx)
            if cargo.type == 0:
                self.player_data["gold"] += cargo.sell_gold
            else:
                self.player_data["diamond"] += cargo.sell_diamond
            self.set_status(f"已售出 {cargo.name}", "info")
            refresh_lists()
            refresh_funds()

        btn_frame_left = tk.Frame(storage_frame, bg="#0f172a")
        btn_frame_left.pack(fill=tk.X, padx=12, pady=(0, 12))
        tk.Button(
            btn_frame_left,
            text="装载上船",
            font=("SimHei", 11),
            width=12,
            command=load_from_storage,
            bg="#38bdf8",
            fg="#0f172a",
            activebackground="#0ea5e9",
            activeforeground="#0f172a",
            relief=tk.FLAT,
        ).pack(side=tk.LEFT)
        tk.Button(
            btn_frame_left,
            text="入市场出",
            font=("SimHei", 11),
            width=12,
            command=sell_from_storage,
            bg="#f97316",
            fg="#0f172a",
            activebackground="#ea580c",
            activeforeground="#0f172a",
            relief=tk.FLAT,
        ).pack(side=tk.RIGHT)

        btn_frame_right = tk.Frame(ship_frame, bg="#0f172a")
        btn_frame_right.pack(fill=tk.X, padx=12, pady=(0, 12))
        tk.Button(
            btn_frame_right,
            text="卸入仓库",
            font=("SimHei", 11),
            width=12,
            command=unload_to_storage,
            bg="#34d399",
            fg="#062b1f",
            activebackground="#059669",
            activeforeground="#ecfdf5",
            relief=tk.FLAT,
        ).pack(side=tk.LEFT)
        tk.Button(
            btn_frame_right,
            text="入市场出",
            font=("SimHei", 11),
            width=12,
            command=sell_from_ship,
            bg="#f97316",
            fg="#0f172a",
            activebackground="#ea580c",
            activeforeground="#0f172a",
            relief=tk.FLAT,
        ).pack(side=tk.RIGHT)

        market_body = tk.Frame(market_frame, bg="#0f172a")
        market_body.pack(fill=tk.BOTH, expand=True, padx=12, pady=8)
        if not current_port.available_cargo:
            tk.Label(
                market_body,
                text="暂无可采购货",
                font=("SimHei", 11),
                fg="#94a3b8",
                bg="#0f172a",
            ).pack()
        else:
            for idx, cargo in enumerate(current_port.available_cargo):
                row = tk.Frame(market_body, bg="#0f172a", pady=4)
                row.pack(fill=tk.X)
                tk.Label(
                    row,
                    text=f"{cargo.name}｜购{cargo.buy_gold} 金币 / {cargo.buy_diamond} 钻石",
                    font=("SimHei", 11),
                    fg="#e2e8f0",
                    bg="#0f172a",
                ).pack(side=tk.LEFT)

                def purchase_item(item: Cargo) -> None:
                    if item.type == 0 and self.player_data["gold"] < item.buy_gold:
                        messagebox.showwarning("资金不足", "金币不足，无法采购该货物")
                        return
                    if item.type == 1 and self.player_data["diamond"] < item.buy_diamond:
                        messagebox.showwarning("资金不足", "钻石不足，无法采购该货物")
                        return
                    cloned = Cargo.from_dict(item.to_dict())
                    if not self.ship.load_cargo(cloned):
                        messagebox.showwarning("装载失败", "船舱空间不足，装载失败")
                        return
                    if item.type == 0:
                        self.player_data["gold"] -= item.buy_gold
                    else:
                        self.player_data["diamond"] -= item.buy_diamond
                    self.set_status(f"已购入 {item.name}", "info")
                    refresh_lists()
                    refresh_funds()

                tk.Button(
                    row,
                    text="采购",
                    font=("SimHei", 10),
                    width=8,
                    command=lambda c=cargo: purchase_item(c),
                    bg="#38bdf8",
                    fg="#0f172a",
                    activebackground="#0ea5e9",
                    activeforeground="#0f172a",
                    relief=tk.FLAT,
                ).pack(side=tk.RIGHT)

        refresh_lists()

    def _show_trade_center_window(self) -> None:
        if not self.goods_catalog:
            messagebox.showerror("缺少商品数据", "未能读取商品配置，暂无法使用贸易中心")
            return

        win = tk.Toplevel(self.root)
        win.title("贸易中心")
        win.geometry("820x560")
        win.configure(bg="#0f172a")

        goods_ids = sorted(self.goods_catalog.keys())
        goods_var = tk.StringVar(value=goods_ids[0])

        port_options = [port.name for port in self.ports]
        default_port = self.trade_port_prefill if self.trade_port_prefill in port_options else (
            self.ship.current_port.name if self.ship.current_port else (port_options[0] if port_options else "")
        )
        self.trade_port_prefill = None
        port_var = tk.StringVar(value=default_port)

        quantity_var = tk.IntVar(value=1)
        preview_var = tk.StringVar(value="请设置订单参数")
        funds_var = tk.StringVar()

        header = tk.Frame(win, bg="#0f172a", pady=16)
        header.pack(fill=tk.X)
        tk.Label(
            header,
            text="订单签订",
            font=("SimHei", 18, "bold"),
            fg="#f8fafc",
            bg="#0f172a",
        ).pack(anchor="w", padx=24)
        tk.Label(
            header,
            text="签订合约时需预付 50%，取消将扣除合同1/3",
            font=("SimHei", 11),
            fg="#94a3b8",
            bg="#0f172a",
        ).pack(anchor="w", padx=24, pady=(4, 0))
        tk.Label(
            header,
            text="提示：当回合出售的货量会影响下一回合的市场供给与定价",
            font=("SimHei", 10),
            fg="#facc15",
            bg="#0f172a",
        ).pack(anchor="w", padx=24, pady=(2, 0))
        tk.Label(
            header,
            textvariable=funds_var,
            font=("SimHei", 11),
            fg="#94a3b8",
            bg="#0f172a",
        ).pack(anchor="w", padx=24, pady=(2, 0))

        def refresh_funds() -> None:
            funds_var.set(
                f"资金：金币 {self.player_data.get('gold', 0)} 钻石 {self.player_data.get('diamond', 0)}"
            )
            self.update_status_header()

        form = tk.Frame(win, bg="#0f172a", padx=24)
        form.pack(fill=tk.X)

        tk.Label(form, text="目的港口", font=("SimHei", 12), fg="#e2e8f0", bg="#0f172a").grid(row=0, column=0, sticky="w")
        port_combo = ttk.Combobox(form, textvariable=port_var, values=port_options, state="readonly")
        port_combo.grid(row=0, column=1, sticky="ew", padx=(8, 18))

        tk.Label(form, text="货物", font=("SimHei", 12), fg="#e2e8f0", bg="#0f172a").grid(row=1, column=0, sticky="w", pady=(8, 0))
        goods_combo = ttk.Combobox(form, textvariable=goods_var, values=[self.goods_catalog[g]["name"]["zh_cn"] for g in goods_ids], state="readonly")
        goods_combo.grid(row=1, column=1, sticky="ew", padx=(8, 18), pady=(8, 0))

        tk.Label(form, text="数量", font=("SimHei", 12), fg="#e2e8f0", bg="#0f172a").grid(row=2, column=0, sticky="w", pady=(8, 0))
        quantity_spin = tk.Spinbox(form, from_=1, to=9999, textvariable=quantity_var, width=12)
        quantity_spin.grid(row=2, column=1, sticky="w", padx=(8, 0), pady=(8, 0))

        preview = tk.Label(form, textvariable=preview_var, font=("SimHei", 11), fg="#cbd5f5", bg="#0f172a", wraplength=540, justify=tk.LEFT)
        preview.grid(row=3, column=0, columnspan=2, sticky="w", pady=(12, 0))

        form.grid_columnconfigure(1, weight=1)

        tree_frame = tk.LabelFrame(win, text="我的订单", font=("SimHei", 12, "bold"), fg="#e2e8f0", bg="#0f172a", padx=16, pady=12)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=24, pady=16)

        columns = ("id", "goods", "port", "qty", "lead", "status", "permit")
        orders_tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=10)
        headings = {
            "id": "编号",
            "goods": "商品",
            "port": "目的",
            "qty": "数量",
            "lead": "到货(回合)",
            "status": "状",
            "permit": "许可",
        }
        widths = {
            "id": 60,
            "goods": 120,
            "port": 100,
            "qty": 80,
            "lead": 110,
            "status": 110,
            "permit": 110,
        }
        for key, label in headings.items():
            orders_tree.heading(key, text=label)
            orders_tree.column(key, anchor="center", width=widths[key], stretch=True)
        orders_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        tree_scroll = tk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=orders_tree.yview)
        tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        orders_tree.configure(yscrollcommand=tree_scroll.set)

        summary_var = tk.StringVar(value="当前没有进行中的订单")
        summary_label = tk.Label(tree_frame, textvariable=summary_var, font=("SimHei", 11), fg="#94a3b8", bg="#0f172a")
        summary_label.pack(anchor="w", pady=(12, 0))

        refresh_funds()

        def lookup_goods_id(name_zh: str) -> str:
            for gid, data in self.goods_catalog.items():
                if data["name"]["zh_cn"] == name_zh:
                    return gid
            return goods_ids[0]

        def get_goods_id() -> str:
            selected_name = goods_combo.get() or self.goods_catalog[goods_ids[0]]["name"]["zh_cn"]
            return lookup_goods_id(selected_name)

        def estimate_lead_time(goods_id: str, quantity: int, port_name: str) -> int:
            data = self.goods_catalog.get(goods_id, {})
            rule = data.get("lead_time_rule", {})
            base = rule.get("base", 1.0)
            scale = rule.get("scale", 1.2)
            qref = rule.get("qref", max(1.0, float(quantity)))
            min_turns = int(rule.get("min_turns", 1))
            max_turns = int(rule.get("max_turns", 6))
            raw = math.ceil(base + scale * math.sqrt(max(quantity, 1) / qref))
            offset_map = data.get("port_lead_time_offsets", {})
            offset = 0
            for port_entry in offset_map:
                if port_entry.endswith(port_name[:3]):
                    offset = offset_map.get(port_entry, 0)
                    break
            return int(min(max(raw + offset, min_turns), max_turns))

        def update_preview(*_args: Any) -> None:
            goods_id = get_goods_id()
            goods_data = self.goods_catalog.get(goods_id, {})
            port_name = port_var.get()
            try:
                qty = max(1, int(quantity_var.get()))
            except ValueError:
                qty = 1
                quantity_var.set(qty)

            min_qty = goods_data.get("order_quantity", {}).get("min", 1)
            max_qty = goods_data.get("order_quantity", {}).get("max", max(1, qty))
            if qty < min_qty:
                qty = min_qty
                quantity_var.set(qty)
            if qty > max_qty:
                qty = max_qty
                quantity_var.set(qty)

            market_info = self.market_reference.get(goods_id, {})
            unit_price = float(market_info.get("base_price", goods_data.get("estimated_price", 10.0)))
            total = unit_price * qty
            prepay = total * self.order_prepay_ratio
            lead_time = estimate_lead_time(goods_id, qty, port_name)
            permit_extra = self.permit_latency_turns if goods_data.get("requires_permit", False) else 0
            effective_lead = lead_time + permit_extra
            prepay_pct = int(self.order_prepay_ratio * 100)
            preview_var.set(
                f"锁价 {unit_price:.2f} / 总额 {total:.2f}，预{prepay_pct}% = {prepay:.2f}"
                f" 预计 {effective_lead} 回合后交付"
            )
        def refresh_orders_tree() -> None:
            for item in orders_tree.get_children():
                orders_tree.delete(item)
            for order in self.active_orders:
                orders_tree.insert(
                    "",
                    tk.END,
                    iid=str(order["id"]),
                    values=(
                        order["id"],
                        order["goods_name"],
                        order["port_name"],
                        order["quantity"],
                        order["lead_time"],
                        order["status"],
                        order["permit_status"],
                    ),
                )
            if self.active_orders:
                waiting = sum(1 for o in self.active_orders if o["status"] == "待交")
                summary_var.set(f"在途订{waiting} 单，总数 {len(self.active_orders)}")
            else:
                summary_var.set("当前没有进行中的订单")

        def create_order() -> None:
            goods_id = get_goods_id()
            goods_data = self.goods_catalog.get(goods_id, {})
            goods_name = goods_data.get("name", {}).get("zh_cn", goods_id)
            port_name = port_var.get()
            if not port_name:
                messagebox.showwarning("选择港口", "请先选择目的港口")
                return
            try:
                qty = max(1, int(quantity_var.get()))
            except ValueError:
                messagebox.showwarning("数量无效", "请输入正确的订单数量")
                return
            min_qty = goods_data.get("order_quantity", {}).get("min", 1)
            max_qty = goods_data.get("order_quantity", {}).get("max", qty)
            if qty < min_qty or qty > max_qty:
                messagebox.showwarning("数量超限", f"该商品订单数量需{min_qty} - {max_qty} 之间")
                return

            market_info = self.market_reference.get(goods_id, {})
            unit_price = float(market_info.get("base_price", goods_data.get("estimated_price", 10.0)))
            total_price = unit_price * qty
            prepay = total_price * self.order_prepay_ratio
            if self.player_data.get("gold", 0) < prepay:
                messagebox.showwarning("资金不足", "金币不足以支付预付款")
                return

            self.player_data["gold"] -= prepay
            permit_required = goods_data.get("requires_permit", False)
            lead_time = estimate_lead_time(goods_id, qty, port_name)
            effective_lead = lead_time + (self.permit_latency_turns if permit_required else 0)

            self.order_counter += 1
            order = {
                "id": self.order_counter,
                "goods_id": goods_id,
                "goods_name": goods_name,
                "port_name": port_name,
                "quantity": qty,
                "unit_price": unit_price,
                "total_price": total_price,
                "prepay": prepay,
                "lead_time": effective_lead,
                "turns_remaining": effective_lead,
                "status": "待交",
                "permit_status": "待回" if permit_required else "已批",
            }
            self.active_orders.append(order)
            self.set_status(f"已签订订单：{goods_name} x {qty}，预{prepay:.0f} 金币", "info")
            refresh_funds()
            refresh_orders_tree()
            update_preview()

        def get_selected_order() -> Optional[Dict[str, Any]]:
            focus = orders_tree.focus()
            if not focus:
                return None
            order_id = int(focus)
            for order in self.active_orders:
                if order["id"] == order_id:
                    return order
            return None

        def cancel_order() -> None:
            order = get_selected_order()
            if not order:
                messagebox.showinfo("操作提示", "请先选择要取消的订单")
                return
            if order.get("status") != self.ORDER_STATUS_PENDING:
                messagebox.showinfo("操作提示", "仅可取消待交付状态的订单")
                return
            penalty = order["total_price"] * self.order_penalty_ratio
            self.player_data["gold"] = max(0, self.player_data.get("gold", 0) - penalty)
            order["status"] = self.ORDER_STATUS_CANCELLED
            order["permit_status"] = "已终"
            self.set_status(f"订单已取消，扣除违约{penalty:.0f} 金币", "warning")
            refresh_orders_tree()
            refresh_funds()

        def mark_delivered() -> None:
            order = get_selected_order()
            if not order:
                messagebox.showinfo("操作提示", "请先选择要标记到货的订单")
                return
            if order.get("status") != self.ORDER_STATUS_PENDING:
                messagebox.showinfo("操作提示", "该订单已完成或已取消")
                return
            order["status"] = self.ORDER_STATUS_DELIVERED
            order["permit_status"] = "已结"
            order["turns_remaining"] = 0
            order["delivered_round"] = self.player_data.get("round", 1)
            self.set_status(f"{order['goods_name']} 已到货，货物入库", "info")
            refresh_orders_tree()
        def mark_delivered() -> None:
            order = get_selected_order()
            if not order:
                messagebox.showinfo("操作提示", "请先选择要标记到货的订单")
                return
            if order["status"] != "待交":
                messagebox.showinfo("操作提示", "该订单已完成或已取消")
                return
            order["status"] = self.ORDER_STATUS_DELIVERED
            order["permit_status"] = "已结"
            self.set_status(f"{order['goods_name']} 已到货，货物入库", "info")
            refresh_orders_tree()

        button_bar = tk.Frame(win, bg="#0f172a", pady=12)
        button_bar.pack(fill=tk.X)
        tk.Button(
            button_bar,
            text="签订订单",
            font=("SimHei", 12),
            width=12,
            command=create_order,
            bg="#38bdf8",
            fg="#0f172a",
            activebackground="#0ea5e9",
            activeforeground="#0f172a",
            relief=tk.FLAT,
        ).pack(side=tk.LEFT, padx=(24, 0))
        tk.Button(
            button_bar,
            text="取消订单",
            font=("SimHei", 12),
            width=12,
            command=cancel_order,
            bg="#f97316",
            fg="#0f172a",
            activebackground="#ea580c",
            activeforeground="#0f172a",
            relief=tk.FLAT,
        ).pack(side=tk.LEFT, padx=12)
        tk.Button(
            button_bar,
            text="标记到货",
            font=("SimHei", 12),
            width=12,
            command=mark_delivered,
            bg="#34d399",
            fg="#062b1f",
            activebackground="#059669",
            activeforeground="#ecfdf5",
            relief=tk.FLAT,
        ).pack(side=tk.LEFT)

        update_preview()
        goods_combo.bind("<<ComboboxSelected>>", update_preview)
        port_combo.bind("<<ComboboxSelected>>", update_preview)
        quantity_spin.configure(command=update_preview)
        quantity_var.trace_add("write", update_preview)
        refresh_orders_tree()


    def _show_market_overview_window(self) -> None:
        goods_ids = list(self.market_reference.keys()) or list(self.goods_catalog.keys())
        if not goods_ids:
            messagebox.showerror("缺少市场数据", "暂未加载市场或商品配置，无法查看行情")
            return

        win = tk.Toplevel(self.root)
        win.title("行情总览")
        win.geometry("760x520")
        win.configure(bg="#0f172a")

        goods_names = {
            gid: self.goods_catalog.get(gid, {}).get("name", {}).get("zh_cn", gid)
            for gid in goods_ids
        }
        goods_var = tk.StringVar(value=goods_ids[0])

        header = tk.Frame(win, bg="#0f172a", pady=14)
        header.pack(fill=tk.X)
        tk.Label(
            header,
            text="价格与供需概览",
            font=("SimHei", 18, "bold"),
            fg="#f8fafc",
            bg="#0f172a",
        ).pack(anchor="w", padx=20)
        tk.Label(
            header,
            text="展示各港口的基准价格、注入量与需求基线（模型示意）",
            font=("SimHei", 11),
            fg="#94a3b8",
            bg="#0f172a",
        ).pack(anchor="w", padx=20, pady=(4, 0))
        tk.Label(
            header,
            text="提示：当回合出售的货量会影响下一回合的市场供给与定价",
            font=("SimHei", 10),
            fg="#facc15",
            bg="#0f172a",
        ).pack(anchor="w", padx=20, pady=(2, 0))

        control = tk.Frame(win, bg="#0f172a", padx=20)
        control.pack(fill=tk.X)
        tk.Label(control, text="选择商品", font=("SimHei", 12), fg="#e2e8f0", bg="#0f172a").pack(side=tk.LEFT)
        goods_combo = ttk.Combobox(
            control,
            textvariable=goods_var,
            values=[goods_names[gid] for gid in goods_ids],
            state="readonly",
            width=28,
        )
        goods_combo.pack(side=tk.LEFT, padx=(12, 0))

        tree = ttk.Treeview(win, columns=("port", "price", "injection", "demand"), show="headings", height=12)
        tree.heading("port", text="港口")
        tree.heading("price", text="估算")
        tree.heading("injection", text="注入基线")
        tree.heading("demand", text="需求基")
        tree.column("port", width=160, anchor="center")
        tree.column("price", width=120, anchor="center")
        tree.column("injection", width=140, anchor="center")
        tree.column("demand", width=140, anchor="center")
        tree.pack(fill=tk.BOTH, expand=True, padx=20, pady=12)

        info_var = tk.StringVar(value="")
        tk.Label(win, textvariable=info_var, font=("SimHei", 11), fg="#94a3b8", bg="#0f172a").pack(anchor="w", padx=20)

        def refresh() -> None:
            for item in tree.get_children():
                tree.delete(item)
            selected_name = goods_combo.get() or goods_names[goods_ids[0]]
            goods_id = next((gid for gid, name in goods_names.items() if name == selected_name), goods_ids[0])
            ref = self.market_reference.get(goods_id, {})
            base_price = float(ref.get("base_price", 10.0))
            injection = float(ref.get("injection_baseline", 0.0))
            demand = float(ref.get("demand_baseline", 0.0))
            for idx, port in enumerate(self.ports):
                adjust = 1.0 + 0.05 * (idx - len(self.ports) / 2)
                price = base_price * adjust
                tree.insert(
                    "",
                    tk.END,
                    values=(
                        port.name,
                        f"{price:.2f}",
                        f"{injection * (1 + 0.02 * idx):.1f}",
                        f"{demand * (1 - 0.03 * idx):.1f}",
                    ),
                )
            info_var.set(
                f"基准{base_price:.2f} 注入基线 {injection:.1f} 需求基{demand:.1f}"
            )

        goods_combo.bind("<<ComboboxSelected>>", lambda _e: refresh())
        refresh()

    def _show_research_lab_window(self) -> None:
        if not self.research_topics:
            messagebox.showerror("缺少研究数据", "未加载研究主题配置，无法打开研究所")
            return

        win = tk.Toplevel(self.root)
        win.title("研究所")
        win.geometry("760x520")
        win.configure(bg="#0f172a")

        rp_var = tk.StringVar(value=f"可用 RP：{self.player_data.get('rp', 0)}")

        header = tk.Frame(win, bg="#0f172a", pady=14)
        header.pack(fill=tk.X)
        tk.Label(header, text="研究主题", font=("SimHei", 18, "bold"), fg="#f8fafc", bg="#0f172a").pack(anchor="w", padx=20)
        tk.Label(header, textvariable=rp_var, font=("SimHei", 11), fg="#94a3b8", bg="#0f172a").pack(anchor="w", padx=20, pady=(4, 0))

        tree = ttk.Treeview(win, columns=("id", "name", "level", "next", "effect"), show="headings", height=12)
        headings = {
            "id": "编号",
            "name": "主题",
            "level": "等级",
            "next": "下一等级 RP",
            "effect": "主要效果",
        }
        widths = {"id": 80, "name": 160, "level": 80, "next": 120, "effect": 280}
        for key, label in headings.items():
            tree.heading(key, text=label)
            tree.column(key, width=widths[key], anchor="center")
        tree.pack(fill=tk.BOTH, expand=True, padx=20, pady=12)

        log_frame = tk.LabelFrame(win, text="研究记录", font=("SimHei", 12, "bold"), fg="#e2e8f0", bg="#0f172a")
        log_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 12))
        log_list = tk.Listbox(log_frame, height=6, font=("SimHei", 11), bg="#111c2f", fg="#e2e8f0")
        log_list.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        def refresh_tree() -> None:
            for item in tree.get_children():
                tree.delete(item)
            for topic in self.research_topics:
                topic_id = topic["id"]
                level = self.research_levels.get(topic_id, 0)
                max_level = topic.get("max_level", 5)
                level_costs = topic.get("level_costs", [])
                next_cost = level_costs[level] if level < len(level_costs) else None
                effect = topic.get("effects", {})
                if "per_level_multiplier" in effect:
                    effect_desc = "倍率提升"
                elif "per_level_addition" in effect:
                    effect_desc = "平滑加成"
                else:
                    effect_desc = effect.get("type", "效果待定")
                tree.insert(
                    "",
                    tk.END,
                    iid=topic_id,
                    values=(
                        topic_id,
                        topic["name"].get("zh_cn", topic_id),
                        f"{level}/{max_level}",
                        f"{next_cost}" if next_cost else "已满",
                        effect_desc,
                    ),
                )

        def push_log(message: str) -> None:
            timestamp = time.strftime("%H:%M:%S")
            entry = f"[{timestamp}] {message}"
            self.research_queue.append({"timestamp": timestamp, "message": message})
            log_list.insert(tk.END, entry)
            log_list.yview_moveto(1.0)

        def upgrade_topic() -> None:
            focus = tree.focus()
            if not focus:
                messagebox.showinfo("操作提示", "请选择要升级的研究主题")
                return
            topic_id = focus
            topic = next((t for t in self.research_topics if t["id"] == topic_id), None)
            if not topic:
                return
            level = self.research_levels.get(topic_id, 0)
            max_level = topic.get("max_level", 5)
            if level >= max_level:
                messagebox.showinfo("研究已满", "该主题已达到最高等级")
                return
            level_costs = topic.get("level_costs", [])
            if level >= len(level_costs):
                messagebox.showinfo("数据缺失", "未定义后续等级成本")
                return
            cost = int(level_costs[level])
            if self.player_data.get("rp", 0) < cost:
                messagebox.showwarning("RP 不足", "研究点不足，无法升级")
                return
            self.player_data["rp"] -= cost
            self.research_levels[topic_id] = level + 1
            rp_var.set(f"可用 RP：{self.player_data.get('rp', 0)}")
            refresh_tree()
            push_log(f"{topic['name']['zh_cn']} 升级Lv.{level + 1}，消{cost} RP")

        button_bar = tk.Frame(win, bg="#0f172a", pady=10)
        button_bar.pack(fill=tk.X)
        tk.Button(
            button_bar,
            text="升级所",
            font=("SimHei", 12),
            width=12,
            command=upgrade_topic,
            bg="#38bdf8",
            fg="#0f172a",
            activebackground="#0ea5e9",
            activeforeground="#0f172a",
            relief=tk.FLAT,
        ).pack(side=tk.LEFT, padx=(20, 0))

        refresh_tree()
        for record in self.research_queue[-10:]:
            log_list.insert(tk.END, f"[{record['timestamp']}] {record['message']}")

    def _show_build_workshop_window(self) -> None:
        win = tk.Toplevel(self.root)
        win.title("建设工坊")
        win.geometry("760x520")
        win.configure(bg="#0f172a")

        header = tk.Frame(win, bg="#0f172a", pady=14)
        header.pack(fill=tk.X)
        tk.Label(header, text="建设项目", font=("SimHei", 18, "bold"), fg="#f8fafc", bg="#0f172a").pack(anchor="w", padx=20)
        tk.Label(header, text=f"金币 {self.player_data.get('gold', 0)} 自有港口 {len(self.owned_port_names)}", font=("SimHei", 11), fg="#94a3b8", bg="#0f172a").pack(anchor="w", padx=20, pady=(4, 0))

        tree = ttk.Treeview(win, columns=("name", "wu", "gold", "benefit"), show="headings", height=12)
        tree.heading("name", text="项目")
        tree.heading("wu", text="工作(WU)")
        tree.heading("gold", text="费用 (金币)")
        tree.heading("benefit", text="主要收益")
        tree.column("name", width=180, anchor="center")
        tree.column("wu", width=120, anchor="center")
        tree.column("gold", width=120, anchor="center")
        tree.column("benefit", width=260, anchor="w")
        tree.pack(fill=tk.BOTH, expand=True, padx=20, pady=12)

        for project in self.build_projects:
            tree.insert(
                "",
                tk.END,
                iid=project["id"],
                values=(project["name"], project["cost_wu"], project["cost_gold"], project["benefit"]),
            )

        queue_frame = tk.LabelFrame(win, text="建设队列", font=("SimHei", 12, "bold"), fg="#e2e8f0", bg="#0f172a")
        queue_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 12))
        queue_list = tk.Listbox(queue_frame, height=6, font=("SimHei", 11), bg="#111c2f", fg="#e2e8f0")
        queue_list.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)
        for item in self.build_queue:
            queue_list.insert(tk.END, item.get("name"))

        def enqueue_project() -> None:
            focus = tree.focus()
            if not focus:
                messagebox.showinfo("操作提示", "请选择要排队的建设项目")
                return
            project = next((p for p in self.build_projects if p["id"] == focus), None)
            if not project:
                return
            cost_gold = project.get("cost_gold", 0)
            if self.player_data.get("gold", 0) < cost_gold:
                messagebox.showwarning("金币不足", "金币不足以启动该建设项目")
                return
            self.player_data["gold"] -= cost_gold
            record = {
                "id": project["id"],
                "name": project["name"],
                "cost_wu": project["cost_wu"],
                "cost_gold": cost_gold,
                "remaining": project["cost_wu"],
                "target_port": self.ship.current_port.name if self.ship.current_port else None,
            }
            self.build_queue.append(record)
            queue_list.insert(tk.END, f"{project['name']} 费用 {cost_gold}")
            self.set_status(f"已排入建设：{project['name']}，扣{cost_gold} 金币", "info")

        tk.Button(
            win,
            text="排入队列",
            font=("SimHei", 12),
            width=12,
            command=enqueue_project,
            bg="#38bdf8",
            fg="#0f172a",
            activebackground="#0ea5e9",
            activeforeground="#0f172a",
            relief=tk.FLAT,
        ).pack(anchor="w", padx=20, pady=(0, 12))

    def _show_ports_directory_window(self) -> None:
        win = tk.Toplevel(self.root)
        win.title("港口总览")
        win.geometry("720x520")
        win.configure(bg="#0f172a")

        tree = ttk.Treeview(win, columns=("name", "type", "country", "owned"), show="headings", height=14)
        tree.heading("name", text="港口")
        tree.heading("type", text="类型")
        tree.heading("country", text="国家/地区")
        tree.heading("owned", text="自用")
        tree.column("name", width=200, anchor="center")
        tree.column("type", width=120, anchor="center")
        tree.column("country", width=120, anchor="center")
        tree.column("owned", width=80, anchor="center")
        tree.pack(fill=tk.BOTH, expand=True, padx=20, pady=16)

        type_map = {1: "基地", 2: "贸易", 3: "暗港"}
        for port in self.ports:
            tree.insert(
                "",
                tk.END,
                iid=port.name,
                values=(
                    port.name,
                    type_map.get(port.type, "港口"),
                    port.country,
                    " if port.name in self.owned_port_names else ",
                ),
            )

        button_bar = tk.Frame(win, bg="#0f172a", pady=10)
        button_bar.pack(fill=tk.X)

        def get_selected_port() -> Optional[Port]:
            focus = tree.focus()
            if not focus:
                return None
            return self._find_port_by_name(focus)

        def focus_port() -> None:
            port = get_selected_port()
            if not port:
                messagebox.showinfo("操作提示", "请选择一个港口")
                return
            self._focus_port_on_map(port.name)
            self.set_status(f"已靠泊 {port.name}", "info")

        def plan_route_to_port() -> None:
            port = get_selected_port()
            if not port:
                messagebox.showinfo("操作提示", "请选择一个港口")
                return
            self.route_planner_prefill = port.name
            self.open_route_planner_placeholder()

        def open_trade_for_port() -> None:
            port = get_selected_port()
            if not port:
                messagebox.showinfo("操作提示", "请选择一个港口")
                return
            self.trade_port_prefill = port.name
            self.open_trade_center_placeholder()

        def open_cargo_for_port() -> None:
            port = get_selected_port()
            if not port:
                messagebox.showinfo("操作提示", "请选择一个港口")
                return
            if self.ship.current_port and self.ship.current_port.name == port.name:
                self.open_cargo_ops_placeholder()
            else:
                messagebox.showinfo("装卸提示", "仅可在当前停靠港口打开装卸面板")

        tk.Button(
            button_bar,
            text="定位地图",
            font=("SimHei", 12),
            width=12,
            command=focus_port,
            bg="#38bdf8",
            fg="#0f172a",
            activebackground="#0ea5e9",
            activeforeground="#0f172a",
            relief=tk.FLAT,
        ).pack(side=tk.LEFT, padx=(20, 10))
        tk.Button(
            button_bar,
            text="规划航线",
            font=("SimHei", 12),
            width=12,
            command=plan_route_to_port,
            bg="#34d399",
            fg="#062b1f",
            activebackground="#059669",
            activeforeground="#ecfdf5",
            relief=tk.FLAT,
        ).pack(side=tk.LEFT, padx=10)
        tk.Button(
            button_bar,
            text="打开贸易",
            font=("SimHei", 12),
            width=12,
            command=open_trade_for_port,
            bg="#f97316",
            fg="#0f172a",
            activebackground="#ea580c",
            activeforeground="#0f172a",
            relief=tk.FLAT,
        ).pack(side=tk.LEFT, padx=10)
        tk.Button(
            button_bar,
            text="装卸面板",
            font=("SimHei", 12),
            width=12,
            command=open_cargo_for_port,
            bg="#64748b",
            fg="#e2e8f0",
            activebackground="#475569",
            activeforeground="#e2e8f0",
            relief=tk.FLAT,
        ).pack(side=tk.LEFT, padx=10)

    def _show_system_menu_window(self) -> None:
        win = tk.Toplevel(self.root)
        win.title("系统菜单")
        win.geometry("420x320")
        win.configure(bg="#0f172a")

        tk.Label(
            win,
            text="系统设置",
            font=("SimHei", 18, "bold"),
            fg="#f8fafc",
            bg="#0f172a",
        ).pack(anchor="w", padx=24, pady=(24, 12))

        save_name = self.current_save or "未命名存"
        tk.Label(
            win,
            text=f"当前存档：{save_name}",
            font=("SimHei", 12),
            fg="#94a3b8",
            bg="#0f172a",
        ).pack(anchor="w", padx=24)

        button_frame = tk.Frame(win, bg="#0f172a", pady=12)
        button_frame.pack(fill=tk.X)

        tk.Button(
            button_frame,
            text="保存游戏",
            font=("SimHei", 12),
            width=14,
            command=self.save_game,
            bg="#38bdf8",
            fg="#0f172a",
            activebackground="#0ea5e9",
            activeforeground="#0f172a",
            relief=tk.FLAT,
        ).pack(anchor="w", padx=24, pady=6)

        def confirm_return() -> None:
            if messagebox.askyesno("返回主界面", "确定返回主菜单？未保存的进度将丢失"):
                self.show_start_page()

        tk.Button(
            button_frame,
            text="返回主菜",
            font=("SimHei", 12),
            width=14,
            command=confirm_return,
            bg="#f97316",
            fg="#0f172a",
            activebackground="#ea580c",
            activeforeground="#0f172a",
            relief=tk.FLAT,
        ).pack(anchor="w", padx=24, pady=6)

        tk.Button(
            button_frame,
            text="关闭",
            font=("SimHei", 12),
            width=14,
            command=win.destroy,
            bg="#334155",
            fg="#e2e8f0",
            activebackground="#1e293b",
            activeforeground="#e2e8f0",
            relief=tk.FLAT,
        ).pack(anchor="w", padx=24, pady=6)

    def show_information_panel(self) -> None:
        messagebox.showinfo("资讯中心", "航运资讯功能建设中，敬请期待")

    # 交易 ---------------------------------------------------------------------
    def show_trade_window(self) -> None:
        trade_win = tk.Toplevel(self.root)
        trade_win.title(f"{self.ship.current_port.name} - 交易所")
        trade_win.geometry("700x500")

        self.trade_status_var = tk.StringVar(value="")
        self.trade_status_label = tk.Label(
            trade_win,
            textvariable=self.trade_status_var,
            font=("SimHei", 11),
            bg="#eeeeee",
            fg="#333333",
            padx=8,
            pady=4,
        )
        self.trade_status_label.place(x=420, y=20)

        tk.Label(trade_win, text="交易所", font=("SimHei", 18, "bold")).place(x=290, y=20)
        tk.Label(
            trade_win,
            text=(
                f"资金：金{self.player_data['gold']} | 钻石 {self.player_data['diamond']} | "
                f"仓位 {len(self.ship.current_cargo)}/4"
            ),
            font=("SimHei", 11),
            fg="#666666",
        ).place(x=180, y=60)

        tk.Label(trade_win, text="港口货物", font=("SimHei", 14, "bold"), fg="#006400").place(x=50, y=100)
        self.draw_buy_area(trade_win)

        tk.Label(trade_win, text="船舱库存", font=("SimHei", 14, "bold"), fg="#c62828").place(x=400, y=100)
        self.draw_sell_area(trade_win)

    def draw_buy_area(self, win: tk.Toplevel) -> None:
        current_port = self.ship.current_port
        if current_port is None:
            return
        current_port.generate_available_cargo()

        for i, cargo in enumerate(current_port.available_cargo):
            price_text = f"金币 {cargo.buy_gold}" if cargo.type == 0 else f"钻石 {cargo.buy_diamond}"
            tk.Label(win, text=f"{cargo.name}\n{price_text}", font=("SimHei", 12), justify=tk.CENTER).place(
                x=50, y=150 + i * 100
            )
            tk.Button(
                win,
                text="购买",
                font=("SimHei", 12),
                width=8,
                command=lambda c=cargo, w=win: self.buy_cargo(c, w),
            ).place(x=120, y=200 + i * 100)

    def draw_sell_area(self, win: tk.Toplevel) -> None:
        if not self.ship.current_cargo:
            tk.Label(win, text="当前没有库存", font=("SimHei", 12), fg="#999999").place(x=420, y=180)
            return

        for i, cargo in enumerate(self.ship.current_cargo):
            price_text = f"金币 {cargo.sell_gold}" if cargo.type == 0 else f"钻石 {cargo.sell_diamond}"
            tk.Label(win, text=f"{cargo.name}\n{price_text}", font=("SimHei", 12), justify=tk.CENTER).place(
                x=400, y=150 + i * 100
            )
            tk.Button(
                win,
                text="出售",
                font=("SimHei", 12),
                width=8,
                command=lambda c=cargo, w=win: self.sell_cargo(c, w),
            ).place(x=470, y=200 + i * 100)

    def buy_cargo(self, cargo: Cargo, win: tk.Toplevel) -> None:
        if cargo.type == 0 and self.player_data["gold"] < cargo.buy_gold:
            self.update_trade_status("金币不足，无法购买", "error")
            return
        if cargo.type == 1 and self.player_data["diamond"] < cargo.buy_diamond:
            self.update_trade_status("钻石不足，无法购买", "error")
            return

        if not self.ship.load_cargo(cargo):
            self.update_trade_status("船舱空间不足（普件，违禁1件）", "warning")
            return

        if cargo.type == 0:
            self.player_data["gold"] -= cargo.buy_gold
        else:
            self.player_data["diamond"] -= cargo.buy_diamond

        self.set_status(f"已入仓 {cargo.name}", "info")
        win.destroy()
        self.trade_status_var = None
        self.trade_status_label = None
        self.show_main_interface()

    def sell_cargo(self, cargo: Cargo, win: tk.Toplevel) -> None:
        sold_cargo = self.ship.unload_cargo(cargo.name)
        if not sold_cargo:
            self.update_trade_status("货物不存在", "error")
            return

        if cargo.type == 0:
            self.player_data["gold"] += cargo.sell_gold
        else:
            self.player_data["diamond"] += cargo.sell_diamond

        self.set_status(f"已提交 {cargo.name}", "info")
        win.destroy()
        self.trade_status_var = None
        self.trade_status_label = None
        self.show_main_interface()

    def show_route_planner(self) -> None:
        """Placeholder: route planner pending."""
        self.set_status("Route planner UI is still under construction.", "warning")
        self.show_main_interface()

    def show_market_overview(self) -> None:
        """Placeholder: market overview pending."""
        self.set_status("Market overview is under construction.", "warning")
        self.show_main_interface()

    # 港口 ---------------------------------------------------------------------
    def show_port_list(self) -> None:
        port_win = tk.Toplevel(self.root)
        port_win.title("港口总览")
        port_win.title("港口总览")
        for i, port in enumerate(self.ports):
            if port == self.ship.current_port:
                tk.Label(port_win, text=f"{port.name}（当前）", font=("SimHei", 12, "bold"), fg="#006400").place(
                    x=150, y=40 + i * 40
                )
            else:
                tk.Button(
                    port_win,
                    text=port.name,
                    font=("SimHei", 12),
                    width=15,
                    command=lambda p=port, w=port_win: self.switch_port(p, w),
                ).place(x=120, y=40 + i * 40)

    def switch_port(self, port: Port, win: tk.Toplevel) -> None:
        self.ship.current_port = port
        self.set_status(f"已抵达 {port.name}", "info")
        win.destroy()
        self.show_main_interface()

    # 存档 ---------------------------------------------------------------------
    def save_game(self) -> None:
        if not self.current_save:
            self.set_status("尚未选择存档，无法保存", "error")
            self.show_main_interface()
            return

        payload = self.build_save_payload()
        if "created_at" not in payload and self.current_save_data.get("created_at"):
            payload["created_at"] = self.current_save_data["created_at"]
        payload["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")

        save_path = save_game_state(self.current_save, payload)
        self.current_save_data = dict(payload)
        self.set_status(f"已备份到 {save_path}", "info")
        self.show_main_interface()

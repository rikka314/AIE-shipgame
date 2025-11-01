import time
import tkinter as tk
from tkinter import messagebox
from typing import Any, Dict

from src.config.constants import DEFAULT_SAVE_NAME, HERO_SELECTIONS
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


class GameGUI:
    """主界面控制器，负责呈现与调度所有交互。"""

    def __init__(self) -> None:
        # 初始化窗口
        self.root = tk.Tk()
        self.root.title("航海贸易游戏")
        self.root.geometry("1000x750")
        self.root.resizable(False, False)

        # 初始化数据
        self.current_save: str | None = None
        self.selected_mode: str = "单人冒险"
        self.selected_hero: str | None = None
        self.hero_index: int = 0
        self.is_new_save: bool = False
        self.current_save_data: Dict[str, Any] = {}

        self.ports = create_ports()
        self.ship = create_ship(self.ports[0])
        self.selected_start_port: Port | None = self.ship.current_port
        self.player_data = create_player_state()

        self.canvas: tk.Canvas | None = None
        self.status_message: str = ""
        self.status_level: str = "info"
        self.trade_status_var: tk.StringVar | None = None
        self.trade_status_label: tk.Label | None = None

        self.ensure_test_save()
        self.show_start_page()
        self.root.mainloop()

    def set_status(self, message: str, level: str = "info") -> None:
        self.status_message = message
        self.status_level = level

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

    # 通用工具 -----------------------------------------------------------------
    def clear_all_widgets(self) -> None:
        for widget in self.root.winfo_children():
            widget.destroy()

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
            text="新游戏",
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
        dialog.title("创建新存档")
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
                error_var.set("用户名不能为空")
                return
            if any(ch in '<>:"/\\|?*' for ch in name):
                error_var.set("名称包含非法字符")
                return
            if save_exists(name):
                error_var.set("该存档已存在，请换一个名字")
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
            messagebox.showinfo("没有存档", "未找到任何存档，请先开始新游戏。")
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
            messagebox.showerror("加载失败", f"存档「{save_name}」不存在。")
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
            self.set_status(f"船长 {hero_name}，请选择起始港口。", "info")
            self.show_start_port_select()
        else:
            self.is_new_save = False
            self.set_status(f"船长 {hero_name}，欢迎登舰。", "info")
            self.show_main_interface()

    def show_start_port_select(self) -> None:
        self.clear_all_widgets()
        self.root.configure(bg="#eef2ff")

        header = tk.Frame(self.root, bg="#eef2ff")
        header.pack(fill=tk.X, pady=(60, 20))

        save_name = self.current_save or "新建存档"
        hero_name = self.selected_hero or "未命名船长"
        tk.Label(
            header,
            text=f"存档「{save_name}」",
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
            text="不同港口拥有不同定位，启航后仍可访问其他港口。",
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
        type_map = {1: "基地港", 2: "贸易港", 3: "暗港"}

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
                text="从这里出发",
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
        self.set_status(f"船队已从 {port.name} 启航。", "info")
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

    # 主界面 -------------------------------------------------------------------
    def show_main_interface(self) -> None:
        self.clear_all_widgets()

        top_bar = tk.Frame(self.root, bg="#1f2a44", height=18)
        top_bar.pack(fill=tk.X)
        top_bar.pack_propagate(False)

        def create_status_label(parent: tk.Widget, text: str, bold: bool = False) -> tk.Label:
            font_style = ("SimHei", 10, "bold") if bold else ("SimHei", 10)
            return tk.Label(parent, text=text, font=font_style, fg="#f0f4ff", bg=parent["bg"], padx=6)

        left_bar = tk.Frame(top_bar, bg="#1f2a44")
        left_bar.pack(side=tk.LEFT, padx=12)
        create_status_label(left_bar, f"存档 {self.current_save or '未命名'}").pack(side=tk.LEFT)
        create_status_label(left_bar, f"英雄 {self.selected_hero or '未选择'}").pack(side=tk.LEFT, padx=(8, 0))
        create_status_label(left_bar, f"金币 {self.player_data.get('gold', 0)}").pack(side=tk.LEFT, padx=(8, 0))

        center_bar = tk.Frame(top_bar, bg="#1f2a44")
        center_bar.pack(side=tk.LEFT, expand=True, fill=tk.BOTH)
        tk.Label(
            center_bar,
            text=f"第 {self.player_data.get('round', 1)} 回合",
            font=("SimHei", 12, "bold"),
            fg="#f7f9ff",
            bg="#1f2a44",
        ).pack(expand=True)

        right_bar = tk.Frame(top_bar, bg="#1f2a44")
        right_bar.pack(side=tk.RIGHT, padx=12)
        create_status_label(right_bar, f"段位 {self.player_data.get('rank', '未知')}").pack(side=tk.LEFT)
        honor_value = self.player_data.get("honor", 0)
        create_status_label(right_bar, f"荣誉 {honor_value}").pack(side=tk.LEFT, padx=(8, 0))

        sub_bar = tk.Frame(self.root, bg="#243355", height=24)
        sub_bar.pack(fill=tk.X)
        sub_bar.pack_propagate(False)

        self.draw_round_button(sub_bar, 20, 2, 82, 24, "港口", "#ffd166", "#1f2a44", self.show_port_list, font=("SimHei", 11))
        self.draw_round_button(sub_bar, 116, 2, 82, 24, "贸易", "#06d6a0", "#1f2a44", self.show_trade_window, font=("SimHei", 11))
        self.draw_round_button(sub_bar, 212, 2, 82, 24, "行情", "#4cc9f0", "#1f2a44", self.show_market_overview, font=("SimHei", 11))
        self.draw_round_button(sub_bar, 308, 2, 82, 24, "资讯", "#f472b6", "#1f2a44", self.show_information_panel, font=("SimHei", 11))

        if self.status_message:
            color_map = {
                "info": ("#dcedc8", "#1b5e20"),
                "warning": ("#ffe0b2", "#e65100"),
                "error": ("#ffcdd2", "#c62828"),
            }
            msg_bg, msg_fg = color_map.get(self.status_level, color_map["info"])
            message_bar = tk.Frame(self.root, bg=msg_bg, height=22)
            message_bar.pack(fill=tk.X)
            message_bar.pack_propagate(False)
            tk.Label(
                message_bar,
                text=self.status_message,
                font=("SimHei", 10),
                fg=msg_fg,
                bg=msg_bg,
                padx=12,
            ).pack(side=tk.LEFT, padx=16)
            self.status_message = ""
            self.status_level = "info"

        current_port = self.ship.current_port
        summary_text = (
            f"模式「{self.selected_mode}」 | 钻石 {self.player_data.get('diamond', 0)} | "
            f"当前位置：{current_port.name if current_port else '未知'}"
        )
        tk.Label(self.root, text=summary_text, font=("SimHei", 11), bg="#e0e0e0").pack(fill=tk.X, pady=6)

        self.canvas = tk.Canvas(self.root, width=900, height=500, bg="#a0c8ff")
        self.canvas.pack(padx=50, pady=16)

        if current_port is None:
            raise RuntimeError("当前港口未初始化")

        x, y = current_port.pos
        port_color = "#ff4444" if current_port.type == 1 else "#ffcc99" if current_port.type == 2 else "#aa66cc"

        self.canvas.create_oval(x - 10, y - 10, x + 10, y + 10, fill=port_color, outline="#000", width=2)
        self.canvas.create_text(x, y - 15, text=current_port.name, font=("SimHei", 10, "bold"))
        self.canvas.create_polygon(x, y - 8, x - 8, y + 4, x + 8, y + 4, fill="#ff0000", outline="#000")

        save_btn = tk.Button(self.canvas, text="保存游戏", font=("SimHei", 10), width=10, command=self.save_game)
        menu_btn = tk.Button(
            self.canvas, text="返回主菜单", font=("SimHei", 10), width=10, command=self.show_start_page
        )
        self.canvas.create_window(24, 492, anchor="sw", window=save_btn)
        self.canvas.create_window(142, 492, anchor="sw", window=menu_btn)

    def show_information_panel(self) -> None:
        messagebox.showinfo("资讯中心", "航运资讯功能建设中，敬请期待。")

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
                f"资金：金币 {self.player_data['gold']} | 钻石 {self.player_data['diamond']} | "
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
            self.update_trade_status("金币不足，无法购买。", "error")
            return
        if cargo.type == 1 and self.player_data["diamond"] < cargo.buy_diamond:
            self.update_trade_status("钻石不足，无法购买。", "error")
            return

        if not self.ship.load_cargo(cargo):
            self.update_trade_status("船舱空间不足（普通3件，违禁1件）。", "warning")
            return

        if cargo.type == 0:
            self.player_data["gold"] -= cargo.buy_gold
        else:
            self.player_data["diamond"] -= cargo.buy_diamond

        self.set_status(f"已购买 {cargo.name}", "info")
        win.destroy()
        self.trade_status_var = None
        self.trade_status_label = None
        self.show_main_interface()

    def sell_cargo(self, cargo: Cargo, win: tk.Toplevel) -> None:
        sold_cargo = self.ship.unload_cargo(cargo.name)
        if not sold_cargo:
            self.update_trade_status("货物不存在。", "error")
            return

        if cargo.type == 0:
            self.player_data["gold"] += cargo.sell_gold
        else:
            self.player_data["diamond"] += cargo.sell_diamond

        self.set_status(f"已卖出 {cargo.name}", "info")
        win.destroy()
        self.trade_status_var = None
        self.trade_status_label = None
        self.show_main_interface()

    def show_route_planner(self) -> None:
        """占位：航线绘制功能入口。"""
        self.set_status("航线规划工具尚未接入，请与航线模块同学对接。", "warning")
        self.show_main_interface()

    def show_market_overview(self) -> None:
        """占位：行情总览入口。"""
        self.set_status("行情模块尚未开放，敬请期待。", "warning")
        self.show_main_interface()

    # 港口 ---------------------------------------------------------------------
    def show_port_list(self) -> None:
        port_win = tk.Toplevel(self.root)
        port_win.title("切换港口")
        port_win.geometry("400x300")

        for i, port in enumerate(self.ports):
            if port == self.ship.current_port:
                tk.Label(port_win, text=f"★ {port.name}（当前）", font=("SimHei", 12, "bold"), fg="#006400").place(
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
            self.set_status("尚未选择存档，无法保存。", "error")
            self.show_main_interface()
            return

        payload = self.build_save_payload()
        if "created_at" not in payload and self.current_save_data.get("created_at"):
            payload["created_at"] = self.current_save_data["created_at"]
        payload["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")

        save_path = save_game_state(self.current_save, payload)
        self.current_save_data = dict(payload)
        self.set_status(f"已保存至 {save_path}", "info")
        self.show_main_interface()

import time
import tkinter as tk

from src.config.constants import HERO_SELECTIONS, PLAYER_SAVE_SLOTS, SYSTEM_SAVE_SLOTS
from src.models.cargo import Cargo
from src.models.port import Port
from src.services.generators import create_player_state, create_ports, create_ship
from src.services.persistence import (
    delete_save,
    load_custom_saves,
    save_custom_saves,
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
        self.selected_mode: str | None = None
        self.selected_hero: str | None = None

        self.ports = create_ports()
        self.ship = create_ship(self.ports[0])
        self.player_data = create_player_state()

        self.canvas: tk.Canvas | None = None
        self.status_message: str = ""
        self.status_level: str = "info"
        self.save_status_message: str = ""
        self.mode_status_message: str = ""
        self.hero_status_message: str = ""
        self.trade_status_var: tk.StringVar | None = None
        self.trade_status_label: tk.Label | None = None

        self.show_save_select()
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
        radius = 24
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

    # 存档流程 -----------------------------------------------------------------
    def show_save_select(self) -> None:
        self.clear_all_widgets()
        self.root.configure(bg="#f8f8ff")
        if self.save_status_message:
            tk.Label(
                self.root,
                text=self.save_status_message,
                font=("SimHei", 12),
                fg="#1b5e20",
                bg="#dcedc8",
                padx=12,
                pady=6,
            ).place(x=340, y=70)
            self.save_status_message = ""
        tk.Label(self.root, text="选择存档进度", font=("SimHei", 32, "bold"), bg="#f8f8ff").place(x=370, y=120)
        tk.Label(self.root, text="可以新建或选择已有存档", font=("SimHei", 12), fg="#888888", bg="#f8f8ff").place(
            x=420, y=180
        )

        player_saves = PLAYER_SAVE_SLOTS
        system_saves = SYSTEM_SAVE_SLOTS
        custom_saves = load_custom_saves()

        left_x = 240
        right_x = 480
        custom_x = 720
        start_y = 260
        btn_gap = 140

        for i, save_name in enumerate(player_saves):
            self.draw_round_button(
                self.root,
                left_x,
                start_y + i * btn_gap,
                180,
                60,
                save_name,
                "#ffffff",
                "#222222",
                lambda s=save_name: self.confirm_save(s),
            )

        for i, save_name in enumerate(system_saves):
            self.draw_round_button(
                self.root,
                right_x,
                start_y + i * btn_gap,
                180,
                60,
                save_name,
                "#ffffff",
                "#222222",
                lambda s=save_name: self.confirm_save(s),
            )

        self.draw_round_button(
            self.root,
            right_x,
            start_y + len(system_saves) * btn_gap,
            180,
            60,
            "创建新存档",
            "#4caf50",
            "black",
            self.create_new_save_window,
            font=("SimHei", 16),
        )

        if custom_saves:
            tk.Label(self.root, text="自定义存档", font=("SimHei", 16, "bold"), bg="#f8f8ff").place(
                x=custom_x, y=start_y - 50
            )
            for i, save_name in enumerate(custom_saves):
                self.draw_round_button(
                    self.root,
                    custom_x,
                    start_y + i * btn_gap,
                    180,
                    60,
                    save_name,
                    "#ffffff",
                    "#222222",
                    lambda s=save_name: self.confirm_save(s),
                )
                self.draw_round_button(
                    self.root,
                    custom_x + 200,
                    start_y + i * btn_gap + 10,
                    48,
                    40,
                    "",
                    "#fff0f0",
                    "#e53935",
                    lambda s=save_name: self.confirm_delete_save(s, "custom"),
                    font=("Arial", 18),
                    icon="🗑️",
                )

    def confirm_save(self, save_name: str) -> None:
        self.current_save = save_name
        self.show_mode_select()

    def show_mode_select(self) -> None:
        self.clear_all_widgets()
        tk.Label(
            self.root,
            text=f"存档「{self.current_save}」 - 选择游戏模式",
            font=("SimHei", 24, "bold"),
        ).place(x=220, y=100)
        if self.mode_status_message:
            tk.Label(
                self.root,
                text=self.mode_status_message,
                font=("SimHei", 12),
                fg="#d84315",
                bg="#fff3e0",
                padx=10,
                pady=6,
            ).place(x=220, y=160)
            self.mode_status_message = ""

        tk.Button(
            self.root,
            text="单人模式",
            font=("SimHei", 16),
            width=12,
            height=2,
            command=lambda: self.confirm_mode("单人模式"),
        ).place(x=300, y=220)

        tk.Button(
            self.root,
            text="多人模式",
            font=("SimHei", 16),
            width=12,
            height=2,
            command=self.show_multiplayer_not_ready,
        ).place(x=300, y=320)

        tk.Button(
            self.root,
            text="返回存档",
            font=("SimHei", 12),
            width=12,
            command=self.show_save_select,
        ).place(x=300, y=420)

    def show_multiplayer_not_ready(self) -> None:
        self.mode_status_message = "多人模式暂未开放"
        self.show_mode_select()

    def confirm_mode(self, mode_name: str) -> None:
        self.selected_mode = mode_name
        self.show_hero_select()

    def show_hero_select(self) -> None:
        self.clear_all_widgets()
        tk.Label(
            self.root,
            text=f"存档「{self.current_save}」 - {self.selected_mode} - 选择英雄",
            font=("SimHei", 22, "bold"),
        ).place(x=180, y=100)
        if self.hero_status_message:
            tk.Label(
                self.root,
                text=self.hero_status_message,
                font=("SimHei", 12),
                fg="#d84315",
                bg="#fff3e0",
                padx=10,
                pady=6,
            ).place(x=180, y=160)
            self.hero_status_message = ""

        for i, hero in enumerate(HERO_SELECTIONS):
            self.draw_round_button(
                self.root,
                300,
                200 + i * 70,
                180,
                50,
                hero,
                "#ffffff",
                "#222222",
                lambda h=hero: self.confirm_hero(h),
                font=("SimHei", 16),
            )

        self.draw_round_button(
            self.root,
            540,
            540,
            140,
            44,
            "自定义英雄",
            "#e0e0e0",
            "#888888",
            self.show_create_hero_no_permission,
            font=("SimHei", 13),
        )

        tk.Button(
            self.root,
            text="返回模式",
            font=("SimHei", 12),
            width=12,
            command=self.show_mode_select,
        ).place(x=300, y=570)

    def show_create_hero_no_permission(self) -> None:
        self.hero_status_message = "尚未开放自定义英雄功能"
        self.show_hero_select()

    def confirm_hero(self, hero_name: str) -> None:
        self.selected_hero = hero_name
        self.show_main_interface()

    # 主界面 -------------------------------------------------------------------
    def show_main_interface(self) -> None:
        self.clear_all_widgets()

        status_frame = tk.Frame(self.root, bg="#2b3a55", height=48)
        status_frame.pack(fill=tk.X)

        def add_status(text: str) -> None:
            tk.Label(
                status_frame,
                text=text,
                font=("SimHei", 13),
                fg="#f1f1f1",
                bg="#2b3a55",
                padx=20,
            ).pack(side=tk.LEFT)

        add_status(f"金币：{self.player_data.get('gold', 0)}")
        add_status(f"段位：{self.player_data.get('rank', '未知')}（{self.player_data.get('stars', 0)}★）")
        add_status(f"回合：{self.player_data.get('round', 1)}")
        tk.Label(status_frame, bg="#2b3a55").pack(side=tk.LEFT, expand=True, fill=tk.X)

        if self.status_message:
            color_map = {
                "info": ("#dcedc8", "#1b5e20"),
                "warning": ("#ffe0b2", "#e65100"),
                "error": ("#ffcdd2", "#c62828"),
            }
            bg_color, fg_color = color_map.get(self.status_level, color_map["info"])
            tk.Label(
                status_frame,
                text=self.status_message,
                font=("SimHei", 12),
                fg=fg_color,
                bg=bg_color,
                padx=14,
                pady=6,
            ).pack(side=tk.RIGHT, padx=20)
            self.status_message = ""
            self.status_level = "info"

        current_port = self.ship.current_port
        summary_text = (
            f"存档「{self.current_save}」 | 模式「{self.selected_mode}」 | "
            f"英雄「{self.selected_hero}」 | 钻石 {self.player_data.get('diamond', 0)} | "
            f"当前位置：{current_port.name if current_port else '未知'}"
        )
        tk.Label(self.root, text=summary_text, font=("SimHei", 12), bg="#e0e0e0").pack(fill=tk.X, pady=10)

        self.canvas = tk.Canvas(self.root, width=900, height=500, bg="#a0c8ff")
        self.canvas.pack(padx=50, pady=20)

        if current_port is None:
            raise RuntimeError("当前港口未初始化")

        x, y = current_port.pos
        port_color = "#ff4444" if current_port.type == 1 else "#ffcc99" if current_port.type == 2 else "#aa66cc"

        self.canvas.create_oval(x - 10, y - 10, x + 10, y + 10, fill=port_color, outline="#000", width=2)
        self.canvas.create_text(x, y - 15, text=current_port.name, font=("SimHei", 10, "bold"))
        self.canvas.create_polygon(x, y - 8, x - 8, y + 4, x + 8, y + 4, fill="#ff0000", outline="#000")

        tk.Button(self.root, text="货物交易", font=("SimHei", 16), width=12, command=self.show_trade_window).place(
            x=150, y=670
        )
        tk.Button(self.root, text="绘制航线", font=("SimHei", 16), width=12, command=self.show_route_planner).place(
            x=300, y=670
        )
        tk.Button(self.root, text="切换港口", font=("SimHei", 16), width=12, command=self.show_port_list).place(
            x=450, y=670
        )
        tk.Button(self.root, text="保存游戏", font=("SimHei", 16), width=12, command=self.save_game).place(x=600, y=670)
        tk.Button(self.root, text="返回主菜单", font=("SimHei", 16), width=12, command=self.show_save_select).place(
            x=800, y=670
        )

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
        if self.current_save is None:
            self.set_status("尚未选择存档名，无法保存。", "error")
            self.show_main_interface()
            return

        payload = {
            "save_name": self.current_save,
            "mode": self.selected_mode,
            "hero": self.selected_hero,
            "player_data": self.player_data,
            "ship_cargo": [cargo.to_dict() for cargo in self.ship.current_cargo],
            "current_port": self.ship.current_port.name if self.ship.current_port else None,
            "save_time": time.strftime("%Y-%m-%d %H:%M:%S"),
        }

        save_path = save_game_state(self.current_save, payload)
        self.set_status(f"已保存至 {save_path}", "info")
        self.show_main_interface()

    def create_new_save_window(self) -> None:
        win = tk.Toplevel(self.root)
        win.title("创建新存档")
        win.geometry("320x180")
        win.resizable(False, False)

        error_var = tk.StringVar(value="")
        tk.Label(win, textvariable=error_var, font=("SimHei", 11), fg="#d32f2f").place(x=30, y=20)
        tk.Label(win, text="输入新存档名称：", font=("SimHei", 13)).place(x=30, y=30)
        entry = tk.Entry(win, font=("SimHei", 14), width=18)
        entry.place(x=30, y=65)
        entry.focus_set()

        def cancel() -> None:
            win.destroy()

        def confirm() -> None:
            name = entry.get().strip()
            if not name:
                error_var.set("存档名不能为空")
                return

            existing_names = PLAYER_SAVE_SLOTS + SYSTEM_SAVE_SLOTS + load_custom_saves()
            if name in existing_names:
                error_var.set("存档名已存在")
                return

            custom_saves = load_custom_saves()
            custom_saves.append(name)
            save_custom_saves(custom_saves)
            self.save_status_message = f"已创建存档「{name}」"
            win.destroy()
            self.show_save_select()

        tk.Button(
            win,
            text="✖",
            font=("Arial", 22, "bold"),
            width=4,
            height=2,
            bg="#ffcdd2",
            fg="#e53935",
            activebackground="#ffcdd2",
            activeforeground="#b71c1c",
            borderwidth=0,
            command=cancel,
        ).place(x=40, y=110)
        tk.Button(
            win,
            text="✔",
            font=("Arial", 22, "bold"),
            width=4,
            height=2,
            bg="#c8e6c9",
            fg="#43a047",
            activebackground="#c8e6c9",
            activeforeground="#1b5e20",
            borderwidth=0,
            command=confirm,
        ).place(x=180, y=110)

    def confirm_delete_save(self, save_name: str, save_type: str) -> None:
        win = tk.Toplevel(self.root)
        win.title("删除存档")
        win.geometry("320x180")
        win.resizable(False, False)

        tk.Label(win, text="是否永久删除该存档？", font=("SimHei", 14, "bold")).place(x=50, y=40)

        def cancel() -> None:
            win.destroy()

        def confirm() -> None:
            if save_type == "player":
                delete_save(save_name)
            elif save_type == "custom":
                custom_saves = load_custom_saves()
                if save_name in custom_saves:
                    custom_saves.remove(save_name)
                    save_custom_saves(custom_saves)
                delete_save(save_name)
            self.save_status_message = f"已删除存档「{save_name}」"
            win.destroy()
            self.show_save_select()

        tk.Button(
            win,
            text="✖",
            font=("Arial", 22, "bold"),
            width=4,
            height=2,
            bg="#ffcdd2",
            fg="#e53935",
            activebackground="#ffcdd2",
            activeforeground="#b71c1c",
            borderwidth=0,
            command=cancel,
        ).place(x=40, y=110)
        tk.Button(
            win,
            text="✔",
            font=("Arial", 22, "bold"),
            width=4,
            height=2,
            bg="#c8e6c9",
            fg="#43a047",
            activebackground="#c8e6c9",
            activeforeground="#1b5e20",
            borderwidth=0,
            command=confirm,
        ).place(x=180, y=110)

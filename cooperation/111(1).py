# ==============================================
# 航海贸易游戏
# ==============================================

# -------------------------- 全局依赖导入（仅一次） --------------------------
import json
import os
import random
import time
from pathlib import Path
import webbrowser
from typing import List, Dict, Optional, Union
import tkinter as tk
from tkinter import messagebox
# -------------------------- 模块1：基础数据（配置常量+核心类） --------------------------
# 1.1 基础配置常量
"""
定义了游戏的基本参数和初始状态
CARGO_CONFIG 区分了普通货物（type=0）和违禁货物（type=1）
PORT_CONFIG 定义了不同类型的港口（基地港、NPC港、走私港）
SHIP_CARGO_LIMIT 限制了船只载货能力（3普通+1违禁）"""

INIT_GOLD = 100        
INIT_DIAMOND = 10      
RANK_CONFIG = {
    "水手": 5, "少尉": 5, "中尉": 5, "上尉": 5, "少校": 5,
    "中校": 5, "上校": 5, "少将": 5, "中将": 5, "上将": 5, "航海王": 0
}# 等级系统配置
CARGO_CONFIG = [
    {"name": "泡面", "type": 0, "buy_gold": 5, "buy_diamond": 0, "sell_gold": 3, "sell_diamond": 0},
    {"name": "香肠", "type": 0, "buy_gold": 10, "buy_diamond": 0, "sell_gold": 7, "sell_diamond": 0},
    {"name": "面包", "type": 0, "buy_gold": 20, "buy_diamond": 0, "sell_gold": 14, "sell_diamond": 0},
    {"name": "枪支", "type": 1, "buy_gold": 0, "buy_diamond": 5, "sell_gold": 0, "sell_diamond": 3},
    {"name": "毒品", "type": 1, "buy_gold": 0, "buy_diamond": 10, "sell_gold": 0, "sell_diamond": 7}
]# 货物配置（名称、类型、购买/出售价格）
PORT_CONFIG = [
    {"name": "深圳港", "type": 1, "country": "中国", "pos": (230, 360), "desc": "初始位置"},
    {"name": "伦敦港", "type": 2, "country": "英国", "pos": (400, 150), "desc": "NPC港"},
    {"name": "纽约港", "type": 2, "country": "美国", "pos": (600, 200), "desc": "NPC港"},
    {"name": "东京港", "type": 2, "country": "日本", "pos": (250, 400), "desc": "NPC港"},
    {"name": "达喀尔暗港", "type": 3, "country": "塞内加尔", "pos": (320, 120), "desc": "走私港"}
]# 港口配置（名称、类型、国家、位置、描述）
SHIP_CARGO_LIMIT = {"max_normal": 3, "max_forbidden": 1}# 船只载货限制
SAVE_DIR = os.path.join(os.path.dirname(__file__), "shipping_game_saves")
os.makedirs(SAVE_DIR, exist_ok=True)  # 自动创建存档目录
HERO_NAMES = ["黄建华", "徐宁泽", "徐扬生"]# 自动创建存档目录

# 配置目录（用于存放坐标 JSON）
CONFIG_DIR = os.path.join(os.path.dirname(__file__), "config")
os.makedirs(CONFIG_DIR, exist_ok=True)

# 默认坐标（作为 JSON 缺失时的回退与初始化模板）
DEFAULT_PORT_LATLON = {
    "深圳港": (22.5431, 114.0579),
    "伦敦港": (51.5074, -0.1278),
    "纽约港": (40.7128, -74.0060),
    "东京港": (35.6762, 139.6503),
    "达喀尔暗港": (14.7167, -17.4677),
}

def load_port_latlon(file_path: str) -> Dict[str, tuple]:
    """从 JSON 文件加载港口经纬度；若不存在则用默认值生成模板并返回默认映射。"""
    # 目标结构：{"港口名": {"lat": 0.0, "lon": 0.0}}
    if not os.path.exists(file_path):
        # 用默认数据初始化一个模板文件
        seed = {k: {"lat": v[0], "lon": v[1]} for k, v in DEFAULT_PORT_LATLON.items()}
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(seed, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
        return {k: (v[0], v[1]) for k, v in DEFAULT_PORT_LATLON.items()}
    # 文件存在则读取
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        result: Dict[str, tuple] = {}
        for name, obj in data.items():
            try:
                lat = float(obj.get("lat"))
                lon = float(obj.get("lon"))
                result[name] = (lat, lon)
            except Exception:
                continue
        # 若读取后为空，回退默认
        if not result:
            return {k: (v[0], v[1]) for k, v in DEFAULT_PORT_LATLON.items()}
        return result
    except Exception:
        # 解析失败，回退默认
        return {k: (v[0], v[1]) for k, v in DEFAULT_PORT_LATLON.items()}

# 1.2 核心类
class Cargo:
    """货物类：存储货物属性和交易价格"""
    def __init__(self, name: str, type: int, buy_gold: int, buy_diamond: int, sell_gold: int, sell_diamond: int):
        self.name = name
        self.type = type  # 0=普通货，1=违禁货
        self.buy_gold = buy_gold
        self.buy_diamond = buy_diamond
        self.sell_gold = sell_gold
        self.sell_diamond = sell_diamond

    def to_dict(self) -> Dict:
        return vars(self)  # 返回属性字典,包含所有实例属性,等同于 {
                            # 'name': self.name,
                            # 'type': self.type,
                            # 'buy_gold': self.buy_gold,
                            # 'buy_diamond': self.buy_diamond,
                            # 'sell_gold': self.sell_gold,
                            # 'sell_diamond': self.sell_diamond
                            # }

    @staticmethod  # 静态方法，@代表装饰器，等同于 Cargo.from_dict(data)
    def from_dict(data: Dict) -> "Cargo":
        return Cargo(**data)  # 通过字典解包创建实例,等同于 Cargo(
                              # name=data["name"],
                              # type=data["type"],
                              # buy_gold=data["buy_gold"],
                              # buy_diamond=data["buy_diamond"],
                              # sell_gold=data["sell_gold"],
                              # sell_diamond=data["sell_diamond"]
                              # )


class Port:
    """港口类：管理港口属性和可售货物"""
    def __init__(self, name: str, type: int, country: str, pos: tuple, desc: str):
        self.name = name
        self.type = type  # 1=基地港，2=NPC港，3=走私港
        self.country = country
        self.pos = pos
        self.desc = desc
        self.available_cargo: List[Cargo] = []

    def generate_available_cargo(self):
        """生成港口可售货物（普通港必出泡面）"""
        self.available_cargo.clear()
        if self.type in [1, 2]:  # 普通港口
            # 确保泡面必出
            noodle_cfg = next(c for c in CARGO_CONFIG if c["name"] == "泡面")
            self.available_cargo.append(Cargo(**noodle_cfg))
            # 随机添加1种其他普通货
            other_normal = [c for c in CARGO_CONFIG if c["type"] == 0 and c["name"] != "泡面"]
            if other_normal:
                self.available_cargo.append(Cargo(** random.choice(other_normal)))
        else:  # 走私港
            forbidden = [c for c in CARGO_CONFIG if c["type"] == 1]
            self.available_cargo.extend([Cargo(**cfg) for cfg in random.sample(forbidden, 2)])


class Ship:
    """船只类：管理载货和当前港口"""
    def __init__(self):
        self.current_cargo: List[Cargo] = []
        self.current_port: Optional[Port] = None

    def load_cargo(self, cargo: Cargo) -> bool:
        """装货：检查载货限制（3普通+1违禁）"""
        normal_cnt = len([c for c in self.current_cargo if c.type == 0])
        forbid_cnt = len([c for c in self.current_cargo if c.type == 1])
        if (cargo.type == 0 and normal_cnt < 3) or (cargo.type == 1 and forbid_cnt < 1):
            self.current_cargo.append(cargo)
            return True
        return False

    def unload_cargo(self, cargo_name: str) -> Optional[Cargo]:
        """卸货：根据名称移除货物（用于售卖）"""
        for idx, cargo in enumerate(self.current_cargo):
            if cargo.name == cargo_name:
                return self.current_cargo.pop(idx)
        return None


# -------------------------- 模块2：图形界面（交互逻辑） --------------------------
CUSTOM_SAVE_FILE = os.path.join(SAVE_DIR, "custom_saves.json")

def load_custom_saves():
    if os.path.exists(CUSTOM_SAVE_FILE):
        with open(CUSTOM_SAVE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_custom_saves(saves):
    with open(CUSTOM_SAVE_FILE, "w", encoding="utf-8") as f:
        json.dump(saves, f, ensure_ascii=False, indent=2)

class GameGUI:
    """游戏界面主类：所有交互逻辑"""
    # 为类型检查器提供类级属性提示，避免误报
    ship: 'Ship'
    player_data: Dict
    port_latlon_file: str
    port_latlon: Dict[str, tuple]
    def __init__(self):
        # 初始化主窗口
        self.root = tk.Tk()
        self.root.title("航海贸易游戏")
        self.root.geometry("1000x750")  # 改大窗口
        self.root.resizable(False, False)

        # 初始化游戏数据
        self.current_save = None
        self.selected_mode = None
        self.selected_hero = None
        self.ports = [Port(** cfg) for cfg in PORT_CONFIG]
        self.ship = Ship()
        self.ship.current_port = self.ports[0]  # 初始在深圳港
        self.player_data = {"gold": INIT_GOLD, "diamond": INIT_DIAMOND, "rank": "水手", "stars": 0}

        # 加载坐标配置
        """try:
            self.port_latlon_file = os.path.join(CONFIG_DIR, "ports_latlon.json")
            self.port_latlon = load_port_latlon(self.port_latlon_file)
        except Exception as e:
            print(f"加载坐标配置失败: {e}")
            self.port_latlon = DEFAULT_PORT_LATLON
        """
        self.port_latlon = DEFAULT_PORT_LATLON
        # 启动游戏
        self.show_save_select()
        self.root.mainloop()

    # 工具方法：清空界面
    def clear_all_widgets(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    # -------------------------- 游戏流程界面 --------------------------
    def draw_round_button(self, parent, x, y, w, h, text, color, fg, command, font=("SimHei", 20), icon=None):
        """在parent上画一个圆角按钮，支持文字和可选图标"""
        radius = 24
        canvas = tk.Canvas(parent, width=w, height=h, highlightthickness=0, bg=parent["bg"])
        # 画圆角矩形
        canvas.create_arc((0, 0, radius*2, radius*2), start=90, extent=90, fill=color, outline=color)
        canvas.create_arc((w-radius*2, 0, w, radius*2), start=0, extent=90, fill=color, outline=color)
        canvas.create_arc((0, h-radius*2, radius*2, h), start=180, extent=90, fill=color, outline=color)
        canvas.create_arc((w-radius*2, h-radius*2, w, h), start=270, extent=90, fill=color, outline=color)
        canvas.create_rectangle((radius, 0, w-radius, h), fill=color, outline=color)
        canvas.create_rectangle((0, radius, w, h-radius), fill=color, outline=color)
        # 画文字
        if icon:
            canvas.create_text(w//2-18, h//2, text=icon, font=("Arial", 18), fill=fg)
            canvas.create_text(w//2+18, h//2, text=text, font=font, fill=fg)
        else:
            canvas.create_text(w//2, h//2, text=text, font=font, fill=fg)
        canvas.place(x=x, y=y)
        canvas.bind("<Button-1>", lambda e: command())
        return canvas

    def show_save_select(self):
        self.clear_all_widgets()
        self.root.configure(bg="#f8f8ff")
        tk.Label(self.root, text="选择存档类型", font=("SimHei", 32, "bold"), bg="#f8f8ff").place(x=370, y=120)
        tk.Label(
            self.root, text="单击进入存档", font=("SimHei", 12), fg="#888888", bg="#f8f8ff"
        ).place(x=450, y=180)

        player_saves = ["吴思哲", "徐齐熹", "黄宇嘉", "杨承翰"]
        system_saves = ["默认存档", "测试存档"]
        custom_saves = load_custom_saves()

        left_x = 240
        right_x = 480
        custom_x = 720
        start_y = 260
        btn_gap = 140

        # 玩家存档（不显示删除按钮）
        for i, save in enumerate(player_saves):
            self.draw_round_button(
                self.root, left_x, start_y + i*btn_gap, 180, 60, save, "#ffffff", "#222222",
                lambda s=save: self.confirm_save(s)
            )
            # 删除按钮已去除

        # 系统存档
        for i, save in enumerate(system_saves):
            self.draw_round_button(
                self.root, right_x, start_y + i*btn_gap, 180, 60, save, "#ffffff", "#222222",
                lambda s=save: self.confirm_save(s)
            )

        # 创建新存档按钮
        self.draw_round_button(
            self.root, right_x, start_y + len(system_saves)*btn_gap, 180, 60, "创建新存档", "#4caf50", "black",
            self.create_new_save_window, font=("SimHei", 16)
        )

        # 自定义存档（第三列，显示删除按钮）
        if custom_saves:
            tk.Label(self.root, text="自定义存档", font=("SimHei", 16, "bold"), bg="#f8f8ff").place(x=custom_x, y=start_y-50)
            for i, save in enumerate(custom_saves):
                self.draw_round_button(
                    self.root, custom_x, start_y + i*btn_gap, 180, 60, save, "#ffffff", "#222222",
                    lambda s=save: self.confirm_save(s)
                )
                self.draw_round_button(
                    self.root, custom_x+200, start_y + i*btn_gap + 10, 48, 40, "", "#fff0f0", "#e53935",
                    lambda s=save: self.confirm_delete_save(s, "custom"),
                    font=("Arial", 18), icon="🗑️"
                )

    def confirm_save(self, save_name):
        self.current_save = save_name
        messagebox.showinfo("成功", f"已选择「{save_name}」存档")
        self.show_mode_select()

    def show_mode_select(self):
        """模式选择界面"""
        self.clear_all_widgets()
        tk.Label(
            self.root, text=f"存档「{self.current_save}」- 选择游戏模式",
            font=("SimHei", 24, "bold")
        ).place(x=220, y=100)
        
        # 单人模式
        tk.Button(
            self.root, text="单人模式", font=("SimHei", 16), width=12, height=2,
            command=lambda: self.confirm_mode("单人模式")
        ).place(x=300, y=220)
        
        # 多人模式（可点击，弹窗提示）
        tk.Button(
            self.root, text="多人模式", font=("SimHei", 16), width=12, height=2,
            command=self.show_multiplayer_not_ready
        ).place(x=300, y=320)
        
        # 返回按钮
        tk.Button(
            self.root, text="返回存档选择", font=("SimHei", 12), width=12,
            command=self.show_save_select
        ).place(x=300, y=420)

    def show_multiplayer_not_ready(self):
        """弹窗提示多人模式尚未开发"""
        win = tk.Toplevel(self.root)
        win.title("提示")
        win.geometry("320x160")
        win.resizable(False, False)
        tk.Label(win, text="多人模式尚未开发", font=("SimHei", 14, "bold")).place(x=70, y=40)
        # “我已知晓”按钮
        tk.Button(
            win, text="我已知晓", font=("SimHei", 11), width=10, height=1,
            command=win.destroy, bg="#e0e0e0"
        ).place(x=110, y=100)

    def confirm_mode(self, mode_name):
        self.selected_mode = mode_name
        messagebox.showinfo("成功", f"已选择「{mode_name}」")
        self.show_hero_select()

    def show_hero_select(self):
        """英雄选择界面"""
        self.clear_all_widgets()
        tk.Label(
            self.root, text=f"存档「{self.current_save}」-{self.selected_mode} - 选择英雄",
            font=("SimHei", 22, "bold")
        ).place(x=180, y=100)
        
        # 新英雄列表
        hero_names = ["黄建华", "徐宁泽", "徐扬生", "朱世平", "唐本忠"]
        for i, hero in enumerate(hero_names):
            self.draw_round_button(
                self.root, 300, 200 + i*70, 180, 50, hero, "#ffffff", "#222222",
                lambda h=hero: self.confirm_hero(h), font=("SimHei", 16)
            )
        
        # 创建新英雄按钮（圆角，灰色）
        self.draw_round_button(
            self.root, 540, 540, 140, 44, "创建新英雄", "#e0e0e0", "#888888",
            self.show_create_hero_no_permission, font=("SimHei", 13)
        )

        # 返回按钮
        tk.Button(
            self.root, text="返回模式选择", font=("SimHei", 12), width=12,
            command=self.show_mode_select
        ).place(x=300, y=570)

    def show_create_hero_no_permission(self):
        """弹窗提示权限不足"""
        win = tk.Toplevel(self.root)
        win.title("提示")
        win.geometry("320x160")
        win.resizable(False, False)
        tk.Label(win, text="权限不足", font=("SimHei", 14, "bold")).place(x=120, y=40)
        tk.Button(
            win, text="我已知晓", font=("SimHei", 11), width=10, height=1,
            command=win.destroy, bg="#e0e0e0"
        ).place(x=110, y=100)

    def confirm_hero(self, hero_name):
        self.selected_hero = hero_name
        self.show_main_interface()

    # -------------------------- 核心功能界面 --------------------------
    def show_main_interface(self):
        """游戏主界面"""
        self.clear_all_widgets()
        tk.Label(
            self.root,
            text=f"存档：{self.current_save} | 模式：{self.selected_mode} | 英雄：{self.selected_hero} | "
                 f"段位：{self.player_data['rank']}({self.player_data['stars']}星) | "
                 f"金币：{self.player_data['gold']} | 钻石：{self.player_data['diamond']}",
            font=("SimHei", 13), bg="#e0e0e0"
        ).pack(fill=tk.X, pady=12)

        # 地图画布放大
        self.canvas = tk.Canvas(self.root, width=900, height=500, bg="#a0c8ff")
        self.canvas.pack(padx=50, pady=20)
        
        # 绘制当前港口和船只
        current_port = self.ship.current_port
        # 防御式检查：类型检查器会提示 current_port 可能为 None
        # 正常流程中 __init__ 已将其设置为 self.ports[0]，但这里加一层保护更稳健
        if current_port is None:
            messagebox.showerror("错误", "当前没有选择港口，请返回并重新选择存档/模式/英雄。")
            return
        x, y = current_port.pos
        port_color = "#ff4444" if current_port.type == 1 else "#ffcc99" if current_port.type == 2 else "#aa66cc"
        self.canvas.create_oval(x-10, y-10, x+10, y+10, fill=port_color, outline="#000", width=2)
        self.canvas.create_text(x, y-15, text=current_port.name, font=("SimHei", 10, "bold"))
        self.canvas.create_polygon(x, y-8, x-8, y+4, x+8, y+4, fill="#ff0000", outline="#000")
        
        # 底部功能按钮位置下移
        tk.Button(
            self.root, text="世界地图", font=("SimHei", 16), width=12, command=self.show_world_map_popup
        ).place(x=50, y=670)
        tk.Button(
            self.root, text="买卖货物", font=("SimHei", 16), width=12, command=self.show_trade_window
        ).place(x=150, y=670)
        tk.Button(
            self.root, text="切换港口", font=("SimHei", 16), width=12, command=self.show_port_list
        ).place(x=350, y=670)
        tk.Button(
            self.root, text="保存游戏", font=("SimHei", 16), width=12, command=self.save_game
        ).place(x=550, y=670)
        tk.Button(
            self.root, text="返回主菜单", font=("SimHei", 16), width=12, command=self.show_save_select
        ).place(x=750, y=670)

        # 进入主界面后自动生成并弹出世界地图（可交互）
        self.show_world_map_popup()

    # -------------------------- 世界地图（Folium） --------------------------
    def generate_world_map_html(self) -> str:
        """生成带聚合点的世界地图 HTML 并返回文件路径"""
        try:
            import folium
            from folium.plugins import MarkerCluster
        except Exception as e:
            messagebox.showerror("错误", f"未安装或无法导入 Folium：{e}\n请安装后重试：pip install folium")
            raise

        # 地图中心取地理中心（大西洋中部），缩放级别 2 便于全球视角
        m = folium.Map(location=[20, 0], zoom_start=2, tiles="OpenStreetMap")

        # 根据港口类型设置不同的颜色
        type_color = {1: "red", 2: "orange", 3: "purple"}

        # 聚合层
        cluster = MarkerCluster().add_to(m)

        for p in PORT_CONFIG:
            name = str(p.get("name") or "")
            ptype = int(p.get("type") or 0)
            country = p.get("country", "")
            desc = p.get("desc", "")
            latlon = self.port_latlon.get(name)
            if not latlon:
                # 若没有经纬度，跳过该点（也可选择记录告警）
                continue
            lat, lon = latlon
            popup_html = f"<b>{name}</b><br/>国家：{country}<br/>类型：{ptype}<br/>{desc}"
            folium.Marker(
                location=[lat, lon],
                popup=folium.Popup(popup_html, max_width=240),
                icon=folium.Icon(color=type_color.get(ptype, "blue"), icon="anchor", prefix="fa")
            ).add_to(cluster)

        # 保存到存档目录
        map_path = Path(SAVE_DIR) / "world_ports_map.html"
        m.save(str(map_path))
        return str(map_path)

    def show_world_map_popup(self):
        """弹出窗口展示世界地图（优先内嵌 WebView2，失败时改用浏览器打开）"""
        # 先生成/刷新地图
        try:
            map_file = self.generate_world_map_html()
        except Exception:
            return

        win = tk.Toplevel(self.root)
        win.title("世界地图（可交互）")
        win.geometry("900x620")
        win.resizable(True, True)

        # 顶部工具区
        top = tk.Frame(win)
        top.pack(fill=tk.X, padx=8, pady=6)
        tk.Label(top, text="提示：可缩放、拖动查看各港口。", font=("SimHei", 11), fg="#555").pack(side=tk.LEFT)

        def open_in_browser():
            webbrowser.open(Path(map_file).as_uri())

        def open_coords_file():
            # 打开坐标 JSON，便于用户直接编辑维护
            try:
                cfg = Path(self.port_latlon_file)
                if os.name == "nt":
                    os.startfile(str(cfg))  # Windows 下用默认编辑器打开
                else:
                    webbrowser.open(cfg.as_uri())
            except Exception as e:
                messagebox.showerror("错误", f"无法打开坐标文件：{e}")

        tk.Button(top, text="打开坐标文件", command=open_coords_file).pack(side=tk.RIGHT, padx=6)
        tk.Button(top, text="用浏览器打开", command=open_in_browser).pack(side=tk.RIGHT)

        # 中心内容区尝试内嵌 WebView2
        body = tk.Frame(win)
        body.pack(fill=tk.BOTH, expand=True)

        file_uri = Path(map_file).as_uri()
        embedded = False
        try:
            # 仅在 Windows 下可用，且要求系统已安装 Edge WebView2 运行时
            from tkwebview2.tkwebview2 import WebView2  # type: ignore
            web = WebView2(parent=body, width=880, height=520)
            web.pack(fill=tk.BOTH, expand=True)
            # 加载本地 html
            web.load_url(file_uri)
            embedded = True
        except Exception as e:
            # 回退方案：提示并给出按钮在浏览器打开
            tk.Label(
                body,
                text=(
                    "未能内嵌显示交互地图。\n"
                    "原因可能是未安装 Edge WebView2 运行时或 tkwebview2 组件不兼容。\n"
                    "可点击右上角“用浏览器打开”进行查看。"
                ),
                font=("SimHei", 11), fg="#a33"
            ).pack(pady=20)

        # 底部关闭按钮
        bottom = tk.Frame(win)
        bottom.pack(fill=tk.X, padx=8, pady=6)
        tk.Button(bottom, text="关闭", command=win.destroy).pack(side=tk.RIGHT)

    def show_trade_window(self):
        """买卖货物界面（修复括号未闭合错误）"""
        trade_win = tk.Toplevel(self.root)
        # 防御式检查当前港口
        cp = self.ship.current_port
        if cp is None:
            messagebox.showerror("错误", "当前没有选择港口，无法进入交易界面。")
            trade_win.destroy()
            return
        trade_win.title(f"{cp.name} - 货物交易")
        trade_win.geometry("700x500")

        # 标题和资金提示
        tk.Label(trade_win, text="货物交易", font=("SimHei", 18, "bold")).place(x=290, y=20)
        tk.Label(
            trade_win,
            text=f"资金：金币{self.player_data['gold']} | 钻石{self.player_data['diamond']} | 载货：{len(self.ship.current_cargo)}/4",
            font=("SimHei", 11), fg="#666"
        ).place(x=180, y=60)

        # 左侧：购买区（港口出售）
        tk.Label(
            trade_win, 
            text="港口出售", 
            font=("SimHei", 14, "bold"), 
            fg="#006400"
        ).place(x=50, y=100)  # 修复：完整闭合括号
        self.draw_buy_area(trade_win)

        # 右侧：售卖区（玩家拥有）
        tk.Label(
            trade_win, 
            text="玩家拥有", 
            font=("SimHei", 14, "bold"), 
            fg="#c62828"
        ).place(x=400, y=100)
        self.draw_sell_area(trade_win)

    def draw_buy_area(self, win):
        """绘制购买区域"""
        current_port = self.ship.current_port
        if current_port is None:
            messagebox.showerror("错误", "当前没有选择港口，无法显示可购买货物。")
            return
        current_port.generate_available_cargo()

        for i, cargo in enumerate(current_port.available_cargo):
            # 价格文本
            if cargo.type == 0:
                price_text = f"购买价：{cargo.buy_gold}金币"
            else:
                price_text = f"购买价：{cargo.buy_diamond}钻石"
            
            # 货物信息
            tk.Label(
                win, text=f"{cargo.name}\n{price_text}", 
                font=("SimHei", 12), justify=tk.CENTER
            ).place(x=50, y=150 + i*100)

            # 购买按钮
            tk.Button(
                win, text="购买", font=("SimHei", 12), width=8,
                command=lambda c=cargo, w=win: self.buy_cargo(c, w)
            ).place(x=120, y=200 + i*100)

    def draw_sell_area(self, win):
        """绘制售卖区域"""
        ship_cargos = self.ship.current_cargo
        if not ship_cargos:
            tk.Label(
                win, text="暂无可售卖货物", font=("SimHei", 12), fg="#999"
            ).place(x=420, y=180)
            return

        for i, cargo in enumerate(ship_cargos):
            # 价格文本
            if cargo.type == 0:
                price_text = f"售卖价：{cargo.sell_gold}金币"
            else:
                price_text = f"售卖价：{cargo.sell_diamond}钻石"
            
            # 货物信息
            tk.Label(
                win, text=f"{cargo.name}\n{price_text}", 
                font=("SimHei", 12), justify=tk.CENTER
            ).place(x=400, y=150 + i*100)

            # 售卖按钮
            tk.Button(
                win, text="售卖", font=("SimHei", 12), width=8,
                command=lambda c=cargo, w=win: self.sell_cargo(c, w)
            ).place(x=470, y=200 + i*100)

    def buy_cargo(self, cargo: Cargo, win):
        """购买货物逻辑"""
        # 检查资金
        if (cargo.type == 0 and self.player_data["gold"] < cargo.buy_gold) or \
           (cargo.type == 1 and self.player_data["diamond"] < cargo.buy_diamond):
            messagebox.showerror("失败", "资金不足！")
            return
        
        # 检查载货限制
        if not self.ship.load_cargo(cargo):
            messagebox.showerror("失败", "载货量已达上限（3普通+1违禁）！")
            return
        
        # 扣减资金
        if cargo.type == 0:
            self.player_data["gold"] -= cargo.buy_gold
        else:
            self.player_data["diamond"] -= cargo.buy_diamond
        
        messagebox.showinfo("成功", f"已购买 {cargo.name}")
        win.destroy()
        self.show_main_interface()

    def sell_cargo(self, cargo: Cargo, win):
        """售卖货物逻辑"""
        # 卸货
        sold_cargo = self.ship.unload_cargo(cargo.name)
        if not sold_cargo:
            messagebox.showerror("失败", "货物不存在！")
            return
        
        # 增加资金
        if cargo.type == 0:
            self.player_data["gold"] += cargo.sell_gold
        else:
            self.player_data["diamond"] += cargo.sell_diamond
        
        messagebox.showinfo("成功", f"已售出 {cargo.name}")
        win.destroy()
        self.show_main_interface()

    def show_port_list(self):
        """切换港口界面"""
        port_win = tk.Toplevel(self.root)
        port_win.title("选择港口")
        port_win.geometry("400x300")

        for i, port in enumerate(self.ports):
            if port == self.ship.current_port:
                # 当前港口
                tk.Label(
                    port_win, text=f"✓ {port.name}（当前）",
                    font=("SimHei", 12, "bold"), fg="#006400"
                ).place(x=150, y=40 + i*40)
            else:
                # 可切换港口
                tk.Button(
                    port_win, text=port.name, font=("SimHei", 12), width=15,
                    command=lambda p=port, w=port_win: self.switch_port(p, w)
                ).place(x=120, y=40 + i*40)

    def switch_port(self, port: Port, win):
        """切换港口"""
        self.ship.current_port = port
        messagebox.showinfo("成功", f"已抵达 {port.name}")
        win.destroy()
        self.show_main_interface()

    def save_game(self):
        """保存游戏数据"""
        cp = self.ship.current_port
        if cp is None:
            messagebox.showerror("错误", "当前没有选择港口，无法保存游戏。")
            return
        save_data = {
            "save_name": self.current_save,
            "mode": self.selected_mode,
            "hero": self.selected_hero,
            "player_data": self.player_data,
            "ship_cargo": [c.to_dict() for c in self.ship.current_cargo],
            "current_port": cp.name,
            "save_time": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        
        # 保存到文件
        save_path = os.path.join(SAVE_DIR, f"{self.current_save}.json")
        with open(save_path, "w", encoding="utf-8") as f:
            json.dump(save_data, f, ensure_ascii=False, indent=2)
        
        messagebox.showinfo("成功", f"已保存到 {save_path}")

    def create_new_save_window(self):
        win = tk.Toplevel(self.root)
        win.title("创建新存档")
        win.geometry("320x180")
        win.resizable(False, False)

        tk.Label(win, text="输入新存档名称：", font=("SimHei", 13)).place(x=30, y=30)
        entry = tk.Entry(win, font=("SimHei", 14), width=18)
        entry.place(x=30, y=65)
        entry.focus_set()

        def cancel():
            win.destroy()

        def confirm():
            name = entry.get().strip()
            if not name:
                messagebox.showerror("错误", "存档名不能为空！")
                return
            # 检查重名
            all_names = ["吴思哲", "徐齐熹", "黄宇嘉", "杨承翰", "默认存档", "测试存档"] + load_custom_saves()
            if name in all_names:
                messagebox.showerror("错误", "存档名已存在！")
                return
            # 保存新存档
            custom_saves = load_custom_saves()
            custom_saves.append(name)
            save_custom_saves(custom_saves)
            win.destroy()
            self.show_save_select()

        # 取消按钮（红色方块，红色大✖）
        tk.Button(
            win, text="✖", font=("Arial", 22, "bold"), width=4, height=2, bg="#ffcdd2", fg="#e53935",
            activebackground="#ffcdd2", activeforeground="#b71c1c",
            borderwidth=0, command=cancel
        ).place(x=40, y=110)
        # 确认按钮（绿色方块，绿色大✔）
        tk.Button(
            win, text="✔", font=("Arial", 22, "bold"), width=4, height=2, bg="#c8e6c9", fg="#43a047",
            activebackground="#c8e6c9", activeforeground="#1b5e20",
            borderwidth=0, command=confirm
        ).place(x=180, y=110)

    def confirm_delete_save(self, save_name, save_type):
        """弹窗确认是否删除存档"""
        win = tk.Toplevel(self.root)
        win.title("删除存档")
        win.geometry("320x180")
        win.resizable(False, False)

        tk.Label(win, text="是否永久删除存档", font=("SimHei", 14, "bold")).place(x=60, y=40)

        def cancel():
            win.destroy()

        def confirm():
            if save_type == "player":
                # 删除玩家存档文件
                save_path = os.path.join(SAVE_DIR, f"{save_name}.json")
                if os.path.exists(save_path):
                    os.remove(save_path)
            elif save_type == "custom":
                # 删除自定义存档
                custom_saves = load_custom_saves()
                if save_name in custom_saves:
                    custom_saves.remove(save_name)
                    save_custom_saves(custom_saves)
                # 删除自定义存档文件
                save_path = os.path.join(SAVE_DIR, f"{save_name}.json")
                if os.path.exists(save_path):
                    os.remove(save_path)
            win.destroy()
            self.show_save_select()

        # 取消按钮（红色方块，红色大✖）
        tk.Button(
            win, text="✖", font=("Arial", 22, "bold"), width=4, height=2, bg="#ffcdd2", fg="#e53935",
            activebackground="#ffcdd2", activeforeground="#b71c1c",
            borderwidth=0, command=cancel
        ).place(x=40, y=110)
        # 确认按钮（绿色方块，绿色大✔）
        tk.Button(
            win, text="✔", font=("Arial", 22, "bold"), width=4, height=2, bg="#c8e6c9", fg="#43a047",
            activebackground="#c8e6c9", activeforeground="#1b5e20",
            borderwidth=0, command=confirm
        ).place(x=180, y=110)

if __name__ == "__main__":
    GameGUI()
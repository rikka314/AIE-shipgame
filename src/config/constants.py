from pathlib import Path

# 游戏初始资源
INIT_GOLD = 100
INIT_DIAMOND = 10

# 军衔与晋升所需星数
RANK_CONFIG = {
    "水手": 5,
    "少尉": 5,
    "中尉": 5,
    "上尉": 5,
    "少校": 5,
    "中校": 5,
    "上校": 5,
    "少将": 5,
    "中将": 5,
    "上将": 5,
    "航海王": 0,
}

# 货物配置（type: 0=普通，1=违禁）
CARGO_CONFIG = [
    {"name": "泡面", "type": 0, "buy_gold": 5, "buy_diamond": 0, "sell_gold": 3, "sell_diamond": 0},
    {"name": "香肠", "type": 0, "buy_gold": 10, "buy_diamond": 0, "sell_gold": 7, "sell_diamond": 0},
    {"name": "面包", "type": 0, "buy_gold": 20, "buy_diamond": 0, "sell_gold": 14, "sell_diamond": 0},
    {"name": "枪支", "type": 1, "buy_gold": 0, "buy_diamond": 5, "sell_gold": 0, "sell_diamond": 3},
    {"name": "毒品", "type": 1, "buy_gold": 0, "buy_diamond": 10, "sell_gold": 0, "sell_diamond": 7},
]

# 港口配置
PORT_CONFIG = [
    {"name": "深圳港", "type": 1, "country": "中国", "pos": (230, 360), "desc": "初始位置"},
    {"name": "伦敦港", "type": 2, "country": "英国", "pos": (400, 150), "desc": "NPC港"},
    {"name": "纽约港", "type": 2, "country": "美国", "pos": (600, 200), "desc": "NPC港"},
    {"name": "东京港", "type": 2, "country": "日本", "pos": (250, 400), "desc": "NPC港"},
    {"name": "达喀尔暗港", "type": 3, "country": "塞内加尔", "pos": (320, 120), "desc": "走私港"},
]

# 船只载货上限
SHIP_CARGO_LIMIT = {"max_normal": 3, "max_forbidden": 1}

# 工程根目录及存档目录
ROOT_DIR = Path(__file__).resolve().parents[2]
SAVE_DIR = ROOT_DIR / "saves"
SAVE_DIR.mkdir(parents=True, exist_ok=True)

# 英雄与存档默认名单
HERO_NAMES = ["黄建华", "徐宁泽", "徐扬生"]
HERO_SELECTIONS = ["黄建华", "徐宁泽", "徐扬生", "朱世平", "唐本忠"]
PLAYER_SAVE_SLOTS = ["吴思哲", "徐齐熹", "黄宇嘉", "杨承翰"]
SYSTEM_SAVE_SLOTS = ["默认存档", "测试存档"]
SYSTEM_SAVE_SLOTS = ["默认存档", "测试存档"]

#!/usr/bin/env python3
"""初始化 ShipGame 数据库，填充基础静态数据。

Usage:
    python scripts/init_database.py           # 初始化（保留已有数据）
    python scripts/init_database.py --reset   # 重建数据库
"""

from __future__ import annotations

import argparse
import math
import random
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config.constants import CARGO_CONFIG, DATABASE_CONFIG, PORT_CONFIG
from src.database import DatabaseManager

DEFAULT_PORT_BASELINES: Dict[int, Dict[str, int]] = {
    1: {"base_storage": 800, "base_dock_slots": 6, "base_workers": 12},
    2: {"base_storage": 600, "base_dock_slots": 5, "base_workers": 10},
    3: {"base_storage": 400, "base_dock_slots": 4, "base_workers": 8},
}

DEFAULT_SHIP_CLASSES: Tuple[Dict[str, int], ...] = (
    {
        "name": "轻型运输船",
        "cargo_capacity": 4,
        "normal_limit": 3,
        "forbidden_limit": 1,
        "speed_per_turn": 4,
        "build_cost_gold": 200,
        "build_cost_diamond": 2,
        "research_level_required": 0,
    },
    {
        "name": "远航商船",
        "cargo_capacity": 6,
        "normal_limit": 5,
        "forbidden_limit": 1,
        "speed_per_turn": 5,
        "build_cost_gold": 400,
        "build_cost_diamond": 4,
        "research_level_required": 1,
    },
    {
        "name": "武装护航舰",
        "cargo_capacity": 5,
        "normal_limit": 4,
        "forbidden_limit": 1,
        "speed_per_turn": 6,
        "build_cost_gold": 550,
        "build_cost_diamond": 6,
        "research_level_required": 2,
    },
)

DEFAULT_RESEARCH_TOPICS: Tuple[Dict[str, str], ...] = (
    {"name": "工人效率", "category": "port", "description": "提高港口工人效率", "max_level": 5},
    {"name": "船只动力", "category": "ship", "description": "提升船每回合航行距离", "max_level": 5},
    {"name": "研究速度", "category": "research", "description": "缩短研究所需回合", "max_level": 5},
    {"name": "行情调查", "category": "intel", "description": "提高行情调查准确度", "max_level": 5},
    {"name": "需求预测", "category": "intel", "description": "提高需求预测准确度", "max_level": 5},
)

RESEARCH_EFFECT_BLUEPRINTS: Dict[str, Tuple[str, float]] = {
    "工人效率": ("worker_efficiency_multiplier", 0.05),
    "船只动力": ("ship_speed_bonus", 0.1),
    "研究速度": ("research_speed_multiplier", 0.07),
    "行情调查": ("intel_accuracy_bonus", 0.05),
    "需求预测": ("forecast_accuracy_bonus", 0.04),
}

TABLES_IN_DEPENDENCY_ORDER: Tuple[str, ...] = (
    "financial_transactions",
    "player_state",
    "research_effects",
    "research_queue",
    "research_topics",
    "intel_reports",
    "ship_cargo",
    "voyages",
    "market_state",
    "warehouse_inventory",
    "order_events",
    "orders",
    "companies",
    "goods",
    "worker_assignments",
    "projects",
    "workers",
    "port_state",
    "ships",
    "ship_classes",
    "actions",
    "turns",
    "ports",
    "meta",
)


def seed_goods(db: DatabaseManager) -> None:
    records = []
    for cargo in CARGO_CONFIG:
        category = "normal" if cargo["type"] == 0 else "forbidden"
        rarity = "common" if cargo["type"] == 0 else "rare"
        base_shelf_life = 8 if cargo["type"] == 0 else 4
        records.append(
            {
                "name": cargo["name"],
                "category": category,
                "rarity": rarity,
                "buy_gold": cargo["buy_gold"],
                "buy_diamond": cargo["buy_diamond"],
                "sell_gold": cargo["sell_gold"],
                "sell_diamond": cargo["sell_diamond"],
                "base_shelf_life": base_shelf_life,
            }
        )
    db.ingest_json_records("goods", records, conflict_keys=("name",))


def seed_ports(db: DatabaseManager) -> None:
    records = []
    for port in PORT_CONFIG:
        baselines = DEFAULT_PORT_BASELINES.get(port["type"], DEFAULT_PORT_BASELINES[1])
        records.append(
            {
                "name": port["name"],
                "type": port["type"],
                "country": port["country"],
                "pos_x": port["pos"][0],
                "pos_y": port["pos"][1],
                "description": port["desc"],
                "base_storage": baselines["base_storage"],
                "base_dock_slots": baselines["base_dock_slots"],
                "base_workers": baselines["base_workers"],
            }
        )
    db.ingest_json_records("ports", records, conflict_keys=("name",))


def _load_id_map(db: DatabaseManager, table: str, key_field: str = "name") -> Dict[str, int]:
    rows = db.fetch_all(f"SELECT id, {key_field} FROM {table};")
    return {row[key_field]: row["id"] for row in rows}


def seed_companies(db: DatabaseManager, per_port: int = 10) -> None:
    goods_map = _load_id_map(db, "goods")
    goods_names = list(goods_map.keys())
    if not goods_names:
        raise RuntimeError("请先写入 goods 再初始化公司数据")

    ports = db.fetch_all("SELECT id, name, type FROM ports;")
    records: List[Dict[str, object]] = []

    for port_row in ports:
        port_id = port_row["id"]
        port_type = port_row["type"]
        for index in range(per_port):
            goods_name = goods_names[index % len(goods_names)]
            goods_id = goods_map[goods_name]
            base_lead = 1 + (index % 3)
            lead_time_min = base_lead
            lead_time_max = base_lead + 1
            licensing_required = 1 if port_type == 3 or goods_name in {"枪支", "毒品"} else 0
            records.append(
                {
                    "port_id": port_id,
                    "name": f"{port_row['name']} 商社 {index + 1}",
                    "goods_id": goods_id,
                    "lead_time_min": lead_time_min,
                    "lead_time_max": lead_time_max,
                    "licensing_required": licensing_required,
                    "description": f"主营 {goods_name} 的供应商，交期 {lead_time_min}-{lead_time_max} 回合。",
                }
            )
    db.ingest_json_records("companies", records, conflict_keys=("port_id", "name"))


def seed_ship_classes(db: DatabaseManager) -> None:
    records = list(DEFAULT_SHIP_CLASSES)
    db.ingest_json_records("ship_classes", records, conflict_keys=("name",))


def seed_research_topics(db: DatabaseManager) -> None:
    db.ingest_json_records("research_topics", list(DEFAULT_RESEARCH_TOPICS), conflict_keys=("name",))

    topic_ids = _load_id_map(db, "research_topics")
    effect_records = []
    for topic_name, (effect_type, increment) in RESEARCH_EFFECT_BLUEPRINTS.items():
        topic_id = topic_ids.get(topic_name)
        if topic_id is None:
            continue
        for level in range(1, 6):
            effect_records.append(
                {
                    "topic_id": topic_id,
                    "level": level,
                    "effect_type": effect_type,
                    "effect_value": round(level * increment, 4),
                }
            )
    db.ingest_json_records(
        "research_effects",
        effect_records,
        conflict_keys=("topic_id", "level", "effect_type"),
    )


def seed_market_baseline(db: DatabaseManager, snapshots: int = 3) -> None:
    """生成基础市场快照，给后续训练提供初始数据。"""

    goods = db.fetch_all("SELECT id, name, category FROM goods;")
    ports = db.fetch_all("SELECT id, type FROM ports;")
    turns = _ensure_turns(db, snapshots)

    records = []
    for turn_id in turns:
        for port in ports:
            for goods_row in goods:
                base_price = 10 if goods_row["category"] == "normal" else 15
                demand = random.uniform(5, 15)
                supply = random.uniform(5, 15)
                if port["type"] == 3 and goods_row["category"] == "forbidden":
                    base_price *= 1.5
                price_gold = int(math.ceil(base_price + random.uniform(-2, 2)))
                price_diamond = 0
                if goods_row["category"] == "forbidden":
                    price_gold = 0
                    price_diamond = max(1, int(base_price / 2 + random.uniform(-1, 1)))
                records.append(
                    {
                        "port_id": port["id"],
                        "goods_id": goods_row["id"],
                        "turn_id": turn_id,
                        "price_gold": max(price_gold, 0),
                        "price_diamond": max(price_diamond, 0),
                        "demand": round(demand, 2),
                        "supply": round(supply, 2),
                        "world_stock": round(random.uniform(50, 120), 2),
                    }
                )
    db.ingest_json_records(
        "market_state",
        records,
        conflict_keys=("port_id", "goods_id", "turn_id"),
    )


def _ensure_turns(db: DatabaseManager, count: int) -> List[int]:
    existing = db.fetch_all("SELECT id FROM turns ORDER BY id ASC;")
    if len(existing) >= count:
        return [row["id"] for row in existing[:count]]

    needed = count - len(existing)
    for _ in range(needed):
        db.execute("INSERT INTO turns(status) VALUES (?)", ("closed",))
    rows = db.fetch_all("SELECT id FROM turns ORDER BY id ASC;")
    return [row["id"] for row in rows[:count]]





def _reset_database(db: DatabaseManager) -> None:
    with db.connect() as conn:
        cursor = conn.execute("SET FOREIGN_KEY_CHECKS=0;")
        if cursor is not None:
            cursor.close()
        for table in TABLES_IN_DEPENDENCY_ORDER:
            cursor = conn.execute(f"TRUNCATE TABLE {table};")
            if cursor is not None:
                cursor.close()
        cursor = conn.execute("SET FOREIGN_KEY_CHECKS=1;")
        if cursor is not None:
            cursor.close()

def initialize_database(reset: bool = False, market_snapshots: int = 3) -> None:
    """Ensure the database has baseline data."""

    db = DatabaseManager()
    if reset:
        _reset_database(db)
        db.initialize_schema()

    seed_goods(db)
    seed_ports(db)
    seed_companies(db)
    seed_ship_classes(db)
    seed_research_topics(db)
    if market_snapshots > 0:
        seed_market_baseline(db, market_snapshots)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Initialize ShipGame database")
    parser.add_argument("--reset", action="store_true", help="Clear existing data before seeding")
    parser.add_argument(
        "--market-snapshots",
        type=int,
        default=3,
        help="Number of market snapshots to seed (default: 3)",
    )
    return parser.parse_args()

def main() -> None:
    args = parse_args()

    initialize_database(reset=args.reset, market_snapshots=args.market_snapshots)
    host = DATABASE_CONFIG.get("host")
    database = DATABASE_CONFIG.get("database")
    print(f"Database ready: mysql://{host}/{database}")

if __name__ == "__main__":
    main()





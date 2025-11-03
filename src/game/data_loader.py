from __future__ import annotations

import random
from collections import defaultdict
from typing import Dict, Iterable, Tuple

from src.config.constants import INIT_DIAMOND, INIT_GOLD, RANK_CONFIG
from src.database import DatabaseManager

from .models import (
    Company,
    GameState,
    Goods,
    MarketSnapshot,
    PlayerState,
    PortDefinition,
    PortState,
    WarehouseStock,
    ResearchEffect,
    ResearchState,
    ResearchTopic,
    Ship,
    ShipClass,
    ShipStatus,
    Worker,
    WorkerStatus,
)


class DataLoader:
    """Load static configuration and bootstrap GameState."""

    def __init__(self, db: DatabaseManager | None = None) -> None:
        self.db = db or DatabaseManager()

    def ensure_seed_data(self) -> None:
        goods_exists = self.db.fetch_one("SELECT 1 FROM goods LIMIT 1;")
        ports_exists = self.db.fetch_one("SELECT 1 FROM ports LIMIT 1;")
        if goods_exists and ports_exists:
            return
        try:
            from scripts import init_database
        except Exception as exc:
            raise RuntimeError("数据库中缺少基础数据，请先运行 scripts/init_database.py") from exc
        init_database.initialize_database(reset=False, market_snapshots=3)
        goods_exists = self.db.fetch_one("SELECT 1 FROM goods LIMIT 1;")
        ports_exists = self.db.fetch_one("SELECT 1 FROM ports LIMIT 1;")
        if goods_exists and ports_exists:
            return
        raise RuntimeError("数据库中缺少基础数据，自动初始化失败，请先运行 scripts/init_database.py")

    def load_goods(self) -> Dict[int, Goods]:
        rows = self.db.fetch_all(
            """
            SELECT id, name, category, rarity, buy_gold, buy_diamond,
                   sell_gold, sell_diamond, base_shelf_life
            FROM goods;
            """
        )
        return {
            row["id"]: Goods(
                id=row["id"],
                name=row["name"],
                category=row["category"],
                rarity=row["rarity"],
                buy_gold=row["buy_gold"],
                buy_diamond=row["buy_diamond"],
                sell_gold=row["sell_gold"],
                sell_diamond=row["sell_diamond"],
                base_shelf_life=row["base_shelf_life"],
            )
            for row in rows
        }

    def load_ports(self) -> Dict[int, PortDefinition]:
        rows = self.db.fetch_all(
            """
            SELECT id, name, type, country, pos_x, pos_y, description,
                   base_storage, base_dock_slots, base_workers
            FROM ports;
            """
        )
        return {
            row["id"]: PortDefinition(
                id=row["id"],
                name=row["name"],
                type=row["type"],
                country=row["country"],
                pos_x=row["pos_x"],
                pos_y=row["pos_y"],
                description=row["description"],
                base_storage=row["base_storage"],
                base_dock_slots=row["base_dock_slots"],
                base_workers=row["base_workers"],
            )
            for row in rows
        }

    def load_companies(self) -> Dict[int, Company]:
        rows = self.db.fetch_all(
            """
            SELECT id, port_id, name, goods_id, lead_time_min,
                   lead_time_max, licensing_required, description
            FROM companies;
            """
        )
        return {
            row["id"]: Company(
                id=row["id"],
                port_id=row["port_id"],
                name=row["name"],
                goods_id=row["goods_id"],
                lead_time_min=row["lead_time_min"],
                lead_time_max=row["lead_time_max"],
                licensing_required=bool(row["licensing_required"]),
                description=row["description"] or "",
            )
            for row in rows
        }

    def load_ship_classes(self) -> Dict[int, ShipClass]:
        rows = self.db.fetch_all(
            """
            SELECT id, name, cargo_capacity, normal_limit,
                   forbidden_limit, speed_per_turn
            FROM ship_classes;
            """
        )
        return {
            row["id"]: ShipClass(
                id=row["id"],
                name=row["name"],
                cargo_capacity=row["cargo_capacity"],
                normal_limit=row["normal_limit"],
                forbidden_limit=row["forbidden_limit"],
                speed_per_turn=row["speed_per_turn"],
            )
            for row in rows
        }

    def load_research(self) -> ResearchState:
        topics_rows = self.db.fetch_all(
            """
            SELECT id, name, category, description, max_level
            FROM research_topics;
            """
        )
        effects_rows = self.db.fetch_all(
            """
            SELECT topic_id, level, effect_type, effect_value
            FROM research_effects;
            """
        )

        topics = {
            row["id"]: ResearchTopic(
                id=row["id"],
                name=row["name"],
                category=row["category"],
                description=row["description"] or "",
                max_level=row["max_level"],
            )
            for row in topics_rows
        }
        effects = {
            (row["topic_id"], row["level"]): ResearchEffect(
                topic_id=row["topic_id"],
                level=row["level"],
                effect_type=row["effect_type"],
                effect_value=row["effect_value"],
            )
            for row in effects_rows
        }
        return ResearchState(topics=topics, effects=effects)

    def load_market(self) -> Dict[Tuple[int, int], MarketSnapshot]:
        rows = self.db.fetch_all(
            """
            SELECT port_id, goods_id, price_gold, price_diamond,
                   demand, supply, world_stock, turn_id
            FROM market_state
            ORDER BY turn_id DESC;
            """
        )
        latest: Dict[Tuple[int, int], MarketSnapshot] = {}
        for row in rows:
            key = (row["port_id"], row["goods_id"])
            if key in latest:
                continue
            latest[key] = MarketSnapshot(
                port_id=row["port_id"],
                goods_id=row["goods_id"],
                price_gold=row["price_gold"],
                price_diamond=row["price_diamond"],
                demand=row["demand"],
                supply=row["supply"],
                world_stock=row["world_stock"],
            )
        return latest

    def build_initial_state(self) -> GameState:
        self.ensure_seed_data()
        goods = self.load_goods()
        ports = self.load_ports()
        companies = self.load_companies()
        ship_classes = self.load_ship_classes()
        research = self.load_research()
        market = self.load_market()

        if not goods or not ports:
            raise RuntimeError("数据库中缺少基础数据，请先运行 scripts/init_database.py")

        base_rank = next(iter(RANK_CONFIG))
        player = PlayerState(
            gold=INIT_GOLD,
            diamond=INIT_DIAMOND,
            rank=base_rank,
            reputation=0,
            research_points=0,
            stars=0,
        )

        port_states: Dict[int, PortState] = {}
        worker_id_counter = 1
        for port_id, definition in ports.items():
            state = PortState(definition=definition, research_speed=1.0)

            for _ in range(definition.base_workers):
                worker = Worker(
                    id=worker_id_counter,
                    name=f"工人{worker_id_counter}",
                    base_efficiency=1.0,
                    skill_level=1,
                    status=WorkerStatus.IDLE,
                )
                state.workers[worker.id] = worker
                worker_id_counter += 1

            port_states[port_id] = state

        # 提供初始货物方便玩家测试贸易流程
        if port_states:
            first_port_state = port_states[next(iter(port_states.keys()))]
            if goods:
                sample_goods = next(iter(goods.values()))
                first_port_state.warehouse.append(
                    WarehouseStock(
                        goods_id=sample_goods.id,
                        quantity=5,
                        expires_in=sample_goods.base_shelf_life,
                        source="demo_stock",
                    )
                )
        ships: Dict[int, Ship] = {}
        if ship_classes:
            first_class = next(iter(ship_classes.values()))
            first_port_id = next(iter(ports.keys()))
            ship = Ship(
                id=1,
                name="开拓者号",
                ship_class=first_class,
                home_port_id=first_port_id,
                status=ShipStatus.IDLE,
                current_port_id=first_port_id,
            )
            ships[ship.id] = ship

        if not market:
            for port_id in ports:
                for goods in goods.values():
                    market[(port_id, goods.id)] = MarketSnapshot(
                        port_id=port_id,
                        goods_id=goods.id,
                        price_gold=max(goods.buy_gold, goods.sell_gold),
                        price_diamond=max(goods.buy_diamond, goods.sell_diamond),
                        demand=10.0,
                        supply=10.0,
                        world_stock=100.0,
                    )

        state = GameState(
            turn=1,
            player=player,
            ports=port_states,
            goods=goods,
            companies=companies,
            ship_classes=ship_classes,
            ships=ships,
            market=market,
            research=research,
        )

        return state

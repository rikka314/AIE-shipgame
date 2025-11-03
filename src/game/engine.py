from __future__ import annotations

import math
import random
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from src.database import DatabaseManager

from .actions import (
    ActionValidationError,
    BaseAction,
    BuildAction,
    OrderAction,
    ResearchAction,
    ShipAssignmentAction,
)
from .data_loader import DataLoader
from .models import (
    Company,
    GameState,
    Goods,
    MarketSnapshot,
    Order,
    OrderStatus,
    PermissionStatus,
    PlayerState,
    PortState,
    Project,
    ProjectType,
    ResearchQueueItem,
    ResearchState,
    Ship,
    ShipCargo,
    ShipStatus,
    Voyage,
    WarehouseStock,
    Worker,
    WorkerStatus,
)

PROJECT_WORKLOAD = {
    ProjectType.UPGRADE_WAREHOUSE: 12.0,
    ProjectType.EXPAND_DOCK: 10.0,
    ProjectType.BUILD_SHIP: 18.0,
    ProjectType.RESEARCH: 8.0,
}

PROJECT_COST_GOLD = {
    ProjectType.UPGRADE_WAREHOUSE: 160,
    ProjectType.EXPAND_DOCK: 200,
    ProjectType.BUILD_SHIP: 420,
    ProjectType.RESEARCH: 120,
}

MULTI_WORKER_BONUS = 0.1  # 每多一个工人效率增加 10%
REMOTE_PERMISSION_DELAY = 1


@dataclass(slots=True)
class TurnLogEntry:
    message: str
    level: str = "info"


@dataclass(slots=True)
class FinancialEvent:
    category: str
    amount_gold: int
    amount_diamond: int
    counterparty: Optional[str] = None
    reference_type: Optional[str] = None
    reference_id: Optional[int] = None
    notes: Optional[str] = None


class GameEngine:
    """Core engine orchestrating turn-based gameplay."""

    def __init__(self, db: Optional[DatabaseManager] = None) -> None:
        self.db = db or DatabaseManager()
        self.loader = DataLoader(self.db)
        self.state: GameState = self.loader.build_initial_state()
        self.pending_actions: List[BaseAction] = []
        self.turn_history: List[List[TurnLogEntry]] = []
        self._financial_events: List[FinancialEvent] = []

    # ------------------------------------------------------------------ #
    # Action queue helpers
    # ------------------------------------------------------------------ #
    def queue_build(
        self,
        port_id: int,
        project_type: ProjectType,
        target_key: str,
        worker_ids: Optional[Sequence[int]] = None,
    ) -> None:
        self.pending_actions.append(
            BuildAction(
                port_id=port_id,
                project_type=project_type,
                target_key=target_key,
                worker_ids=list(worker_ids) if worker_ids else None,
            )
        )

    def queue_order(self, company_id: int, storage_port_id: int, quantity: int) -> None:
        self.pending_actions.append(
            OrderAction(
                company_id=company_id,
                storage_port_id=storage_port_id,
                quantity=quantity,
            )
        )

    def queue_ship_assignment(
        self,
        ship_id: int,
        origin_port_id: int,
        destination_port_id: int,
        distance: float,
        cargo_plan: Dict[int, int],
    ) -> None:
        self.pending_actions.append(
            ShipAssignmentAction(
                ship_id=ship_id,
                origin_port_id=origin_port_id,
                destination_port_id=destination_port_id,
                distance=distance,
                cargo_plan=dict(cargo_plan),
            )
        )

    def queue_research(self, port_id: int, topic_id: int) -> None:
        self.pending_actions.append(ResearchAction(port_id=port_id, topic_id=topic_id))

    # ------------------------------------------------------------------ #
    # Turn execution
    # ------------------------------------------------------------------ #
    def execute_turn(self) -> List[TurnLogEntry]:
        logs: List[TurnLogEntry] = []

        for action in self.pending_actions:
            try:
                logs.extend(self._execute_action(action))
            except ActionValidationError as exc:
                logs.append(TurnLogEntry(message=str(exc), level="error"))

        self.pending_actions.clear()

        logs.extend(self._advance_projects())
        logs.extend(self._advance_orders())
        logs.extend(self._advance_voyages())
        logs.extend(self._update_market())
        logs.extend(self._advance_research())
        self._decrement_shelf_life(logs)

        self._persist_turn(logs)
        self.state.turn += 1
        self.turn_history.append(logs)

        return logs

    # ------------------------------------------------------------------ #
    # Action executors
    # ------------------------------------------------------------------ #
    def _execute_action(self, action: BaseAction) -> List[TurnLogEntry]:
        if isinstance(action, BuildAction):
            return self._execute_build(action)
        if isinstance(action, OrderAction):
            return self._execute_order(action)
        if isinstance(action, ShipAssignmentAction):
            return self._execute_ship_assignment(action)
        if isinstance(action, ResearchAction):
            return self._execute_research(action)
        raise ActionValidationError("未知行动类型")

    def _execute_build(self, action: BuildAction) -> List[TurnLogEntry]:
        port = self._must_get_port(action.port_id)
        if action.project_type not in PROJECT_WORKLOAD:
            raise ActionValidationError("未知的建设项目类型")

        worker_ids = action.worker_ids or [worker.id for worker in port.idle_workers[:1]]
        if not worker_ids:
            raise ActionValidationError(f"{port.definition.name} 没有空闲工人")

        workers = []
        for worker_id in worker_ids:
            worker = port.workers.get(worker_id)
            if not worker:
                raise ActionValidationError(f"工人 {worker_id} 不存在")
            if worker.status != WorkerStatus.IDLE:
                raise ActionValidationError(f"{worker.name} 当前无法投入新项目")
            workers.append(worker)

        cost = PROJECT_COST_GOLD.get(action.project_type, 0)
        if self.state.player.gold < cost:
            raise ActionValidationError("金币不足，无法启动项目")
        self.state.player.gold -= cost
        port.expense_gold += cost
        self._financial_events.append(
            FinancialEvent(
                category="build",
                amount_gold=-cost,
                amount_diamond=0,
                counterparty=port.definition.name,
                reference_type="project",
                notes=f"{action.project_type.name} 施工启动",
            )
        )

        project_id = self.state.next_project_identifier()
        project = Project(
            id=project_id,
            project_type=action.project_type,
            target_key=action.target_key,
            required_work=PROJECT_WORKLOAD[action.project_type],
            progress=0.0,
            assigned_workers=[worker.id for worker in workers],
            started_turn=self.state.turn,
        )
        port.projects[project.id] = project

        for worker in workers:
            worker.status = WorkerStatus.ASSIGNED
            worker.assigned_project = project.id

        return [TurnLogEntry(f"{port.definition.name} 启动项目 {action.project_type.name}，投入 {len(workers)} 名工人。")]

    def _execute_order(self, action: OrderAction) -> List[TurnLogEntry]:
        company = self._must_get_company(action.company_id)
        goods = self._must_get_goods(company.goods_id)
        storage_port = self._must_get_port(action.storage_port_id)

        if action.quantity <= 0:
            raise ActionValidationError("订单数量必须大于零")

        if goods.category == "forbidden" and storage_port.definition.type != 3:
            raise ActionValidationError("违禁品只能由走私港口接收")

        if storage_port.warehouse_capacity - storage_port.warehouse_used < action.quantity:
            raise ActionValidationError("仓库空间不足，无法签订订单")

        total_gold_cost = goods.buy_gold * action.quantity
        total_diamond_cost = goods.buy_diamond * action.quantity

        if self.state.player.gold < total_gold_cost or self.state.player.diamond < total_diamond_cost:
            raise ActionValidationError("资金不足，无法签订订单")

        self.state.player.gold -= total_gold_cost
        self.state.player.diamond -= total_diamond_cost
        storage_port.expense_gold += total_gold_cost
        storage_port.expense_diamond += total_diamond_cost

        self._financial_events.append(
            FinancialEvent(
                category="order_purchase",
                amount_gold=-total_gold_cost,
                amount_diamond=-total_diamond_cost,
                counterparty=company.name,
                reference_type="order",
                notes=f"签订 {goods.name} 订单",
            )
        )

        lead_time = random.randint(company.lead_time_min, company.lead_time_max)
        order_id = self.state.next_order_identifier()
        permission_status = (
            PermissionStatus.NOT_REQUIRED if company.port_id == action.storage_port_id else PermissionStatus.REQUESTED
        )

        order = Order(
            id=order_id,
            company_id=company.id,
            sign_port_id=company.port_id,
            storage_port_id=action.storage_port_id,
            goods_id=goods.id,
            quantity=action.quantity,
            price_gold=goods.buy_gold,
            price_diamond=goods.buy_diamond,
            lead_time_turns=lead_time,
            signed_turn=self.state.turn,
            delivery_due_turn=self.state.turn + lead_time,
            shelf_life_turns=goods.base_shelf_life,
            status=OrderStatus.IN_PROGRESS if permission_status != PermissionStatus.REQUESTED else OrderStatus.PENDING,
            permission_status=permission_status,
            turns_until_delivery=lead_time,
            permission_delay=REMOTE_PERMISSION_DELAY if permission_status == PermissionStatus.REQUESTED else 0,
        )
        self.state.orders[order.id] = order

        return [
            TurnLogEntry(
                f"与 {company.name} 签订订单 {order.id}，数量 {action.quantity}，预计 {lead_time} 回合到货。"
            )
        ]

    def _execute_ship_assignment(self, action: ShipAssignmentAction) -> List[TurnLogEntry]:
        ship = self._must_get_ship(action.ship_id)
        if ship.status not in {ShipStatus.IDLE, ShipStatus.DOCKED}:
            raise ActionValidationError("船只当前不可调度")

        if ship.current_port_id != action.origin_port_id:
            raise ActionValidationError("船只不在指定起始港口")

        origin_port = self._must_get_port(action.origin_port_id)
        dest_port = self._must_get_port(action.destination_port_id)

        total_quantity = sum(action.cargo_plan.values())
        if total_quantity > ship.ship_class.cargo_capacity:
            raise ActionValidationError("超出船只载货量")

        loaded_cargo: List[ShipCargo] = []
        for goods_id, quantity in action.cargo_plan.items():
            if quantity <= 0:
                continue
            goods = self._must_get_goods(goods_id)
            if goods.category == "forbidden" and ship.ship_class.forbidden_limit <= 0:
                raise ActionValidationError("该船无法运输违禁品")

            if goods.category == "normal" and quantity > ship.ship_class.normal_limit:
                raise ActionValidationError("超出普通货物携带数量上限")

            loaded_cargo.extend(self._load_goods_from_port(origin_port, goods_id, quantity))

        ship.status = ShipStatus.SAILING
        ship.current_port_id = None
        ship.cargo = loaded_cargo

        voyage_id = self.state.next_voyage_identifier()
        voyage = Voyage(
            id=voyage_id,
            ship_id=ship.id,
            origin_port_id=origin_port.definition.id,
            destination_port_id=dest_port.definition.id,
            planned_distance=action.distance,
            distance_remaining=action.distance,
            depart_turn=self.state.turn,
            cargo=loaded_cargo.copy(),
        )
        self.state.voyages[voyage_id] = voyage

        return [
            TurnLogEntry(
                f"船只 {ship.name} 起航前往 {dest_port.definition.name}，载货 {sum(item.quantity for item in loaded_cargo)}。"
            )
        ]

    def _execute_research(self, action: ResearchAction) -> List[TurnLogEntry]:
        port = self._must_get_port(action.port_id)
        research_state = self.state.research

        topic = research_state.topics.get(action.topic_id)
        if not topic:
            raise ActionValidationError("未知研究项目")

        current_level = research_state.topic_level(topic.id)
        if current_level >= topic.max_level:
            raise ActionValidationError("研究已达最高等级")

        queue_id = len(research_state.queue) + 1
        required_points = 10.0 * (current_level + 1)
        item = ResearchQueueItem(
            id=queue_id,
            port_id=port.definition.id,
            topic_id=topic.id,
            status="in_progress",
            progress_points=0.0,
            required_points=required_points,
            started_turn=self.state.turn,
            completed_turn=None,
        )
        research_state.queue[item.id] = item

        return [TurnLogEntry(f"{port.definition.name} 正在研究 {topic.name}，需要 {required_points:.1f} 研究点。")]

    # ------------------------------------------------------------------ #
    # Systems
    # ------------------------------------------------------------------ #
    def _advance_projects(self) -> List[TurnLogEntry]:
        logs: List[TurnLogEntry] = []
        for port in self.state.ports.values():
            for project in list(port.projects.values()):
                if not project.is_active or project.is_completed:
                    continue

                workers = [port.workers[w_id] for w_id in project.assigned_workers if w_id in port.workers]
                if not workers:
                    project.is_active = False
                    continue

                base_efficiency = sum(worker.effectiveness for worker in workers)
                multiplier = 1 + (len(workers) - 1) * MULTI_WORKER_BONUS
                progress_gain = base_efficiency * multiplier

                research_bonus = self._research_bonus("worker_efficiency_multiplier")
                progress_gain *= 1 + research_bonus

                project.progress += progress_gain

                if project.remaining_work <= 0:
                    project.completed_turn = self.state.turn
                    project.is_active = False
                    logs.append(
                        TurnLogEntry(
                            f"{port.definition.name} 完成项目 {project.project_type.name}，耗时 {self.state.turn - project.started_turn + 1} 回合。"
                        )
                    )
                    self._apply_project_result(port, project, logs)
                    for worker in workers:
                        worker.status = WorkerStatus.IDLE
                        worker.assigned_project = None
        return logs

    def _advance_orders(self) -> List[TurnLogEntry]:
        logs: List[TurnLogEntry] = []
        for order in self.state.orders.values():
            if order.status in {OrderStatus.CANCELLED, OrderStatus.DELIVERED, OrderStatus.EXPIRED}:
                continue

            if order.permission_status == PermissionStatus.REQUESTED:
                order.permission_delay -= 1
                if order.permission_delay <= 0:
                    order.permission_status = PermissionStatus.APPROVED
                    order.status = OrderStatus.IN_PROGRESS
                    logs.append(TurnLogEntry(f"跨港订单 {order.id} 获得许可。"))
                else:
                    continue

            if order.status == OrderStatus.IN_PROGRESS:
                order.turns_until_delivery -= 1
                if order.turns_until_delivery <= 0:
                    order.status = OrderStatus.DELIVERED
                    logs.append(self._deliver_order(order))
        return logs

    def _advance_voyages(self) -> List[TurnLogEntry]:
        logs: List[TurnLogEntry] = []
        arrivals: List[int] = []
        for voyage in self.state.voyages.values():
            ship = self._must_get_ship(voyage.ship_id)
            speed = ship.ship_class.speed_per_turn
            voyage.distance_remaining -= speed
            if voyage.distance_remaining <= 0:
                voyage.arrival_turn = self.state.turn
                logs.extend(self._handle_voyage_arrival(voyage))
                arrivals.append(voyage.id)
        for voyage_id in arrivals:
            self.state.voyages.pop(voyage_id, None)
        return logs

    def _advance_research(self) -> List[TurnLogEntry]:
        logs: List[TurnLogEntry] = []
        research_state = self.state.research

        for item in research_state.queue.values():
            if item.status != "in_progress":
                continue

            port = self._must_get_port(item.port_id)
            progress = port.research_speed
            progress += self._research_bonus("research_speed_multiplier") * progress

            item.progress_points += progress
            if item.progress_points >= item.required_points:
                item.status = "completed"
                item.completed_turn = self.state.turn
                current_level = research_state.levels.get(item.topic_id, 0) + 1
                topic = research_state.topics[item.topic_id]
                research_state.levels[item.topic_id] = current_level
                logs.append(
                    TurnLogEntry(f"{port.definition.name} 的研究「{topic.name}」升级到 Lv.{current_level}。", level="success")
                )

        return logs

    def _update_market(self) -> List[TurnLogEntry]:
        logs: List[TurnLogEntry] = []
        for key, snapshot in self.state.market.items():
            # 简化：供需差异每回合小幅调整
            delta = random.uniform(-1.0, 1.0)
            snapshot.demand = max(1.0, snapshot.demand + delta)
            snapshot.supply = max(1.0, snapshot.supply + random.uniform(-0.5, 0.5))

            diff = snapshot.supply - snapshot.demand
            if diff > 2:
                snapshot.price_gold = max(1, snapshot.price_gold - 1)
                snapshot.price_diamond = max(0, snapshot.price_diamond - 1)
            elif diff < -2:
                snapshot.price_gold += 1
                snapshot.price_diamond += 1

            snapshot.world_stock = max(0.0, snapshot.world_stock + random.uniform(-2.0, 4.0))
        return logs

    def _decrement_shelf_life(self, logs: List[TurnLogEntry]) -> None:
        for port in self.state.ports.values():
            remaining: List[WarehouseStock] = []
            for stock in port.warehouse:
                stock.expires_in -= 1
                if stock.expires_in <= 0:
                    logs.append(TurnLogEntry(f"{port.definition.name} 仓库中的货物过期被销毁。", level="warning"))
                elif stock.quantity > 0:
                    remaining.append(stock)
            port.warehouse = remaining

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    def _must_get_port(self, port_id: int) -> PortState:
        port = self.state.ports.get(port_id)
        if not port:
            raise ActionValidationError(f"港口 {port_id} 不存在")
        return port

    def _must_get_company(self, company_id: int) -> Company:
        company = self.state.companies.get(company_id)
        if not company:
            raise ActionValidationError(f"公司 {company_id} 不存在")
        return company

    def _must_get_goods(self, goods_id: int) -> Goods:
        goods = self.state.goods.get(goods_id)
        if not goods:
            raise ActionValidationError(f"货物 {goods_id} 不存在")
        return goods

    def _must_get_ship(self, ship_id: int) -> Ship:
        ship = self.state.ships.get(ship_id)
        if not ship:
            raise ActionValidationError(f"船只 {ship_id} 不存在")
        return ship

    def _load_goods_from_port(self, port: PortState, goods_id: int, quantity: int) -> List[ShipCargo]:
        available = sum(stock.quantity for stock in port.warehouse if stock.goods_id == goods_id)
        if available < quantity:
            raise ActionValidationError(f"{port.definition.name} 仓库中的货物不足")

        loaded: List[ShipCargo] = []
        remaining = quantity
        for stock in list(port.warehouse):
            if stock.goods_id != goods_id or remaining <= 0:
                continue
            use = min(stock.quantity, remaining)
            stock.quantity -= use
            remaining -= use
            loaded.append(
                ShipCargo(
                    goods_id=goods_id,
                    quantity=use,
                    expires_in=stock.expires_in,
                    source_order_id=None,
                )
            )
            if stock.quantity == 0:
                port.warehouse.remove(stock)

        return loaded

    def _apply_project_result(self, port: PortState, project: Project, logs: List[TurnLogEntry]) -> None:
        if project.project_type == ProjectType.UPGRADE_WAREHOUSE:
            port.warehouse_capacity += 150
            logs.append(TurnLogEntry(f"{port.definition.name} 仓库容量提升至 {port.warehouse_capacity}。", level="success"))
        elif project.project_type == ProjectType.EXPAND_DOCK:
            port.dock_slots += 1
            logs.append(TurnLogEntry(f"{port.definition.name} 可停靠船只增加到 {port.dock_slots} 艘。", level="success"))
        elif project.project_type == ProjectType.BUILD_SHIP:
            ship = self._create_new_ship(port.definition.id)
            logs.append(TurnLogEntry(f"新船只 {ship.name} 下水，停靠在 {port.definition.name}。", level="success"))
        elif project.project_type == ProjectType.RESEARCH:
            self.state.player.research_points += 5
            logs.append(TurnLogEntry("获得额外研究点 +5。", level="success"))

    def _create_new_ship(self, port_id: int) -> Ship:
        if not self.state.ship_classes:
            self.state.ship_classes = self.loader.load_ship_classes()
        template = next(iter(self.state.ship_classes.values()))
        ship_id = max(self.state.ships.keys() or [0]) + 1
        ship = Ship(
            id=ship_id,
            name=f"探索者-{ship_id}",
            ship_class=template,
            home_port_id=port_id,
            status=ShipStatus.IDLE,
            current_port_id=port_id,
        )
        self.state.ships[ship_id] = ship
        return ship

    def _deliver_order(self, order: Order) -> TurnLogEntry:
        port = self._must_get_port(order.storage_port_id)
        goods = self._must_get_goods(order.goods_id)
        port.warehouse.append(
            WarehouseStock(
                goods_id=goods.id,
                quantity=order.quantity,
                expires_in=goods.base_shelf_life,
                source=f"order-{order.id}",
            )
        )
        port.income_gold += goods.sell_gold * order.quantity // 10  # 小额收益模拟
        return TurnLogEntry(f"订单 {order.id} 货物抵达 {port.definition.name} 仓库，可供调度。", level="success")

    def _handle_voyage_arrival(self, voyage: Voyage) -> List[TurnLogEntry]:
        logs: List[TurnLogEntry] = []
        ship = self._must_get_ship(voyage.ship_id)
        destination = self._must_get_port(voyage.destination_port_id)

        gold_earned = 0
        diamond_earned = 0
        for cargo in ship.cargo:
            goods = self._must_get_goods(cargo.goods_id)
            market = self.state.market.get((destination.definition.id, goods.id))
            price_gold = market.price_gold if market else goods.sell_gold
            price_diamond = market.price_diamond if market else goods.sell_diamond

            if destination.definition.id == ship.home_port_id:
                destination.warehouse.append(
                    WarehouseStock(
                        goods_id=goods.id,
                        quantity=cargo.quantity,
                        expires_in=max(cargo.expires_in - 1, 1),
                        source="returned",
                    )
                )
                logs.append(TurnLogEntry(f"{goods.name} 已入库 {destination.definition.name}。"))
            else:
                gold_earned += price_gold * cargo.quantity
                diamond_earned += price_diamond * cargo.quantity

        if gold_earned or diamond_earned:
            self.state.player.gold += gold_earned
            self.state.player.diamond += diamond_earned
            destination.income_gold += gold_earned
            destination.income_diamond += diamond_earned
            self._financial_events.append(
                FinancialEvent(
                    category="trade_sale",
                    amount_gold=gold_earned,
                    amount_diamond=diamond_earned,
                    counterparty=destination.definition.name,
                    reference_type="voyage",
                    reference_id=voyage.id,
                    notes="货物销售收入",
                )
            )
            logs.append(
                TurnLogEntry(
                    f"船只 {ship.name} 在 {destination.definition.name} 售出货物，收入 金币 {gold_earned} / 钻石 {diamond_earned}。",
                    level="success",
                )
            )

        ship.cargo.clear()
        ship.status = ShipStatus.IDLE
        ship.current_port_id = destination.definition.id
        return logs

    def _research_bonus(self, effect_type: str) -> float:
        bonus = 0.0
        research_state = self.state.research
        for (topic_id, level), effect in research_state.effects.items():
            if effect.effect_type != effect_type:
                continue
            if research_state.levels.get(topic_id, 0) >= level:
                bonus += effect.effect_value
        return bonus

    # ------------------------------------------------------------------ #
    # Persistence
    # ------------------------------------------------------------------ #
    def _persist_turn(self, logs: List[TurnLogEntry]) -> None:
        notes = "\n".join(entry.message for entry in logs[:5])
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

        with self.db.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO turns(started_at, ended_at, status, notes)
                VALUES(?, ?, ?, ?)
                """,
                (timestamp, timestamp, "closed", notes[:200]),
            )
            turn_id = cursor.lastrowid

            conn.execute(
                """
                INSERT INTO player_state(turn_id, gold, diamond, rank, reputation, research_points)
                VALUES(?, ?, ?, ?, ?, ?)
                """,
                (
                    turn_id,
                    self.state.player.gold,
                    self.state.player.diamond,
                    self.state.player.rank,
                    self.state.player.reputation,
                    self.state.player.research_points,
                ),
            )

            for port in self.state.ports.values():
                conn.execute(
                    """
                    INSERT INTO port_state(
                        port_id, turn_id, warehouse_capacity, warehouse_used,
                        worker_count, worker_efficiency, dock_slots, research_speed,
                        income_gold, income_diamond, expense_gold, expense_diamond
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        port.definition.id,
                        turn_id,
                        port.warehouse_capacity,
                        port.warehouse_used,
                        len(port.workers),
                        1.0,
                        port.dock_slots,
                        port.research_speed,
                        port.income_gold,
                        port.income_diamond,
                        port.expense_gold,
                        port.expense_diamond,
                    ),
                )

                inventory = defaultdict(int)
                for stock in port.warehouse:
                    inventory[stock.goods_id] += stock.quantity
                for goods_id, quantity in inventory.items():
                    conn.execute(
                        """
                        INSERT INTO warehouse_inventory(port_id, goods_id, turn_id, quantity, expires_turn, source)
                        VALUES(?, ?, ?, ?, ?, ?)
                        """,
                        (
                            port.definition.id,
                            goods_id,
                            turn_id,
                            quantity,
                            self.state.turn + 1,
                            "auto_snapshot",
                        ),
                    )

            for (port_id, goods_id), snapshot in self.state.market.items():
                conn.execute(
                    """
                    INSERT INTO market_state(
                        port_id, goods_id, turn_id,
                        price_gold, price_diamond, demand, supply, world_stock
                    ) VALUES(?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        port_id,
                        goods_id,
                        turn_id,
                        snapshot.price_gold,
                        snapshot.price_diamond,
                        snapshot.demand,
                        snapshot.supply,
                        snapshot.world_stock,
                    ),
                )

            for order in self.state.orders.values():
                conn.execute(
                    """
                    INSERT INTO orders(
                        id, company_id, sign_port_id, storage_port_id, goods_id, quantity,
                        price_gold, price_diamond, lead_time_turns, signed_turn_id,
                        delivery_due_turn, delivered_turn, shelf_life_turns, status, permission_status
                    ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        status=excluded.status,
                        permission_status=excluded.permission_status,
                        delivery_due_turn=excluded.delivery_due_turn
                    """,
                    (
                        order.id,
                        order.company_id,
                        order.sign_port_id,
                        order.storage_port_id,
                        order.goods_id,
                        order.quantity,
                        order.price_gold,
                        order.price_diamond,
                        order.lead_time_turns,
                        turn_id,
                        None,
                        turn_id if order.status == OrderStatus.DELIVERED else None,
                        order.shelf_life_turns,
                        order.status.value,
                        order.permission_status.value,
                    ),
                )

            for event in self._financial_events:
                conn.execute(
                    """
                    INSERT INTO financial_transactions(
                        turn_id, category, amount_gold, amount_diamond, counterparty, reference_type, reference_id, notes
                    ) VALUES(?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        turn_id,
                        event.category,
                        event.amount_gold,
                        event.amount_diamond,
                        event.counterparty,
                        event.reference_type,
                        event.reference_id,
                        event.notes,
                    ),
                )

        self._financial_events.clear()

    # ------------------------------------------------------------------ #
    # Read helpers for UI
    # ------------------------------------------------------------------ #
    def port_overview(self) -> List[Dict[str, object]]:
        overview = []
        for port in self.state.ports.values():
            overview.append(
                {
                    "id": port.definition.id,
                    "name": port.definition.name,
                    "country": port.definition.country,
                    "type": port.definition.type,
                    "warehouse_capacity": port.warehouse_capacity,
                    "warehouse_used": port.warehouse_used,
                    "workers": len(port.workers),
                    "idle_workers": len(port.idle_workers),
                    "dock_slots": port.dock_slots,
                }
            )
        return overview

    def order_status(self) -> List[Dict[str, object]]:
        status = []
        for order in self.state.orders.values():
            goods = self._must_get_goods(order.goods_id)
            company = self._must_get_company(order.company_id)
            status.append(
                {
                    "id": order.id,
                    "goods": goods.name,
                    "company": company.name,
                    "storage_port": self._must_get_port(order.storage_port_id).definition.name,
                    "status": order.status.value,
                    "permission": order.permission_status.value,
                    "eta": max(order.turns_until_delivery, 0),
                }
            )
        return status

    def market_status(self, port_id: int) -> List[Dict[str, object]]:
        data = []
        for (pid, goods_id), snapshot in self.state.market.items():
            if pid != port_id:
                continue
            goods = self._must_get_goods(goods_id)
            data.append(
                {
                    "goods": goods.name,
                    "price_gold": snapshot.price_gold,
                    "price_diamond": snapshot.price_diamond,
                    "demand": round(snapshot.demand, 2),
                    "supply": round(snapshot.supply, 2),
                }
            )
        return data

    def pending_action_descriptions(self) -> List[str]:
        return [action.describe() for action in self.pending_actions]

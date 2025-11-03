from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Dict, List, Optional, Tuple


@dataclass(slots=True)
class Goods:
    id: int
    name: str
    category: str
    rarity: str
    buy_gold: int
    buy_diamond: int
    sell_gold: int
    sell_diamond: int
    base_shelf_life: int


@dataclass(slots=True)
class Company:
    id: int
    port_id: int
    name: str
    goods_id: int
    lead_time_min: int
    lead_time_max: int
    licensing_required: bool
    description: str = ""


@dataclass(slots=True)
class PortDefinition:
    id: int
    name: str
    type: int  # 1=基地，2=NPC，3=走私
    country: str
    pos_x: int
    pos_y: int
    description: str
    base_storage: int
    base_dock_slots: int
    base_workers: int


@dataclass(slots=True)
class MarketSnapshot:
    port_id: int
    goods_id: int
    price_gold: int
    price_diamond: int
    demand: float
    supply: float
    world_stock: float


@dataclass(slots=True)
class WarehouseStock:
    goods_id: int
    quantity: int
    expires_in: int  # turn countdown
    source: str = "order"


class ProjectType(Enum):
    BUILD_SHIP = auto()
    UPGRADE_WAREHOUSE = auto()
    EXPAND_DOCK = auto()
    RESEARCH = auto()


@dataclass(slots=True)
class Project:
    id: int
    project_type: ProjectType
    target_key: str
    required_work: float
    progress: float = 0.0
    assigned_workers: List[int] = field(default_factory=list)
    started_turn: Optional[int] = None
    completed_turn: Optional[int] = None
    is_active: bool = True

    @property
    def remaining_work(self) -> float:
        return max(self.required_work - self.progress, 0.0)

    @property
    def is_completed(self) -> bool:
        return self.completed_turn is not None


class WorkerStatus(Enum):
    IDLE = "idle"
    ASSIGNED = "assigned"
    TRAINING = "training"


@dataclass(slots=True)
class Worker:
    id: int
    name: str
    base_efficiency: float
    skill_level: int
    status: WorkerStatus = WorkerStatus.IDLE
    assigned_project: Optional[int] = None

    @property
    def effectiveness(self) -> float:
        return self.base_efficiency * (1 + 0.1 * (self.skill_level - 1))


@dataclass(slots=True)
class PortState:
    definition: PortDefinition
    workers: Dict[int, Worker] = field(default_factory=dict)
    projects: Dict[int, Project] = field(default_factory=dict)
    warehouse_capacity: int = 0
    dock_slots: int = 0
    research_speed: float = 1.0
    warehouse: List[WarehouseStock] = field(default_factory=list)
    income_gold: int = 0
    income_diamond: int = 0
    expense_gold: int = 0
    expense_diamond: int = 0

    def __post_init__(self) -> None:
        if self.warehouse_capacity == 0:
            self.warehouse_capacity = self.definition.base_storage
        if self.dock_slots == 0:
            self.dock_slots = self.definition.base_dock_slots

    @property
    def warehouse_used(self) -> int:
        return sum(item.quantity for item in self.warehouse)

    @property
    def idle_workers(self) -> List[Worker]:
        return [worker for worker in self.workers.values() if worker.status == WorkerStatus.IDLE]


class OrderStatus(Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    DELIVERED = "delivered"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class PermissionStatus(Enum):
    UNKNOWN = "unknown"
    REQUESTED = "requested"
    APPROVED = "approved"
    REJECTED = "rejected"
    NOT_REQUIRED = "not_required"


@dataclass(slots=True)
class Order:
    id: int
    company_id: int
    sign_port_id: int
    storage_port_id: int
    goods_id: int
    quantity: int
    price_gold: int
    price_diamond: int
    lead_time_turns: int
    signed_turn: int
    delivery_due_turn: int
    shelf_life_turns: int
    status: OrderStatus = OrderStatus.PENDING
    permission_status: PermissionStatus = PermissionStatus.UNKNOWN
    turns_until_delivery: int = 0
    permission_delay: int = 0


class ShipStatus(Enum):
    IDLE = "idle"
    LOADING = "loading"
    SAILING = "sailing"
    DOCKED = "docked"
    OUT_OF_SERVICE = "out_of_service"


@dataclass(slots=True)
class ShipClass:
    id: int
    name: str
    cargo_capacity: int
    normal_limit: int
    forbidden_limit: int
    speed_per_turn: float


@dataclass(slots=True)
class ShipCargo:
    goods_id: int
    quantity: int
    expires_in: int
    source_order_id: Optional[int] = None


@dataclass(slots=True)
class Ship:
    id: int
    name: str
    ship_class: ShipClass
    home_port_id: Optional[int]
    status: ShipStatus = ShipStatus.IDLE
    current_port_id: Optional[int] = None
    cargo: List[ShipCargo] = field(default_factory=list)

    @property
    def cargo_load(self) -> int:
        return sum(item.quantity for item in self.cargo)


@dataclass(slots=True)
class Voyage:
    id: int
    ship_id: int
    origin_port_id: int
    destination_port_id: int
    planned_distance: float
    distance_remaining: float
    depart_turn: int
    arrival_turn: Optional[int] = None
    status: ShipStatus = ShipStatus.SAILING
    cargo: List[ShipCargo] = field(default_factory=list)


@dataclass(slots=True)
class ResearchTopic:
    id: int
    name: str
    category: str
    description: str
    max_level: int


@dataclass(slots=True)
class ResearchEffect:
    topic_id: int
    level: int
    effect_type: str
    effect_value: float


@dataclass(slots=True)
class ResearchQueueItem:
    id: int
    port_id: int
    topic_id: int
    status: str
    progress_points: float
    required_points: float
    started_turn: Optional[int]
    completed_turn: Optional[int]


@dataclass(slots=True)
class ResearchState:
    topics: Dict[int, ResearchTopic] = field(default_factory=dict)
    effects: Dict[Tuple[int, int], ResearchEffect] = field(default_factory=dict)
    queue: Dict[int, ResearchQueueItem] = field(default_factory=dict)
    levels: Dict[int, int] = field(default_factory=dict)

    def topic_level(self, topic_id: int) -> int:
        return self.levels.get(topic_id, 0)

    def effect_bonus(self, topic_id: int, effect_type: str) -> float:
        level = self.topic_level(topic_id)
        total = 0.0
        for lvl in range(1, level + 1):
            effect = self.effects.get((topic_id, lvl))
            if effect and effect.effect_type == effect_type:
                total += effect.effect_value
        return total


@dataclass(slots=True)
class PlayerState:
    gold: int
    diamond: int
    rank: str
    reputation: float
    research_points: float
    stars: int


@dataclass
class GameState:
    turn: int
    player: PlayerState
    ports: Dict[int, PortState] = field(default_factory=dict)
    goods: Dict[int, Goods] = field(default_factory=dict)
    companies: Dict[int, Company] = field(default_factory=dict)
    orders: Dict[int, Order] = field(default_factory=dict)
    ships: Dict[int, Ship] = field(default_factory=dict)
    ship_classes: Dict[int, ShipClass] = field(default_factory=dict)
    voyages: Dict[int, Voyage] = field(default_factory=dict)
    market: Dict[Tuple[int, int], MarketSnapshot] = field(default_factory=dict)
    research: ResearchState = field(default_factory=ResearchState)
    pending_projects: int = 0
    next_project_id: int = 1
    next_order_id: int = 1
    next_voyage_id: int = 1

    def next_project_identifier(self) -> int:
        identifier = self.next_project_id
        self.next_project_id += 1
        return identifier

    def next_order_identifier(self) -> int:
        identifier = self.next_order_id
        self.next_order_id += 1
        return identifier

    def next_voyage_identifier(self) -> int:
        identifier = self.next_voyage_id
        self.next_voyage_id += 1
        return identifier

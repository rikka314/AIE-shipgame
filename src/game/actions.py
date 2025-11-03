from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional

from .models import ProjectType


class ActionValidationError(Exception):
    """Raised when an action fails pre-execution validation."""


@dataclass(slots=True)
class BaseAction:
    def describe(self) -> str:
        return "执行动作"


@dataclass(slots=True)
class BuildAction(BaseAction):
    port_id: int
    project_type: ProjectType
    target_key: str
    worker_ids: Optional[list[int]] = None

    def describe(self) -> str:
        return f"港口 {self.port_id} 开始项目 {self.project_type.name}"


@dataclass(slots=True)
class OrderAction(BaseAction):
    company_id: int
    storage_port_id: int
    quantity: int

    def describe(self) -> str:
        return f"向公司 {self.company_id} 签订订单，数量 {self.quantity}"


@dataclass(slots=True)
class ShipAssignmentAction(BaseAction):
    ship_id: int
    origin_port_id: int
    destination_port_id: int
    distance: float
    cargo_plan: Dict[int, int]  # goods_id -> quantity

    def describe(self) -> str:
        return f"船只 {self.ship_id} 从港口 {self.origin_port_id} 前往 {self.destination_port_id}"


@dataclass(slots=True)
class ResearchAction(BaseAction):
    port_id: int
    topic_id: int

    def describe(self) -> str:
        return f"港口 {self.port_id} 开始研究 {self.topic_id}"

from typing import List, Optional

from src.config.constants import SHIP_CARGO_LIMIT
from .cargo import Cargo
from .port import Port


class Ship:
    """船只模型：管理载货与当前位置。"""

    def __init__(self) -> None:
        self.current_cargo: List[Cargo] = []
        self.current_port: Optional[Port] = None

    def load_cargo(self, cargo: Cargo) -> bool:
        """尝试装货，遵循普通/违禁货的承载上限。"""

        normal_count = sum(1 for item in self.current_cargo if item.type == 0)
        forbidden_count = sum(1 for item in self.current_cargo if item.type == 1)

        if cargo.type == 0 and normal_count >= SHIP_CARGO_LIMIT["max_normal"]:
            return False
        if cargo.type == 1 and forbidden_count >= SHIP_CARGO_LIMIT["max_forbidden"]:
            return False

        self.current_cargo.append(cargo)
        return True

    def unload_cargo(self, cargo_name: str) -> Optional[Cargo]:
        """按名称卸货，用于售卖。"""

        for idx, item in enumerate(self.current_cargo):
            if item.name == cargo_name:
                return self.current_cargo.pop(idx)
        return None

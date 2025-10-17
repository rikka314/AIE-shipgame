import random
from dataclasses import dataclass, field
from typing import List, Tuple

from src.config.constants import CARGO_CONFIG
from .cargo import Cargo


@dataclass
class Port:
    """港口模型：管理基本属性与可购货物。"""

    name: str
    type: int  # 1=基地港，2=NPC港，3=走私港
    country: str
    pos: Tuple[int, int]
    desc: str
    available_cargo: List[Cargo] = field(default_factory=list)

    def generate_available_cargo(self) -> None:
        """根据港口类型刷新货物列表。"""

        self.available_cargo.clear()
        if self.type in (1, 2):
            noodle_cfg = next(cfg for cfg in CARGO_CONFIG if cfg["name"] == "泡面")
            self.available_cargo.append(Cargo(**noodle_cfg))

            other_normal = [cfg for cfg in CARGO_CONFIG if cfg["type"] == 0 and cfg["name"] != "泡面"]
            if other_normal:
                self.available_cargo.append(Cargo(**random.choice(other_normal)))
        else:
            forbidden = [cfg for cfg in CARGO_CONFIG if cfg["type"] == 1]
            for cfg in random.sample(forbidden, k=min(2, len(forbidden))):
                self.available_cargo.append(Cargo(**cfg))

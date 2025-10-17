from dataclasses import dataclass
from typing import Dict


@dataclass
class Cargo:
    """货物模型：保存交易属性并支持序列化。"""

    name: str
    type: int  # 0=普通货物，1=违禁货物
    buy_gold: int
    buy_diamond: int
    sell_gold: int
    sell_diamond: int

    def to_dict(self) -> Dict[str, int]:
        return {
            "name": self.name,
            "type": self.type,
            "buy_gold": self.buy_gold,
            "buy_diamond": self.buy_diamond,
            "sell_gold": self.sell_gold,
            "sell_diamond": self.sell_diamond,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, int]) -> "Cargo":
        return cls(
            name=data["name"],
            type=data["type"],
            buy_gold=data["buy_gold"],
            buy_diamond=data["buy_diamond"],
            sell_gold=data["sell_gold"],
            sell_diamond=data["sell_diamond"],
        )

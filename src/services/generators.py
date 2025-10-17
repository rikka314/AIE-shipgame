from typing import Dict, List

from src.config.constants import (
    HERO_SELECTIONS,
    INIT_DIAMOND,
    INIT_GOLD,
    PLAYER_SAVE_SLOTS,
    PORT_CONFIG,
    RANK_CONFIG,
)
from src.models.port import Port
from src.models.ship import Ship


def create_ports() -> List[Port]:
    ports: List[Port] = []
    for cfg in PORT_CONFIG:
        port_cfg = {**cfg, "pos": tuple(cfg["pos"])}
        ports.append(Port(**port_cfg))
    return ports


def create_ship(start_port: Port) -> Ship:
    ship = Ship()
    ship.current_port = start_port
    return ship


def create_player_state() -> Dict[str, int | str]:
    return {
        "gold": INIT_GOLD,
        "diamond": INIT_DIAMOND,
        "rank": next(iter(RANK_CONFIG)),
        "stars": 0,
        "round": 1,
    }


__all__ = [
    "create_ports",
    "create_ship",
    "create_player_state",
    "HERO_SELECTIONS",
    "PLAYER_SAVE_SLOTS",
]

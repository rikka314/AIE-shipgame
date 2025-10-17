import json
from pathlib import Path
from typing import Any, Dict, List

from src.config.constants import SAVE_DIR

CUSTOM_SAVE_FILE = SAVE_DIR / "custom_saves.json"


def load_custom_saves() -> List[str]:
    if CUSTOM_SAVE_FILE.exists():
        return json.loads(CUSTOM_SAVE_FILE.read_text(encoding="utf-8"))
    return []


def save_custom_saves(saves: List[str]) -> None:
    CUSTOM_SAVE_FILE.write_text(
        json.dumps(saves, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def save_game_state(slot: str, data: Dict[str, Any]) -> Path:
    save_path = SAVE_DIR / f"{slot}.json"
    save_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return save_path


def load_game_state(slot: str) -> Dict[str, Any]:
    save_path = SAVE_DIR / f"{slot}.json"
    if not save_path.exists():
        raise FileNotFoundError(f"存档 {slot} 不存在")
    return json.loads(save_path.read_text(encoding="utf-8"))


def delete_save(slot: str) -> None:
    save_path = SAVE_DIR / f"{slot}.json"
    if save_path.exists():
        save_path.unlink()

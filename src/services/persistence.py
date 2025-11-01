import json
import time
from pathlib import Path
from typing import Any, Dict, List

from src.config.constants import SAVE_DIR


def _save_file_path(slot: str) -> Path:
    return SAVE_DIR / f"{slot}.json"


def _now() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


def save_exists(slot: str) -> bool:
    return _save_file_path(slot).exists()


def list_saved_games() -> List[Dict[str, Any]]:
    games: List[Dict[str, Any]] = []
    for path in sorted(SAVE_DIR.glob("*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue

        games.append(
            {
                "name": payload.get("save_name", path.stem),
                "created_at": payload.get("created_at"),
                "updated_at": payload.get("updated_at"),
                "hero": payload.get("hero"),
                "player_data": payload.get("player_data", {}),
                "path": path,
            }
        )

    games.sort(key=lambda item: item.get("created_at") or "", reverse=True)
    return games


def save_game_state(slot: str, data: Dict[str, Any]) -> Path:
    path = _save_file_path(slot)

    payload = dict(data)
    payload["save_name"] = slot

    if path.exists():
        try:
            existing = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            existing = {}
        payload.setdefault("created_at", existing.get("created_at"))
    payload.setdefault("created_at", _now())
    payload["updated_at"] = _now()

    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def load_game_state(slot: str) -> Dict[str, Any]:
    path = _save_file_path(slot)
    if not path.exists():
        raise FileNotFoundError(f"存档「{slot}」不存在")
    return json.loads(path.read_text(encoding="utf-8"))


def delete_save(slot: str) -> None:
    path = _save_file_path(slot)
    if path.exists():
        path.unlink()

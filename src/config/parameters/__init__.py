"""Gameplay parameter registry for designer-friendly balancing.

The parameter store is JSON-backed to keep it tool-friendly for both
spreadsheet exports and future machine-learning pipelines.
"""

from dataclasses import dataclass
from typing import Any, Dict, Iterable

import json
from pathlib import Path


@dataclass
class ParameterDefinition:
    key: str
    value: Any
    value_type: str
    description: str | None = None
    unit: str | None = None
    metadata: Dict[str, Any] | None = None


@dataclass
class ParameterGroup:
    name: str
    description: str | None
    parameters: Dict[str, ParameterDefinition]

    def __iter__(self) -> Iterable[ParameterDefinition]:
        return iter(self.parameters.values())


class ParameterStore:
    """JSON-backed parameter loader with group-aware lookups."""

    def __init__(self, groups: Dict[str, ParameterGroup]) -> None:
        self._groups = groups

    def get(self, group: str, key: str, default: Any | None = None) -> Any:
        group_obj = self._groups.get(group)
        if not group_obj:
            return default
        definition = group_obj.parameters.get(key)
        if not definition:
            return default
        return definition.value

    def group(self, group: str) -> ParameterGroup | None:
        return self._groups.get(group)

    def groups(self) -> Dict[str, ParameterGroup]:
        return self._groups


def load_default_global_parameters() -> ParameterStore:
    path = Path("src/config/parameters/global_parameters.json")
    data = json.loads(path.read_text(encoding="utf-8"))

    groups: Dict[str, ParameterGroup] = {}
    for name, payload in data.get("groups", {}).items():
        params: Dict[str, ParameterDefinition] = {}
        for key, descriptor in payload.get("parameters", {}).items():
            params[key] = ParameterDefinition(
                key=key,
                value=descriptor.get("value"),
                value_type=descriptor.get("value_type", "any"),
                description=descriptor.get("description"),
                unit=descriptor.get("unit"),
                metadata=descriptor.get("metadata"),
            )
        groups[name] = ParameterGroup(
            name=name,
            description=payload.get("description"),
            parameters=params,
        )

    return ParameterStore(groups)


__all__ = [
    "ParameterDefinition",
    "ParameterGroup",
    "ParameterStore",
    "load_default_global_parameters",
]

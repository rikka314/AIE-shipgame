from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, Optional, Tuple


@dataclass(frozen=True)
class ResearchTopicDef:
    """Single research topic definition."""

    topic_id: str
    slug: str
    names: Dict[str, str]
    category: str
    max_level: int
    base_rp: float
    growth: float
    level_costs: Tuple[int, ...]
    effects: Dict[str, Any]
    metadata: Dict[str, Any]


@dataclass(frozen=True)
class ResearchCatalog:
    """Container for research topics and global formula metadata."""

    version: str
    updated_at: str
    description: str
    formula: str
    round_to: int
    topics: Dict[str, ResearchTopicDef]
    source: Optional[Path] = None

    def iter_topics(self) -> Iterable[ResearchTopicDef]:
        return self.topics.values()

    def get(self, topic_id: str) -> ResearchTopicDef:
        try:
            return self.topics[topic_id]
        except KeyError as exc:
            raise KeyError(f"Research topic '{topic_id}' not found in catalog.") from exc


def load_research_catalog(path: Optional[Path] = None) -> ResearchCatalog:
    target = path or Path(__file__).with_name("research_catalog.json")
    with target.open("r", encoding="utf-8") as handle:
        raw = json.load(handle)

    version = str(raw.get("version", "0.0.0"))
    updated_at = raw.get("updated_at", "")
    description = raw.get("description", "")
    formula = raw.get("formula", "")
    round_to = int(raw.get("round_to", 5))

    topics_payload = raw.get("topics", [])
    topics: Dict[str, ResearchTopicDef] = {}
    for entry in topics_payload:
        topic_id = entry["id"]
        topics[topic_id] = ResearchTopicDef(
            topic_id=topic_id,
            slug=entry.get("slug", topic_id.lower()),
            names=dict(entry.get("name", {})),
            category=entry.get("category", ""),
            max_level=int(entry.get("max_level", 1)),
            base_rp=float(entry.get("base_rp", 0.0)),
            growth=float(entry.get("growth", 1.0)),
            level_costs=tuple(entry.get("level_costs", [])),
            effects=dict(entry.get("effects", {})),
            metadata=dict(entry.get("metadata", {})),
        )

    return ResearchCatalog(
        version=version,
        updated_at=updated_at,
        description=description,
        formula=formula,
        round_to=round_to,
        topics=topics,
        source=target,
    )


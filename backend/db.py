# -*- coding: utf-8 -*-
"""轻量级 SQLite 封装，仅用于早期 Web 原型。
后续可与现有 MySQL schema (src/database/db.py) 做数据同步或迁移。
"""
from __future__ import annotations
import sqlite3
from pathlib import Path
from typing import Any, Dict, List

DB_PATH = Path("data") / "webapp.sqlite"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS ports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    type INTEGER NOT NULL,
    country TEXT NOT NULL,
    x INTEGER NOT NULL,
    y INTEGER NOT NULL,
    desc TEXT
);
"""


def get_db() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH)


def init_db() -> None:
    with get_db() as conn:
        conn.execute(SCHEMA_SQL)


def seed_ports_if_empty(config_ports: List[Dict[str, Any]]) -> None:
    with get_db() as conn:
        cur = conn.execute("SELECT COUNT(*) FROM ports")
        count = cur.fetchone()[0]
        if count > 0:
            return
        for p in config_ports:
            conn.execute(
                "INSERT INTO ports(name, type, country, x, y, desc) VALUES(?,?,?,?,?,?)",
                (p["name"], p["type"], p["country"], p["pos"][0], p["pos"][1], p.get("desc", "")),
            )


def fetch_ports_from_db() -> List[Dict[str, Any]]:
    with get_db() as conn:
        cur = conn.execute("SELECT name, type, country, x, y, desc FROM ports ORDER BY id ASC")
        rows = [
            {
                "name": r[0],
                "type": r[1],
                "country": r[2],
                "x": r[3],
                "y": r[4],
                "desc": r[5] or "",
            }
            for r in cur.fetchall()
        ]
    return rows

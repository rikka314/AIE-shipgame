import csv
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Optional, Sequence, Tuple, Union

from src.config.constants import DATABASE_PATH

# sqlite 不支持布尔列，这里统一用整型 0/1
SCHEMA_VERSION = 1
DEFAULT_EXPORT_FORMAT = "csv"


DDL_STATEMENTS: Tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS meta (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS turns (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        started_at TEXT,
        ended_at TEXT,
        status TEXT NOT NULL DEFAULT 'planned',
        notes TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS actions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        turn_id INTEGER NOT NULL,
        action_type TEXT NOT NULL,
        payload TEXT,
        result TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(turn_id) REFERENCES turns(id) ON DELETE CASCADE
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS ports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        type INTEGER NOT NULL,
        country TEXT NOT NULL,
        pos_x INTEGER NOT NULL,
        pos_y INTEGER NOT NULL,
        description TEXT,
        base_storage INTEGER NOT NULL DEFAULT 0,
        base_dock_slots INTEGER NOT NULL DEFAULT 0,
        base_workers INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS port_state (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        port_id INTEGER NOT NULL,
        turn_id INTEGER NOT NULL,
        warehouse_capacity INTEGER,
        warehouse_used INTEGER,
        worker_count INTEGER,
        worker_efficiency REAL,
        dock_slots INTEGER,
        research_speed REAL,
        income_gold INTEGER DEFAULT 0,
        income_diamond INTEGER DEFAULT 0,
        expense_gold INTEGER DEFAULT 0,
        expense_diamond INTEGER DEFAULT 0,
        notes TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(port_id) REFERENCES ports(id) ON DELETE CASCADE,
        FOREIGN KEY(turn_id) REFERENCES turns(id) ON DELETE CASCADE,
        UNIQUE(port_id, turn_id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS workers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        port_id INTEGER NOT NULL,
        name TEXT,
        base_efficiency REAL NOT NULL DEFAULT 1.0,
        skill_level INTEGER NOT NULL DEFAULT 1,
        status TEXT NOT NULL DEFAULT 'idle',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(port_id) REFERENCES ports(id) ON DELETE CASCADE
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        port_id INTEGER NOT NULL,
        project_type TEXT NOT NULL,
        target_type TEXT,
        target_key TEXT,
        required_work REAL NOT NULL,
        progress REAL NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'queued',
        started_turn_id INTEGER,
        completed_turn_id INTEGER,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(port_id) REFERENCES ports(id) ON DELETE CASCADE,
        FOREIGN KEY(started_turn_id) REFERENCES turns(id),
        FOREIGN KEY(completed_turn_id) REFERENCES turns(id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS worker_assignments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        worker_id INTEGER NOT NULL,
        project_id INTEGER NOT NULL,
        turn_id INTEGER NOT NULL,
        efficiency_multiplier REAL NOT NULL DEFAULT 1.0,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(worker_id) REFERENCES workers(id) ON DELETE CASCADE,
        FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE,
        FOREIGN KEY(turn_id) REFERENCES turns(id) ON DELETE CASCADE,
        UNIQUE(worker_id, project_id, turn_id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS goods (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        category TEXT NOT NULL,
        rarity TEXT,
        buy_gold INTEGER NOT NULL DEFAULT 0,
        buy_diamond INTEGER NOT NULL DEFAULT 0,
        sell_gold INTEGER NOT NULL DEFAULT 0,
        sell_diamond INTEGER NOT NULL DEFAULT 0,
        base_shelf_life INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS companies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        port_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        goods_id INTEGER NOT NULL,
        lead_time_min INTEGER NOT NULL DEFAULT 1,
        lead_time_max INTEGER NOT NULL DEFAULT 1,
        licensing_required INTEGER NOT NULL DEFAULT 0,
        description TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(port_id) REFERENCES ports(id) ON DELETE CASCADE,
        FOREIGN KEY(goods_id) REFERENCES goods(id),
        UNIQUE(port_id, name)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company_id INTEGER NOT NULL,
        sign_port_id INTEGER NOT NULL,
        storage_port_id INTEGER NOT NULL,
        goods_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        price_gold INTEGER NOT NULL DEFAULT 0,
        price_diamond INTEGER NOT NULL DEFAULT 0,
        lead_time_turns INTEGER NOT NULL,
        signed_turn_id INTEGER NOT NULL,
        delivery_due_turn INTEGER NOT NULL,
        delivered_turn INTEGER,
        shelf_life_turns INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending',
        permission_status TEXT NOT NULL DEFAULT 'unknown',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(company_id) REFERENCES companies(id),
        FOREIGN KEY(sign_port_id) REFERENCES ports(id),
        FOREIGN KEY(storage_port_id) REFERENCES ports(id),
        FOREIGN KEY(goods_id) REFERENCES goods(id),
        FOREIGN KEY(signed_turn_id) REFERENCES turns(id),
        FOREIGN KEY(delivery_due_turn) REFERENCES turns(id),
        FOREIGN KEY(delivered_turn) REFERENCES turns(id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS order_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        turn_id INTEGER NOT NULL,
        event_type TEXT NOT NULL,
        data TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(order_id) REFERENCES orders(id) ON DELETE CASCADE,
        FOREIGN KEY(turn_id) REFERENCES turns(id) ON DELETE CASCADE
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS warehouse_inventory (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        port_id INTEGER NOT NULL,
        goods_id INTEGER NOT NULL,
        turn_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        expires_turn INTEGER,
        source TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(port_id) REFERENCES ports(id) ON DELETE CASCADE,
        FOREIGN KEY(goods_id) REFERENCES goods(id),
        FOREIGN KEY(turn_id) REFERENCES turns(id) ON DELETE CASCADE
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS market_state (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        port_id INTEGER NOT NULL,
        goods_id INTEGER NOT NULL,
        turn_id INTEGER NOT NULL,
        price_gold INTEGER NOT NULL,
        price_diamond INTEGER NOT NULL,
        demand REAL NOT NULL,
        supply REAL NOT NULL,
        world_stock REAL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(port_id) REFERENCES ports(id) ON DELETE CASCADE,
        FOREIGN KEY(goods_id) REFERENCES goods(id),
        FOREIGN KEY(turn_id) REFERENCES turns(id) ON DELETE CASCADE,
        UNIQUE(port_id, goods_id, turn_id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS intel_reports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        port_id INTEGER NOT NULL,
        goods_id INTEGER NOT NULL,
        turn_id INTEGER NOT NULL,
        report_type TEXT NOT NULL,
        reported_value REAL NOT NULL,
        error_rate REAL,
        researched_level INTEGER,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(port_id) REFERENCES ports(id) ON DELETE CASCADE,
        FOREIGN KEY(goods_id) REFERENCES goods(id),
        FOREIGN KEY(turn_id) REFERENCES turns(id) ON DELETE CASCADE
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS ship_classes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        cargo_capacity INTEGER NOT NULL,
        normal_limit INTEGER NOT NULL,
        forbidden_limit INTEGER NOT NULL,
        speed_per_turn REAL NOT NULL,
        build_cost_gold INTEGER NOT NULL DEFAULT 0,
        build_cost_diamond INTEGER NOT NULL DEFAULT 0,
        research_level_required INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS ships (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        class_id INTEGER NOT NULL,
        name TEXT NOT NULL UNIQUE,
        home_port_id INTEGER,
        status TEXT NOT NULL DEFAULT 'idle',
        current_port_id INTEGER,
        current_turn_id INTEGER,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(class_id) REFERENCES ship_classes(id),
        FOREIGN KEY(home_port_id) REFERENCES ports(id),
        FOREIGN KEY(current_port_id) REFERENCES ports(id),
        FOREIGN KEY(current_turn_id) REFERENCES turns(id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS voyages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ship_id INTEGER NOT NULL,
        origin_port_id INTEGER NOT NULL,
        destination_port_id INTEGER NOT NULL,
        planned_distance REAL NOT NULL,
        distance_remaining REAL NOT NULL,
        departed_turn_id INTEGER NOT NULL,
        arrival_turn_id INTEGER,
        status TEXT NOT NULL DEFAULT 'en_route',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(ship_id) REFERENCES ships(id) ON DELETE CASCADE,
        FOREIGN KEY(origin_port_id) REFERENCES ports(id),
        FOREIGN KEY(destination_port_id) REFERENCES ports(id),
        FOREIGN KEY(departed_turn_id) REFERENCES turns(id),
        FOREIGN KEY(arrival_turn_id) REFERENCES turns(id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS ship_cargo (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ship_id INTEGER NOT NULL,
        goods_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        loaded_turn_id INTEGER NOT NULL,
        expires_turn_id INTEGER,
        source_order_id INTEGER,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(ship_id) REFERENCES ships(id) ON DELETE CASCADE,
        FOREIGN KEY(goods_id) REFERENCES goods(id),
        FOREIGN KEY(loaded_turn_id) REFERENCES turns(id),
        FOREIGN KEY(expires_turn_id) REFERENCES turns(id),
        FOREIGN KEY(source_order_id) REFERENCES orders(id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS port_docking_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ship_id INTEGER NOT NULL,
        port_id INTEGER NOT NULL,
        turn_id INTEGER NOT NULL,
        fee_paid_gold INTEGER NOT NULL DEFAULT 0,
        fee_paid_diamond INTEGER NOT NULL DEFAULT 0,
        duration_turns INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(ship_id) REFERENCES ships(id) ON DELETE CASCADE,
        FOREIGN KEY(port_id) REFERENCES ports(id) ON DELETE CASCADE,
        FOREIGN KEY(turn_id) REFERENCES turns(id) ON DELETE CASCADE
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS research_topics (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        category TEXT NOT NULL,
        description TEXT,
        max_level INTEGER NOT NULL DEFAULT 5,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS research_queue (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        port_id INTEGER NOT NULL,
        topic_id INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'queued',
        progress_points REAL NOT NULL DEFAULT 0,
        required_points REAL NOT NULL,
        started_turn_id INTEGER,
        completed_turn_id INTEGER,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(port_id) REFERENCES ports(id) ON DELETE CASCADE,
        FOREIGN KEY(topic_id) REFERENCES research_topics(id),
        FOREIGN KEY(started_turn_id) REFERENCES turns(id),
        FOREIGN KEY(completed_turn_id) REFERENCES turns(id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS research_effects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        topic_id INTEGER NOT NULL,
        level INTEGER NOT NULL,
        effect_type TEXT NOT NULL,
        effect_value REAL NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(topic_id) REFERENCES research_topics(id),
        UNIQUE(topic_id, level, effect_type)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS player_state (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        turn_id INTEGER NOT NULL,
        gold INTEGER NOT NULL,
        diamond INTEGER NOT NULL,
        rank TEXT NOT NULL,
        reputation REAL NOT NULL DEFAULT 0,
        research_points REAL NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(turn_id) REFERENCES turns(id) ON DELETE CASCADE,
        UNIQUE(turn_id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS financial_transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        turn_id INTEGER NOT NULL,
        category TEXT NOT NULL,
        amount_gold INTEGER NOT NULL DEFAULT 0,
        amount_diamond INTEGER NOT NULL DEFAULT 0,
        counterparty TEXT,
        reference_type TEXT,
        reference_id INTEGER,
        notes TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(turn_id) REFERENCES turns(id) ON DELETE CASCADE
    );
    """,
)


INDEX_STATEMENTS: Tuple[str, ...] = (
    "CREATE INDEX IF NOT EXISTS idx_actions_turn ON actions(turn_id);",
    "CREATE INDEX IF NOT EXISTS idx_port_state_port_turn ON port_state(port_id, turn_id);",
    "CREATE INDEX IF NOT EXISTS idx_workers_port ON workers(port_id);",
    "CREATE INDEX IF NOT EXISTS idx_projects_port ON projects(port_id);",
    "CREATE INDEX IF NOT EXISTS idx_orders_company ON orders(company_id);",
    "CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);",
    "CREATE INDEX IF NOT EXISTS idx_warehouse_port_turn ON warehouse_inventory(port_id, turn_id);",
    "CREATE INDEX IF NOT EXISTS idx_market_state_port_goods_turn ON market_state(port_id, goods_id, turn_id);",
    "CREATE INDEX IF NOT EXISTS idx_voyages_ship ON voyages(ship_id);",
    "CREATE INDEX IF NOT EXISTS idx_ship_cargo_ship ON ship_cargo(ship_id);",
    "CREATE INDEX IF NOT EXISTS idx_intel_reports_port_goods ON intel_reports(port_id, goods_id);",
    "CREATE INDEX IF NOT EXISTS idx_research_queue_port_topic ON research_queue(port_id, topic_id);",
    "CREATE INDEX IF NOT EXISTS idx_financial_transactions_turn ON financial_transactions(turn_id);",
)


class DatabaseManager:
    """封装 SQLite 读写与 schema 初始化逻辑。"""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db_path = db_path or DATABASE_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.db_path.as_posix())
        try:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON;")
            yield connection
            connection.commit()
        finally:
            connection.close()

    def initialize_schema(self) -> None:
        with self.connect() as conn:
            for statement in DDL_STATEMENTS:
                conn.executescript(statement)
            for statement in INDEX_STATEMENTS:
                conn.execute(statement)
            self._update_schema_version(conn)

    def _update_schema_version(self, conn: sqlite3.Connection) -> None:
        conn.execute(
            """
            INSERT INTO meta(key, value)
            VALUES('schema_version', ?)
            ON CONFLICT(key) DO UPDATE SET value=excluded.value;
            """,
            (str(SCHEMA_VERSION),),
        )

    def execute(self, query: str, params: Sequence[Any] = ()) -> None:
        with self.connect() as conn:
            conn.execute(query, params)

    def executemany(self, query: str, param_list: Iterable[Sequence[Any]]) -> None:
        with self.connect() as conn:
            conn.executemany(query, list(param_list))

    def fetch_all(self, query: str, params: Sequence[Any] = ()) -> List[sqlite3.Row]:
        with self.connect() as conn:
            cursor = conn.execute(query, params)
            rows = cursor.fetchall()
        return rows

    def fetch_one(self, query: str, params: Sequence[Any] = ()) -> Optional[sqlite3.Row]:
        with self.connect() as conn:
            cursor = conn.execute(query, params)
            row = cursor.fetchone()
        return row

    def upsert(self, table: str, data: Dict[str, Any], conflict_keys: Sequence[str]) -> None:
        columns = ", ".join(data.keys())
        placeholders = ", ".join(["?"] * len(data))
        update_clause = ", ".join(f"{col}=excluded.{col}" for col in data.keys())
        conflict_clause = ", ".join(conflict_keys)
        sql = f"""
        INSERT INTO {table} ({columns})
        VALUES ({placeholders})
        ON CONFLICT({conflict_clause}) DO UPDATE SET {update_clause};
        """
        self.execute(sql, tuple(data.values()))

    def export_table(
        self,
        table_name: str,
        output_path: Optional[Path] = None,
        format: str = DEFAULT_EXPORT_FORMAT,
    ) -> Path:
        """导出表数据，默认 CSV，方便在 Windows 上直接导入深度学习流程。"""

        format = format.lower()
        if output_path is None:
            suffix = ".csv" if format == "csv" else ".jsonl"
            output_path = self.db_path.with_name(f"{table_name}{suffix}")

        rows = self.fetch_all(f"SELECT * FROM {table_name};")
        if format == "csv":
            with output_path.open("w", newline="", encoding="utf-8") as fp:
                writer = csv.writer(fp)
                if rows:
                    writer.writerow(rows[0].keys())
                    for row in rows:
                        writer.writerow([row[col] for col in row.keys()])
            return output_path

        if format in {"json", "jsonl"}:
            with output_path.open("w", encoding="utf-8") as fp:
                for row in rows:
                    fp.write(json.dumps(dict(row), ensure_ascii=False))
                    fp.write("\n")
            return output_path

        if format in {"parquet", "arrow", "dataframe"}:
            try:
                import pandas as pd  # type: ignore
            except ModuleNotFoundError as exc:
                raise RuntimeError(
                    "需要 pandas 才能导出为 DataFrame/Parquet，请先安装 pandas"
                ) from exc

            frame = pd.DataFrame([dict(row) for row in rows])
            if format == "dataframe":
                output_path = output_path.with_suffix(".pkl")
                frame.to_pickle(output_path)
                return output_path
            output_path = output_path.with_suffix(".parquet")
            frame.to_parquet(output_path, index=False)
            return output_path

        raise ValueError(f"不支持的导出格式：{format}")

    def ingest_json_records(
        self,
        table_name: str,
        records: Iterable[Dict[str, Any]],
        conflict_keys: Optional[Sequence[str]] = None,
    ) -> None:
        """快速写入 JSON 记录，可选冲突键用以 upsert。"""

        records = list(records)
        if not records:
            return

        columns = list(records[0].keys())
        placeholders = ", ".join("?" for _ in columns)
        sql = f"INSERT INTO {table_name} ({', '.join(columns)}) VALUES ({placeholders})"

        if conflict_keys:
            update_expr = ", ".join(f"{col}=excluded.{col}" for col in columns)
            sql += f" ON CONFLICT({', '.join(conflict_keys)}) DO UPDATE SET {update_expr}"

        values = [tuple(record[col] for col in columns) for record in records]
        self.executemany(sql, values)


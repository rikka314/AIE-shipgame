import csv
import json
import re
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Mapping, Optional, Sequence, Tuple

import pymysql
from pymysql.cursors import DictCursor

from src.config.constants import DATABASE_CONFIG

# 布尔列统一使用整型 0/1
SCHEMA_VERSION = 1
DEFAULT_EXPORT_FORMAT = "csv"


DDL_STATEMENTS: Tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS meta (
        `key` TEXT PRIMARY KEY,
        `value` TEXT NOT NULL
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


def _convert_sqlite_to_mysql(statement: str, charset: str) -> str:
    stmt = statement.strip()
    if not stmt:
        return stmt

    stmt = re.sub(
        r"\bINTEGER PRIMARY KEY AUTOINCREMENT\b",
        "INT AUTO_INCREMENT PRIMARY KEY",
        stmt,
        flags=re.IGNORECASE,
    )
    stmt = re.sub(r"\bINTEGER\b", "INT", stmt, flags=re.IGNORECASE)
    stmt = re.sub(r"\bREAL\b", "DOUBLE", stmt, flags=re.IGNORECASE)
    stmt = re.sub(
        r"created_at\s+TEXT\s+NOT NULL\s+DEFAULT\s+CURRENT_TIMESTAMP",
        "created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP",
        stmt,
        flags=re.IGNORECASE,
    )
    stmt = re.sub(
        r"updated_at\s+TEXT\s+NOT NULL\s+DEFAULT\s+CURRENT_TIMESTAMP",
        (
            "updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP "
            "ON UPDATE CURRENT_TIMESTAMP"
        ),
        stmt,
        flags=re.IGNORECASE,
    )
    stmt = re.sub(
        r"TEXT\s+PRIMARY KEY",
        "VARCHAR(191) PRIMARY KEY",
        stmt,
        flags=re.IGNORECASE,
    )
    stmt = re.sub(
        r"TEXT\s+NOT\s+NULL\s+UNIQUE",
        "VARCHAR(191) NOT NULL UNIQUE",
        stmt,
        flags=re.IGNORECASE,
    )
    stmt = re.sub(
        r"TEXT\s+UNIQUE",
        "VARCHAR(191) UNIQUE",
        stmt,
        flags=re.IGNORECASE,
    )
    stmt = re.sub(
        r"TEXT\s+NOT\s+NULL\s+DEFAULT",
        "VARCHAR(191) NOT NULL DEFAULT",
        stmt,
        flags=re.IGNORECASE,
    )

    def _replace_text_columns(match) -> str:
        column = match.group(1)
        lower = column.lower()
        if lower in {
            "description",
            "payload",
            "notes",
            "value",
            "result",
            "data",
            "details",
            "message",
        } or lower.endswith(("notes", "payload", "description")):
            return f"{column} TEXT"
        return f"{column} VARCHAR(191)"

    stmt = re.sub(r"(\b\w+\b)\s+TEXT\b", _replace_text_columns, stmt, flags=re.IGNORECASE)

    stmt = stmt.rstrip(";")
    if stmt.upper().startswith("CREATE TABLE"):
        stmt = f"{stmt} ENGINE=InnoDB DEFAULT CHARSET={charset};"
    else:
        stmt = f"{stmt};"
    return stmt


def _prepare_query(query: str) -> str:
    return query if "?" not in query else query.replace("?", "%s")


def _prepare_index_statement(statement: str) -> str:
    stmt = statement.strip()
    if not stmt:
        return stmt
    stmt = stmt.rstrip(";")
    stmt = re.sub(r"\s+IF\s+NOT\s+EXISTS\s+", " ", stmt, flags=re.IGNORECASE)
    return f"{stmt};"


class _ConnectionWrapper:
    def __init__(self, connection: "pymysql.connections.Connection") -> None:
        self._connection = connection

    def execute(self, query: str, params: Sequence[Any] | None = None):
        cursor = self._connection.cursor()
        cursor.execute(_prepare_query(query), tuple(params or ()))
        return cursor

    def executemany(self, query: str, param_list: Iterable[Sequence[Any]]):
        params = [tuple(item) for item in param_list]
        if not params:
            return None
        cursor = self._connection.cursor()
        cursor.executemany(_prepare_query(query), params)
        return cursor


class DatabaseManager:
    """封装 MySQL 读写与 schema 初始化逻辑。"""

    def __init__(self, config: Optional[Mapping[str, Any]] = None) -> None:
        self._config: Dict[str, Any] = dict(DATABASE_CONFIG)
        if config:
            self._config.update(config)
        self.initialize_schema()

    @contextmanager
    def connect(self) -> Iterator[_ConnectionWrapper]:
        connection = pymysql.connect(
            host=self._config["host"],
            port=int(self._config.get("port", 3306)),
            user=self._config["user"],
            password=self._config["password"],
            database=self._config["database"],
            charset=self._config.get("charset", "utf8mb4"),
            cursorclass=DictCursor,
            autocommit=False,
        )
        wrapper = _ConnectionWrapper(connection)
        try:
            yield wrapper
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize_schema(self) -> None:
        with self.connect() as conn:
            for statement in DDL_STATEMENTS:
                mysql_stmt = _convert_sqlite_to_mysql(statement, self._config.get("charset", "utf8mb4"))
                if not mysql_stmt:
                    continue
                cursor = conn.execute(mysql_stmt)
                cursor.close()
            for statement in INDEX_STATEMENTS:
                mysql_stmt = _prepare_index_statement(statement)
                if not mysql_stmt:
                    continue
                try:
                    cursor = conn.execute(mysql_stmt)
                except (pymysql.err.InternalError, pymysql.err.OperationalError) as exc:
                    # 1061 = duplicate key name
                    if exc.args and exc.args[0] == 1061:
                        continue
                    raise
                else:
                    cursor.close()
            self._update_schema_version(conn)

    def _update_schema_version(self, conn: _ConnectionWrapper) -> None:
        cursor = conn.execute(
            """
            INSERT INTO meta(`key`, `value`)
            VALUES(%s, %s)
            ON DUPLICATE KEY UPDATE value=VALUES(value);
            """,
            ("schema_version", str(SCHEMA_VERSION)),
        )
        cursor.close()

    def execute(self, query: str, params: Sequence[Any] = ()) -> None:
        with self.connect() as conn:
            cursor = conn.execute(query, params)
            if cursor is not None:
                cursor.close()

    def executemany(self, query: str, param_list: Iterable[Sequence[Any]]) -> None:
        params = [tuple(item) for item in param_list]
        if not params:
            return
        with self.connect() as conn:
            cursor = conn.executemany(query, params)
            if cursor is not None:
                cursor.close()

    def fetch_all(self, query: str, params: Sequence[Any] = ()) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            cursor = conn.execute(query, params)
            rows = cursor.fetchall()
            cursor.close()
        return list(rows)

    def fetch_one(self, query: str, params: Sequence[Any] = ()) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            cursor = conn.execute(query, params)
            row = cursor.fetchone()
            cursor.close()
        return row

    def upsert(self, table: str, data: Dict[str, Any], conflict_keys: Sequence[str]) -> None:
        column_names = list(data.keys())
        columns = ", ".join(f"`{col}`" for col in column_names)
        placeholders = ", ".join("%s" for _ in column_names)
        update_clause = ", ".join(f"`{col}`=VALUES(`{col}`)" for col in column_names)
        sql = f"""
        INSERT INTO {table} ({columns})
        VALUES ({placeholders})
        ON DUPLICATE KEY UPDATE {update_clause};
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
            output_path = Path.cwd() / f"{table_name}{suffix}"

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
        placeholders = ", ".join("%s" for _ in columns)
        column_clause = ", ".join(f"`{col}`" for col in columns)
        sql = f"INSERT INTO {table_name} ({column_clause}) VALUES ({placeholders})"

        if conflict_keys:
            update_expr = ", ".join(f"`{col}`=VALUES(`{col}`)" for col in columns)
            sql += f" ON DUPLICATE KEY UPDATE {update_expr}"

        values = [tuple(record[col] for col in columns) for record in records]
        self.executemany(sql, values)

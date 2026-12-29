from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
_ENV_DB_PATH = os.environ.get("TRAFFIC_DB_PATH")
DEFAULT_DB_PATH = Path(_ENV_DB_PATH) if _ENV_DB_PATH else DATA_DIR / "traffic.db"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class DatabaseManager:
    """SQLite persistence for simulation runs, optimization comparisons, math experiments, and settings."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS simulation_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    scenario TEXT NOT NULL,
                    control_mode TEXT NOT NULL,
                    seed INTEGER NOT NULL,
                    config_json TEXT NOT NULL,
                    summary_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS optimization_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    scenario TEXT NOT NULL,
                    seed INTEGER NOT NULL,
                    fixed_metrics_json TEXT NOT NULL,
                    adaptive_metrics_json TEXT NOT NULL,
                    improvements_json TEXT NOT NULL,
                    recommended_timings_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS math_experiments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    module_name TEXT NOT NULL,
                    title TEXT NOT NULL,
                    input_json TEXT NOT NULL,
                    output_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS app_settings (
                    key TEXT PRIMARY KEY,
                    value_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )

    def check_health(self) -> Dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT count(*) AS cnt FROM sqlite_master WHERE type='table'"
            ).fetchone()
            return {
                "connected": True,
                "path": str(self.db_path),
                "table_count": int(row["cnt"]) if row else 0,
            }

    def save_simulation_run(
        self,
        scenario: str,
        control_mode: str,
        seed: int,
        config: Dict[str, Any],
        summary: Dict[str, Any],
    ) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO simulation_runs (created_at, scenario, control_mode, seed, config_json, summary_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (_utc_now(), scenario, control_mode, seed, json.dumps(config), json.dumps(summary)),
            )
            return int(cur.lastrowid)

    def list_simulation_runs(self, limit: int = 50) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM simulation_runs ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [
                {
                    "id": r["id"],
                    "created_at": r["created_at"],
                    "scenario": r["scenario"],
                    "control_mode": r["control_mode"],
                    "seed": r["seed"],
                    "config": json.loads(r["config_json"]),
                    "summary": json.loads(r["summary_json"]),
                }
                for r in rows
            ]

    def save_optimization_run(
        self,
        scenario: str,
        seed: int,
        fixed_metrics: Dict[str, Any],
        adaptive_metrics: Dict[str, Any],
        improvements: Dict[str, Any],
        recommended_timings: Dict[str, Any],
    ) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO optimization_runs (
                    created_at, scenario, seed, fixed_metrics_json,
                    adaptive_metrics_json, improvements_json, recommended_timings_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    _utc_now(),
                    scenario,
                    seed,
                    json.dumps(fixed_metrics),
                    json.dumps(adaptive_metrics),
                    json.dumps(improvements),
                    json.dumps(recommended_timings),
                ),
            )
            return int(cur.lastrowid)

    def list_optimization_runs(self, limit: int = 30) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM optimization_runs ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [
                {
                    "id": r["id"],
                    "created_at": r["created_at"],
                    "scenario": r["scenario"],
                    "seed": r["seed"],
                    "fixed_metrics": json.loads(r["fixed_metrics_json"]),
                    "adaptive_metrics": json.loads(r["adaptive_metrics_json"]),
                    "improvements": json.loads(r["improvements_json"]),
                    "recommended_timings": json.loads(r["recommended_timings_json"]),
                }
                for r in rows
            ]

    def save_math_experiment(
        self,
        module_name: str,
        title: str,
        input_data: Dict[str, Any],
        output_data: Dict[str, Any],
    ) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO math_experiments (created_at, module_name, title, input_json, output_json)
                VALUES (?, ?, ?, ?, ?)
                """,
                (_utc_now(), module_name, title, json.dumps(input_data), json.dumps(output_data)),
            )
            return int(cur.lastrowid)

    def list_math_experiments(self, limit: int = 50) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM math_experiments ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [
                {
                    "id": r["id"],
                    "created_at": r["created_at"],
                    "module_name": r["module_name"],
                    "title": r["title"],
                    "input": json.loads(r["input_json"]),
                    "output": json.loads(r["output_json"]),
                }
                for r in rows
            ]

    def get_settings(self) -> Dict[str, Any]:
        defaults: Dict[str, Any] = {
            "theme": "dark",
            "default_cycle_duration": 60.0,
            "min_green": 10.0,
            "max_green": 45.0,
            "yellow_duration": 3.0,
            "all_red_duration": 2.0,
            "pedestrian_min_green": 12.0,
            "include_pedestrian_constraint": True,
            "simulation_dt": 0.1,
            "numerical_tolerance": 1e-9,
        }
        with self._connect() as conn:
            rows = conn.execute("SELECT key, value_json FROM app_settings").fetchall()
            for r in rows:
                defaults[r["key"]] = json.loads(r["value_json"])
        return defaults

    def update_settings(self, updates: Dict[str, Any]) -> Dict[str, Any]:
        now = _utc_now()
        with self._connect() as conn:
            for k, v in updates.items():
                conn.execute(
                    """
                    INSERT INTO app_settings (key, value_json, updated_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json, updated_at=excluded.updated_at
                    """,
                    (k, json.dumps(v), now),
                )
        return self.get_settings()

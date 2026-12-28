from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from sqlalchemy import text

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.database.connection import get_engine  # noqa: E402

SCHEMAS = ("raw", "staging", "core", "marts")


def build_engine_from_env():
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = int(os.getenv("POSTGRES_PORT", "5432"))
    database = os.getenv("POSTGRES_DB", "nasa_de")
    username = os.getenv("POSTGRES_USER", "nasa_user")
    password = os.getenv("POSTGRES_PASSWORD", "")

    if not password:
        raise RuntimeError("POSTGRES_PASSWORD is not set. Load .env before running init_db.py.")

    return get_engine(
        host=host,
        port=port,
        database=database,
        username=username,
        password=password,
    )


def run_sql_files(sql_dir: Path, dry_run: bool = False) -> None:
    sql_files = sorted(sql_dir.glob("*.sql"))
    if not sql_files:
        raise FileNotFoundError(f"No .sql files found in {sql_dir}")

    if dry_run:
        for schema in SCHEMAS:
            print(f"[init_db][dry-run] CREATE SCHEMA IF NOT EXISTS {schema};")
        for sql_file in sql_files:
            print(f"[init_db][dry-run] Apply {sql_file.relative_to(ROOT_DIR)}")
        return

    engine = build_engine_from_env()

    with engine.begin() as conn:
        for schema in SCHEMAS:
            stmt = f"CREATE SCHEMA IF NOT EXISTS {schema};"
            print(f"[init_db] {stmt}")
            conn.execute(text(stmt))

        for sql_file in sql_files:
            sql_text = sql_file.read_text(encoding="utf-8").strip()
            if not sql_text:
                print(f"[init_db] Skip empty file: {sql_file.name}")
                continue

            print(f"[init_db] Applying {sql_file.relative_to(ROOT_DIR)} ...")
            conn.execute(text(sql_text))

    print("[init_db] Done.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize PostgreSQL schemas and RAW tables.")
    parser.add_argument(
        "--sql-dir",
        type=Path,
        default=ROOT_DIR / "sql",
        help="Path to directory with .sql scripts (default: ./sql)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print statements without executing against PostgreSQL",
    )
    args = parser.parse_args()
    run_sql_files(args.sql_dir, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
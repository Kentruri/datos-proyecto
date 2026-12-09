"""Fase de CARGA: crea el esquema estrella en PostgreSQL (sql/datamart_schema.sql)
y carga dimensiones y hechos con COPY (formato CSV), registrando cada paso en la
tabla de auditoría etl_run_log."""
from __future__ import annotations

import io
import logging
from datetime import datetime

import pandas as pd

from .config import ROOT, pg_connect, settings

log = logging.getLogger("etl.load")
SCHEMA_SQL = ROOT / "sql" / "datamart_schema.sql"

# el orden respeta las llaves foráneas (dimensiones antes que hechos)
LOAD_ORDER = ["dim_date", "dim_sales_territory", "dim_currency", "dim_promotion", "dim_sales_reason",
              "dim_product", "dim_customer", "dim_reseller", "dim_employee",
              "fact_internet_sales", "fact_reseller_sales", "bridge_internet_sales_reason"]


def create_schema(conn) -> None:
    with conn.cursor() as cur:
        cur.execute(SCHEMA_SQL.read_text(encoding="utf-8"))
    log.info("esquema creado desde %s", SCHEMA_SQL.relative_to(ROOT))


def copy_dataframe(conn, table: str, df: pd.DataFrame, run_id: str) -> int:
    """Carga un DataFrame con COPY ... FROM STDIN (CSV). Los nulos viajan como cadena vacía.
    Columnas de control: etl_run_id se agrega aquí; etl_fecha_carga la pone PostgreSQL (DEFAULT now())."""
    df = df.copy()
    df["etl_run_id"] = run_id
    for col in df.columns:          # flotantes con valores enteros (p. ej. tras Parquet) -> enteros anulables
        if pd.api.types.is_float_dtype(df[col]):
            nn = df[col].dropna()
            if len(nn) and (nn % 1 == 0).all() and nn.abs().max() < 9e15:
                df[col] = df[col].astype("Int64")
    buf = io.StringIO()
    df.to_csv(buf, index=False, header=False, na_rep="", date_format="%Y-%m-%d")
    buf.seek(0)
    cols = ", ".join(df.columns)
    with conn.cursor() as cur:
        with cur.copy(f"COPY {table} ({cols}) FROM STDIN WITH (FORMAT csv, NULL '')") as copy:
            while chunk := buf.read(1 << 20):
                copy.write(chunk)
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        return cur.fetchone()[0]


def log_step(conn, run_id: str, step: str, obj: str, rows, started: datetime, status: str, message: str | None = None):
    with conn.cursor() as cur:
        cur.execute("INSERT INTO etl_run_log (run_id, step, object_name, rows_affected, started_at, finished_at, status, message) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                    (run_id, step, obj, rows, started, datetime.now(), status, message))


def run(frames: dict[str, pd.DataFrame], run_id: str, recreate: bool = True) -> dict[str, int]:
    """Carga todas las tablas en el orden de dependencias dentro de una única transacción."""
    conn = pg_connect(settings.pg_dm_db, autocommit=False)
    counts = {}
    try:
        if recreate:
            create_schema(conn)
        else:
            with conn.cursor() as cur:
                cur.execute("TRUNCATE " + ", ".join(reversed(LOAD_ORDER)) + " CASCADE")
        for table in LOAD_ORDER:
            started = datetime.now()
            try:
                n = copy_dataframe(conn, table, frames[table], run_id)
            except Exception as exc:                       # noqa: BLE001
                conn.rollback()
                log.error("fallo cargando %s: %s", table, exc)
                raise
            counts[table] = n
            log_step(conn, run_id, "load", table, n, started, "OK")
            log.info("cargada %-30s %9s filas en %5.1f s", table, f"{n:,}", (datetime.now() - started).total_seconds())
        with conn.cursor() as cur:
            cur.execute("ANALYZE")
        conn.commit()
        log.info("transacción confirmada (%s filas en %d tablas)", f"{sum(counts.values()):,}", len(counts))
    finally:
        conn.close()
    return counts

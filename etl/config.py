"""Configuración centralizada de conexiones (lee el archivo .env del proyecto)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    mssql_host: str = os.getenv("MSSQL_HOST", "localhost")
    mssql_port: int = int(os.getenv("MSSQL_PORT", "1433"))
    mssql_user: str = os.getenv("MSSQL_USER", "sa")
    mssql_password: str = os.getenv("MSSQL_PASSWORD", "")
    mssql_oltp_db: str = os.getenv("MSSQL_OLTP_DB", "AdventureWorks2025")
    mssql_dw_db: str = os.getenv("MSSQL_DW_DB", "AdventureWorksDW2025")

    pg_host: str = os.getenv("PG_HOST", "localhost")
    pg_port: int = int(os.getenv("PG_PORT", "5432"))
    pg_user: str = os.getenv("PG_USER", os.getenv("USER", "postgres"))
    pg_password: str = os.getenv("PG_PASSWORD", "")
    pg_dw_db: str = os.getenv("PG_DW_DB", "adventureworks_dw")
    pg_dm_db: str = os.getenv("PG_DM_DB", "aw_datamart")


settings = Settings()


def mssql_connect(database: str | None = None, as_dict: bool = False):
    """Conexión a SQL Server mediante pymssql (FreeTDS)."""
    import pymssql

    return pymssql.connect(
        server=settings.mssql_host,
        port=settings.mssql_port,
        user=settings.mssql_user,
        password=settings.mssql_password,
        database=database or settings.mssql_oltp_db,
        as_dict=as_dict,
        login_timeout=30,
    )


def pg_connect(database: str | None = None, autocommit: bool = False):
    """Conexión a PostgreSQL mediante psycopg 3."""
    import psycopg

    return psycopg.connect(
        host=settings.pg_host,
        port=settings.pg_port,
        user=settings.pg_user,
        password=settings.pg_password or None,
        dbname=database or settings.pg_dm_db,
        autocommit=autocommit,
    )


def pg_url(database: str | None = None) -> str:
    """URL SQLAlchemy para PostgreSQL."""
    pw = f":{settings.pg_password}" if settings.pg_password else ""
    return (
        f"postgresql+psycopg://{settings.pg_user}{pw}@{settings.pg_host}:"
        f"{settings.pg_port}/{database or settings.pg_dm_db}"
    )


def mssql_url(database: str | None = None) -> str:
    """URL SQLAlchemy para SQL Server."""
    return (
        f"mssql+pymssql://{settings.mssql_user}:{settings.mssql_password}@"
        f"{settings.mssql_host}:{settings.mssql_port}/{database or settings.mssql_oltp_db}"
    )

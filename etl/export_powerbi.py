"""Exporta la bodega que cargó el ETL (aw_datamart en PostgreSQL) a un Excel para Power BI.

    python -m etl.export_powerbi        (o: make powerbi)

Una hoja por tabla, con los mismos nombres y columnas del datamart (incluidas las
columnas de control etl_run_id y etl_fecha_carga). En Power BI: Obtener datos > Excel,
marcar las 12 hojas y Cargar. Es la salida del ETL, no la base operacional.
"""
from __future__ import annotations

from decimal import Decimal

import pandas as pd
from sqlalchemy import create_engine, text

from .config import ROOT, pg_url, settings
from .load import LOAD_ORDER

OUT = ROOT / "powerbi" / "aw_datamart_powerbi.xlsx"


def main() -> None:
    engine = create_engine(pg_url(settings.pg_dm_db))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    total = 0
    with engine.connect() as conn, pd.ExcelWriter(OUT, engine="xlsxwriter",
                                                  date_format="yyyy-mm-dd", datetime_format="yyyy-mm-dd hh:mm:ss") as xw:
        for table in LOAD_ORDER:
            df = pd.read_sql(text(f"SELECT * FROM {table}"), conn)
            for col in df.columns:  # numeric de PostgreSQL llega como Decimal: a número para Excel/Power BI
                if df[col].map(lambda v: isinstance(v, Decimal)).any():
                    df[col] = df[col].astype(float)
            df.to_excel(xw, sheet_name=table, index=False)
            xw.sheets[table].freeze_panes(1, 0)
            total += len(df)
            print(f"  {table:<30} {len(df):>8,} filas")
    print(f"  -> {OUT.relative_to(ROOT)}  ({total:,} filas en {len(LOAD_ORDER)} hojas)")


if __name__ == "__main__":
    main()

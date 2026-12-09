#!/usr/bin/env python
"""Orquestador de la herramienta ETL (línea de comandos).

    python -m etl.run_etl all          # extraer + transformar + cargar + validar
    python -m etl.run_etl extract      # solo extracción a data/staging (Parquet)
    python -m etl.run_etl transform    # solo transformación a data/transformed (Parquet)
    python -m etl.run_etl load         # solo carga a PostgreSQL (recrea el esquema)
    python -m etl.run_etl validate     # conciliación datamart vs OLTP (y vs DW oficial)

Opciones: --no-recreate (trunca en vez de recrear el esquema), --log (ruta del archivo de log).
"""
from __future__ import annotations

import argparse
import logging
import sys
import time
from datetime import datetime

from . import extract, load, transform
from .config import ROOT, mssql_connect, pg_connect, settings

log = logging.getLogger("etl")
LOG_FILE = ROOT / "docs" / "anexos" / "etl_log.txt"
REPORT = ROOT / "docs" / "anexos" / "etl_validacion.md"


# ----------------------------------------------------------------------------
# validación / conciliación
# ----------------------------------------------------------------------------
def _one(cur, sql, params=None):
    cur.execute(sql, params or ())
    return cur.fetchone()


def validate(run_id: str, checks: list[dict] | None) -> bool:
    pg = pg_connect(settings.pg_dm_db, autocommit=True)
    ms = mssql_connect(settings.mssql_oltp_db)
    pc, mc = pg.cursor(), ms.cursor()
    rows = []

    # 1. conteos por tabla en el datamart
    counts = {}
    for t in load.LOAD_ORDER:
        counts[t] = _one(pc, f"SELECT COUNT(*) FROM {t}")[0]

    # 2. conciliación con el OLTP por canal
    for name, flag, table in (("Internet Sales", 1, "fact_internet_sales"), ("Reseller Sales", 0, "fact_reseller_sales")):
        src = _one(mc, f"""
            SELECT COUNT(*), COUNT(DISTINCT h.SalesOrderID), SUM(d.LineTotal), SUM(d.OrderQty)
            FROM Sales.SalesOrderDetail d JOIN Sales.SalesOrderHeader h ON h.SalesOrderID = d.SalesOrderID
            WHERE h.OnlineOrderFlag = {flag}""")
        hdr = _one(mc, f"SELECT SUM(TaxAmt), SUM(Freight), SUM(SubTotal) FROM Sales.SalesOrderHeader WHERE OnlineOrderFlag = {flag}")
        dst = _one(pc, f"""SELECT COUNT(*), COUNT(DISTINCT sales_order_number), SUM(sales_amount), SUM(order_quantity),
                                  SUM(tax_amount), SUM(freight), SUM(extended_amount - discount_amount)
                           FROM {table}""")
        pairs = [("líneas de pedido", src[0], dst[0]), ("pedidos distintos", src[1], dst[1]),
                 ("cantidad total", float(src[3]), float(dst[3])), ("ventas (SUM LineTotal vs SUM sales_amount)", float(src[2]), float(dst[2])),
                 ("ventas (SUM SubTotal vs SUM extended-discount)", float(hdr[2]), float(dst[6])),
                 ("impuesto (encabezados vs prorrateado)", float(hdr[0]), float(dst[4])),
                 ("flete (encabezados vs prorrateado)", float(hdr[1]), float(dst[5]))]
        for label, a, b in pairs:
            # importes: tolerancia de 0,50 por el redondeo a 4 decimales de cada línea; conteos: igualdad exacta
            tol = 0.5 if isinstance(a, float) else 0
            rows.append({"grupo": name, "control": label, "oltp": a, "datamart": b, "ok": abs(float(a) - float(b)) <= tol})

    # 3. integridad: llaves desconocidas y huérfanas
    for table, keys in (("fact_internet_sales", ["product_key", "customer_key", "promotion_key", "currency_key", "sales_territory_key"]),
                        ("fact_reseller_sales", ["product_key", "reseller_key", "employee_key", "promotion_key", "currency_key", "sales_territory_key"])):
        for k in keys:
            n = _one(pc, f"SELECT COUNT(*) FROM {table} WHERE {k} = -1")[0]
            rows.append({"grupo": table, "control": f"filas con {k} = -1 (desconocido)", "oltp": 0, "datamart": n, "ok": n == 0})
    n = _one(pc, "SELECT COUNT(*) FROM bridge_internet_sales_reason b WHERE NOT EXISTS (SELECT 1 FROM fact_internet_sales f WHERE f.sales_order_number = b.sales_order_number)")[0]
    rows.append({"grupo": "bridge_internet_sales_reason", "control": "motivos sin pedido en fact_internet_sales", "oltp": 0, "datamart": n, "ok": n == 0})

    # 4. comparación informativa con la bodega oficial migrada (adventureworks_dw)
    dw_rows = []
    try:
        dw = pg_connect(settings.pg_dw_db, autocommit=True); dc = dw.cursor()
        for ours, theirs in (("fact_internet_sales", "factinternetsales"), ("fact_reseller_sales", "factresellersales")):
            a = _one(dc, f"SELECT COUNT(*), SUM(salesamount), SUM(orderquantity) FROM {theirs}")
            b = _one(pc, f"SELECT COUNT(*), SUM(sales_amount), SUM(order_quantity) FROM {ours}")
            dw_rows.append((ours, theirs, a, b))
        dw.close()
    except Exception as exc:  # noqa: BLE001
        log.warning("no se pudo comparar con la DW oficial: %s", exc)

    ok_all = all(r["ok"] for r in rows) and all(str(c["esperado"]) != "0" or float(c["valor"]) == 0 for c in (checks or []))
    lines = [f"# Validación del ETL (corrida {run_id})", "",
             f"Fecha: {datetime.now():%Y-%m-%d %H:%M} · Resultado global: **{'OK' if ok_all else 'CON DIFERENCIAS'}**", "",
             "## 1. Filas cargadas por tabla", "", "| Tabla | Filas |", "|---|---:|"]
    lines += [f"| {t} | {n:,} |" for t, n in counts.items()]
    lines += ["", "## 2. Conciliación con la base operacional (SQL Server)", "",
              "| Grupo | Control | OLTP | Datamart | Estado |", "|---|---|---:|---:|:-:|"]
    for r in rows:
        fmt = (lambda v: f"{v:,.2f}" if isinstance(v, float) else f"{v:,}")
        lines.append(f"| {r['grupo']} | {r['control']} | {fmt(r['oltp'])} | {fmt(r['datamart'])} | {'OK' if r['ok'] else 'DIF'} |")
    if checks:
        lines += ["", "## 3. Controles de calidad de la transformación", "", "| Tabla | Control | Valor | Esperado |", "|---|---|---:|---:|"]
        lines += [f"| {c['tabla']} | {c['control']} | {c['valor']} | {c['esperado']} |" for c in checks]
    if dw_rows:
        lines += ["", "## 4. Comparación informativa con la bodega oficial AdventureWorksDW2025 (migrada a PostgreSQL)", "",
                  "La bodega oficial se generó con otro proceso y otra versión de los datos, por lo que no se espera igualdad exacta.", "",
                  "| Tabla del datamart | Tabla de la DW oficial | Filas DW | Filas datamart | Ventas DW | Ventas datamart | Unidades DW | Unidades datamart |",
                  "|---|---|---:|---:|---:|---:|---:|---:|"]
        for ours, theirs, a, b in dw_rows:
            lines.append(f"| {ours} | {theirs} | {a[0]:,} | {b[0]:,} | {float(a[1]):,.2f} | {float(b[1]):,.2f} | {int(a[2]):,} | {int(b[2]):,} |")
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    log.info("informe de validación -> %s (%s)", REPORT.relative_to(ROOT), "OK" if ok_all else "CON DIFERENCIAS")
    with pg.cursor() as cur:
        cur.execute("INSERT INTO etl_run_log (run_id, step, object_name, rows_affected, started_at, finished_at, status, message) "
                    "VALUES (%s, 'validate', 'datamart', %s, now(), now(), %s, %s)",
                    (run_id, sum(counts.values()), "OK" if ok_all else "DIFF", str(REPORT.relative_to(ROOT))))
    pg.close(); ms.close()
    return ok_all


# ----------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=["all", "extract", "transform", "load", "validate"])
    ap.add_argument("--no-recreate", action="store_true", help="truncar tablas en vez de recrear el esquema")
    ap.add_argument("--log", default=str(LOG_FILE))
    args = ap.parse_args(argv)

    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)-14s %(levelname)-7s %(message)s",
                        handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(args.log, mode="a", encoding="utf-8")])
    logging.getLogger("sqlalchemy").setLevel(logging.WARNING)
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    t0 = time.time()
    log.info("========== corrida %s: paso '%s' ==========", run_id, args.step)

    frames = checks = None
    if args.step in ("all", "extract"):
        t = time.time(); c = extract.run()
        log.info("EXTRACT terminado: %s filas de %d fuentes en %.1f s", f"{sum(c.values()):,}", len(c), time.time() - t)
    if args.step in ("all", "transform"):
        t = time.time(); frames, checks = transform.run()
        log.info("TRANSFORM terminado: %d tablas en %.1f s", len(frames), time.time() - t)
    if args.step in ("all", "load"):
        if frames is None:
            frames, checks = transform.load_transformed()
        t = time.time(); c = load.run(frames, run_id, recreate=not args.no_recreate)
        log.info("LOAD terminado: %s filas en %.1f s", f"{sum(c.values()):,}", time.time() - t)
    if args.step in ("all", "validate"):
        if checks is None:
            try:
                _, checks = transform.load_transformed()
            except FileNotFoundError:
                checks = None
        ok = validate(run_id, checks)
        log.info("VALIDATE terminado: %s", "OK" if ok else "con diferencias")
    log.info("corrida %s finalizada en %.1f s", run_id, time.time() - t0)


if __name__ == "__main__":
    main()

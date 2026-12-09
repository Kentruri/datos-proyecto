#!/usr/bin/env python
"""Extrae los metadatos de una base PostgreSQL (tablas, columnas, PK, FK, comentarios)
en el mismo formato JSON que extract_schema.py, para reutilizar make_diagrams.py y
make_data_dictionary.py con el datamart.

    python scripts/extract_pg_schema.py aw_datamart
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from etl.config import pg_connect  # noqa: E402

OUT_DIR = ROOT / "docs" / "metadata"


def extract(database: str, schema: str = "public") -> dict:
    conn = pg_connect(database, autocommit=True)
    cur = conn.cursor()
    cur.execute("""
        SELECT c.relname, obj_description(c.oid, 'pg_class'), c.reltuples::bigint
        FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = %s AND c.relkind = 'r' ORDER BY c.relname""", (schema,))
    tables = cur.fetchall()
    out_tables = []
    for name, desc, _ in tables:
        cur.execute(f'SELECT COUNT(*) FROM "{schema}"."{name}"')
        rows = cur.fetchone()[0]
        cur.execute("""
            SELECT a.attname, format_type(a.atttypid, a.atttypmod), NOT a.attnotnull, a.attidentity <> '',
                   col_description(a.attrelid, a.attnum)
            FROM pg_attribute a
            WHERE a.attrelid = %s::regclass AND a.attnum > 0 AND NOT a.attisdropped ORDER BY a.attnum""",
            (f'"{schema}"."{name}"',))
        cols = [{"name": c[0], "type": c[1], "system_type": c[1], "engine": "postgres", "max_length": None,
                 "precision": None, "scale": None, "nullable": c[2], "identity": c[3], "computed": None,
                 "default": None, "description": c[4]} for c in cur.fetchall()]
        cur.execute("""
            SELECT con.conname, con.contype, array_agg(a.attname ORDER BY k.ord),
                   confrel.relname, array_agg(af.attname ORDER BY k.ord)
            FROM pg_constraint con
            JOIN LATERAL unnest(con.conkey) WITH ORDINALITY k(attnum, ord) ON true
            JOIN pg_attribute a ON a.attrelid = con.conrelid AND a.attnum = k.attnum
            LEFT JOIN pg_class confrel ON confrel.oid = con.confrelid
            LEFT JOIN LATERAL unnest(con.confkey) WITH ORDINALITY kf(attnum, ord) ON kf.ord = k.ord
            LEFT JOIN pg_attribute af ON af.attrelid = con.confrelid AND af.attnum = kf.attnum
            WHERE con.conrelid = %s::regclass AND con.contype IN ('p', 'u', 'f')
            GROUP BY con.conname, con.contype, confrel.relname ORDER BY con.contype, con.conname""",
            (f'"{schema}"."{name}"',))
        pk, uqs, fks = None, [], []
        for cname, ctype, cols_, ref, refcols in cur.fetchall():
            if ctype == "p":
                pk = {"name": cname, "type": "PK", "columns": cols_}
            elif ctype == "u":
                uqs.append({"name": cname, "type": "UQ", "columns": cols_})
            else:
                fks.append({"name": cname, "columns": cols_, "ref_table": f"{schema}.{ref}", "ref_columns": refcols,
                            "on_delete": "NO_ACTION", "on_update": "NO_ACTION"})
        out_tables.append({"schema": schema, "name": name, "full_name": f"{schema}.{name}", "description": desc,
                           "row_count": rows, "index_count": 0, "columns": cols, "primary_key": pk,
                           "unique_constraints": uqs, "foreign_keys": fks, "check_constraints": []})
    refd = defaultdict(set)
    for t in out_tables:
        for f in t["foreign_keys"]:
            refd[f["ref_table"]].add(t["full_name"])
    for t in out_tables:
        t["referenced_by"] = sorted(refd[t["full_name"]])
    cur.execute("SELECT version()")
    ver = cur.fetchone()[0]
    conn.close()
    return {"database": database, "extracted_at": datetime.now().isoformat(timespec="seconds"),
            "info": {"name": database, "engine": ver.split(",")[0]},
            "schemas": [{"name": schema, "description": None}], "tables": out_tables, "objects": [], "user_types": [],
            "summary": {"schemas": 1, "tables": len(out_tables), "columns": sum(len(t["columns"]) for t in out_tables),
                        "foreign_keys": sum(len(t["foreign_keys"]) for t in out_tables),
                        "rows": sum(t["row_count"] for t in out_tables), "views": 0, "procedures": 0, "functions": 0,
                        "triggers": 0, "user_types": 0}}


if __name__ == "__main__":
    db = sys.argv[1] if len(sys.argv) > 1 else "aw_datamart"
    meta = extract(db)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / f"{db}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    s = meta["summary"]
    print(f"{db}: {s['tables']} tablas, {s['columns']} columnas, {s['foreign_keys']} FKs, {s['rows']:,} filas")

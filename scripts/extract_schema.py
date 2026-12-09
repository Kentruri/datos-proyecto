#!/usr/bin/env python
"""Extrae los metadatos de una base de datos SQL Server (esquemas, tablas,
columnas, llaves primarias/foráneas, restricciones, descripciones MS_Description,
vistas, procedimientos, funciones, triggers y tipos definidos por el usuario)
y los guarda como JSON en docs/metadata/<db>.json.

Uso:
    python scripts/extract_schema.py AdventureWorks2025
    python scripts/extract_schema.py AdventureWorksDW2025
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from etl.config import mssql_connect  # noqa: E402

OUT_DIR = ROOT / "docs" / "metadata"


def q(cur, sql):
    cur.execute(sql)
    return cur.fetchall()


def extract(database: str) -> dict:
    conn = mssql_connect(database, as_dict=True)
    cur = conn.cursor()

    schemas = q(cur, """
        SELECT s.schema_id, s.name, CAST(ep.value AS nvarchar(max)) AS description
        FROM sys.schemas s
        LEFT JOIN sys.extended_properties ep
               ON ep.class = 3 AND ep.major_id = s.schema_id AND ep.name = 'MS_Description'
        WHERE s.schema_id BETWEEN 5 AND 16383 OR s.name = 'dbo'
        ORDER BY s.name""")

    tables = q(cur, """
        SELECT t.object_id, s.name AS [schema], t.name,
               CAST(ep.value AS nvarchar(max)) AS description,
               (SELECT SUM(p.rows) FROM sys.partitions p
                 WHERE p.object_id = t.object_id AND p.index_id IN (0,1)) AS row_count,
               (SELECT COUNT(*) FROM sys.indexes i
                 WHERE i.object_id = t.object_id AND i.type > 0) AS index_count
        FROM sys.tables t
        JOIN sys.schemas s ON s.schema_id = t.schema_id
        LEFT JOIN sys.extended_properties ep
               ON ep.class = 1 AND ep.major_id = t.object_id AND ep.minor_id = 0
              AND ep.name = 'MS_Description'
        WHERE t.is_ms_shipped = 0
        ORDER BY s.name, t.name""")

    columns = q(cur, """
        SELECT c.object_id, c.column_id, c.name,
               ut.name AS user_type, COALESCE(st.name, ut.name) AS system_type,
               c.max_length, c.precision, c.scale, c.is_nullable, c.is_identity,
               c.is_computed, cc.definition AS computed_definition,
               dc.definition AS default_definition,
               CAST(ep.value AS nvarchar(max)) AS description
        FROM sys.columns c
        JOIN sys.tables t ON t.object_id = c.object_id
        JOIN sys.types ut ON ut.user_type_id = c.user_type_id
        LEFT JOIN sys.types st ON st.user_type_id = c.system_type_id   -- los tipos CLR (hierarchyid, geography) no tienen fila por system_type_id
        LEFT JOIN sys.computed_columns cc ON cc.object_id = c.object_id AND cc.column_id = c.column_id
        LEFT JOIN sys.default_constraints dc ON dc.object_id = c.default_object_id
        LEFT JOIN sys.extended_properties ep
               ON ep.class = 1 AND ep.major_id = c.object_id AND ep.minor_id = c.column_id
              AND ep.name = 'MS_Description'
        ORDER BY c.object_id, c.column_id""")

    keys = q(cur, """
        SELECT kc.parent_object_id AS object_id, kc.name, kc.type, ic.key_ordinal,
               c.name AS column_name
        FROM sys.key_constraints kc
        JOIN sys.index_columns ic ON ic.object_id = kc.parent_object_id
                                 AND ic.index_id = kc.unique_index_id AND ic.key_ordinal > 0
        JOIN sys.columns c ON c.object_id = ic.object_id AND c.column_id = ic.column_id
        ORDER BY kc.parent_object_id, kc.name, ic.key_ordinal""")

    fks = q(cur, """
        SELECT fk.name, fk.parent_object_id, fk.referenced_object_id,
               fkc.constraint_column_id, pc.name AS parent_column, rc.name AS referenced_column,
               fk.delete_referential_action_desc AS on_delete,
               fk.update_referential_action_desc AS on_update
        FROM sys.foreign_keys fk
        JOIN sys.foreign_key_columns fkc ON fkc.constraint_object_id = fk.object_id
        JOIN sys.columns pc ON pc.object_id = fkc.parent_object_id AND pc.column_id = fkc.parent_column_id
        JOIN sys.columns rc ON rc.object_id = fkc.referenced_object_id AND rc.column_id = fkc.referenced_column_id
        ORDER BY fk.name, fkc.constraint_column_id""")

    checks = q(cur, """
        SELECT parent_object_id AS object_id, name, definition
        FROM sys.check_constraints ORDER BY parent_object_id, name""")

    objects = q(cur, """
        SELECT s.name AS [schema], o.name, o.type_desc,
               CAST(ep.value AS nvarchar(max)) AS description
        FROM sys.objects o
        JOIN sys.schemas s ON s.schema_id = o.schema_id
        LEFT JOIN sys.extended_properties ep
               ON ep.class = 1 AND ep.major_id = o.object_id AND ep.minor_id = 0
              AND ep.name = 'MS_Description'
        WHERE o.is_ms_shipped = 0
          AND o.type IN ('V','P','FN','IF','TF','TR')
        ORDER BY o.type_desc, s.name, o.name""")

    udts = q(cur, """
        SELECT t.name, st.name AS base_type, t.max_length, t.precision, t.scale, t.is_nullable,
               CAST(ep.value AS nvarchar(max)) AS description
        FROM sys.types t
        JOIN sys.types st ON st.user_type_id = t.system_type_id
        LEFT JOIN sys.extended_properties ep
               ON ep.class = 6 AND ep.major_id = t.user_type_id AND ep.name = 'MS_Description'
        WHERE t.is_user_defined = 1 ORDER BY t.name""")

    dbinfo = q(cur, """
        SELECT DB_NAME() AS name, compatibility_level, collation_name,
               (SELECT SUM(size) * 8 / 1024 FROM sys.database_files) AS size_mb
        FROM sys.databases WHERE name = DB_NAME()""")[0]
    conn.close()

    # ---- ensamblar ---------------------------------------------------------
    id2name = {t["object_id"]: f'{t["schema"]}.{t["name"]}' for t in tables}
    cols_by_t, keys_by_t, checks_by_t = defaultdict(list), defaultdict(dict), defaultdict(list)
    fks_by_t, fks_in = defaultdict(dict), defaultdict(list)

    for c in columns:
        cols_by_t[c["object_id"]].append({
            "name": c["name"], "type": c["user_type"],
            "system_type": c["system_type"], "max_length": c["max_length"],
            "precision": c["precision"], "scale": c["scale"],
            "nullable": bool(c["is_nullable"]), "identity": bool(c["is_identity"]),
            "computed": c["computed_definition"], "default": c["default_definition"],
            "description": c["description"],
        })
    for k in keys:
        e = keys_by_t[k["object_id"]].setdefault(k["name"], {"name": k["name"], "type": k["type"].strip(), "columns": []})
        e["columns"].append(k["column_name"])
    for ch in checks:
        checks_by_t[ch["object_id"]].append({"name": ch["name"], "definition": ch["definition"]})
    for f in fks:
        e = fks_by_t[f["parent_object_id"]].setdefault(f["name"], {
            "name": f["name"], "columns": [], "ref_table": id2name.get(f["referenced_object_id"]),
            "ref_columns": [], "on_delete": f["on_delete"], "on_update": f["on_update"]})
        e["columns"].append(f["parent_column"]); e["ref_columns"].append(f["referenced_column"])

    out_tables = []
    for t in tables:
        oid = t["object_id"]
        pk = next((k for k in keys_by_t[oid].values() if k["type"] == "PK"), None)
        uqs = [k for k in keys_by_t[oid].values() if k["type"] == "UQ"]
        fk_list = list(fks_by_t[oid].values())
        for f in fk_list:
            fks_in[f["ref_table"]].append(id2name[oid])
        out_tables.append({
            "schema": t["schema"], "name": t["name"], "full_name": id2name[oid],
            "description": t["description"], "row_count": int(t["row_count"] or 0),
            "index_count": t["index_count"], "columns": cols_by_t[oid],
            "primary_key": pk, "unique_constraints": uqs, "foreign_keys": fk_list,
            "check_constraints": checks_by_t[oid],
        })
    for t in out_tables:
        t["referenced_by"] = sorted(set(fks_in[t["full_name"]]))

    return {
        "database": database, "extracted_at": datetime.now().isoformat(timespec="seconds"),
        "info": dbinfo,
        "schemas": [s for s in schemas if any(t["schema"] == s["name"] for t in out_tables)],
        "tables": out_tables,
        "objects": objects, "user_types": udts,
        "summary": {
            "schemas": len({t["schema"] for t in out_tables}),
            "tables": len(out_tables),
            "columns": sum(len(t["columns"]) for t in out_tables),
            "foreign_keys": sum(len(t["foreign_keys"]) for t in out_tables),
            "rows": sum(t["row_count"] for t in out_tables),
            "views": sum(o["type_desc"] == "VIEW" for o in objects),
            "procedures": sum(o["type_desc"] == "SQL_STORED_PROCEDURE" for o in objects),
            "functions": sum("FUNCTION" in o["type_desc"] for o in objects),
            "triggers": sum(o["type_desc"] == "SQL_TRIGGER" for o in objects),
            "user_types": len(udts),
        },
    }


def main():
    dbs = sys.argv[1:] or ["AdventureWorks2025", "AdventureWorksDW2025"]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for db in dbs:
        meta = extract(db)
        path = OUT_DIR / f"{db}.json"
        path.write_text(json.dumps(meta, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
        s = meta["summary"]
        print(f"{db}: {s['schemas']} esquemas, {s['tables']} tablas, {s['columns']} columnas, "
              f"{s['foreign_keys']} FKs, {s['rows']:,} filas, {s['views']} vistas, "
              f"{s['procedures']} procs, {s['functions']} funciones, {s['triggers']} triggers -> {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

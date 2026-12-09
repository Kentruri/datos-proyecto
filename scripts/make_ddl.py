#!/usr/bin/env python
"""Escribe el script de estructura (CREATE TABLE + PK + FK + CHECK) de una base SQL Server a partir
de su catálogo, como lo haría "Generar scripts" de SQL Server Management Studio.
Es el equivalente a ver todas las migraciones de Laravel juntas en un solo archivo.

    python scripts/make_ddl.py AdventureWorks2025   -> sql/AdventureWorks2025_estructura.sql
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from make_diagrams import fmt_type  # noqa: E402

db = sys.argv[1] if len(sys.argv) > 1 else "AdventureWorks2025"
meta = json.loads((ROOT / "docs" / "metadata" / f"{db}.json").read_text())
out = [f"-- Estructura de {db} leída del catálogo de SQL Server (sys.tables, sys.columns, sys.key_constraints,",
       "-- sys.foreign_keys, sys.check_constraints). Equivale a las migraciones que crearon la base.", ""]
schemas = sorted({t["schema"] for t in meta["tables"]} - {"dbo"})
out += [f"CREATE SCHEMA [{s}];" for s in schemas] + [""]

for t in meta["tables"]:
    cols = []
    for c in t["columns"]:
        if c.get("computed"):
            cols.append(f"    [{c['name']}] AS {c['computed']}")
            continue
        line = f"    [{c['name']}] {c['type'] if c['type'] != c['system_type'] else fmt_type(c)}"
        if c.get("identity"):
            line += " IDENTITY(1,1)"
        line += " NULL" if c["nullable"] else " NOT NULL"
        if c.get("default"):
            line += f" DEFAULT {c['default']}"
        cols.append(line)
    pk = t.get("primary_key")
    if pk:
        cols.append(f"    CONSTRAINT [{pk['name']}] PRIMARY KEY ({', '.join('[' + c + ']' for c in pk['columns'])})")
    out.append(f"-- {t['description'] or ''}".rstrip())
    out.append(f"CREATE TABLE [{t['schema']}].[{t['name']}] (\n" + ",\n".join(cols) + "\n);")
    for ch in t.get("check_constraints", []):
        out.append(f"ALTER TABLE [{t['schema']}].[{t['name']}] ADD CONSTRAINT [{ch['name']}] CHECK {ch['definition']};")
    out.append("")

out.append("-- ===================== Relaciones (llaves foráneas) =====================")
for t in meta["tables"]:
    for f in t["foreign_keys"]:
        rs, rt = f["ref_table"].split(".", 1)
        cascade = " ON DELETE CASCADE" if f.get("on_delete") == "CASCADE" else ""
        out.append(f"ALTER TABLE [{t['schema']}].[{t['name']}] ADD CONSTRAINT [{f['name']}]\n"
                   f"    FOREIGN KEY ({', '.join('[' + c + ']' for c in f['columns'])}) "
                   f"REFERENCES [{rs}].[{rt}] ({', '.join('[' + c + ']' for c in f['ref_columns'])}){cascade};")
path = ROOT / "sql" / f"{db}_estructura.sql"
path.write_text("\n".join(out) + "\n", encoding="utf-8")
print(f"{path.relative_to(ROOT)}: {len(meta['tables'])} CREATE TABLE, "
      f"{sum(len(t['foreign_keys']) for t in meta['tables'])} FOREIGN KEY, {sum(len(t['check_constraints']) for t in meta['tables'])} CHECK")

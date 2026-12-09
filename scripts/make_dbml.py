#!/usr/bin/env python
"""Genera el modelo en DBML (para dbdiagram.io, ChartDB y otras herramientas) a partir
de los metadatos JSON extraídos con extract_schema.py.

    python scripts/make_dbml.py AdventureWorks2025      -> docs/dbml/AdventureWorks2025.dbml
    python scripts/make_dbml.py AdventureWorksDW2025
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from make_diagrams import SCHEMA_COLORS, classify, fmt_type  # noqa: E402

DBO_ES = {"AWBuildVersion": "Versión de la base de datos de ejemplo",
          "DatabaseLog": "Bitácora de cambios de estructura (DDL)",
          "ErrorLog": "Errores capturados por los procedimientos almacenados"}


def spanish_purposes() -> dict[str, str]:
    """Descripciones en español de cada tabla, tomadas de las tablas del documento de la tarea 1."""
    out = dict(DBO_ES)
    doc = ROOT / "docs" / "01_modelo_relacional_oltp.md"
    if doc.exists():
        for line in doc.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^\|\s*([A-Za-z]+)\s*\|\s*[\d.]+\s*\|\s*(.+?)\s*\|$", line)
            if m:
                out[m.group(1)] = m.group(2)
    return out


def q(name: str) -> str:
    return '"' + name.replace('"', '') + '"'


def note(text: str | None) -> str:
    text = (text or "").replace("\\", "\\\\").replace("'", "\\'").replace("\n", " ").strip()
    return f"'{text}'"


def main():
    db = sys.argv[1] if len(sys.argv) > 1 else "AdventureWorks2025"
    meta = json.loads((ROOT / "docs" / "metadata" / f"{db}.json").read_text())
    es = spanish_purposes() if db == "AdventureWorks2025" else {}
    s = meta["summary"]
    out = [f"// {db}: {s['tables']} tablas, {s['columns']} columnas, {s['foreign_keys']} llaves foráneas.",
           "// Generado desde el catálogo de SQL Server con scripts/make_dbml.py. Pegar en https://dbdiagram.io/d", "",
           f"Project {db} {{", "  database_type: 'SQL Server'",
           f"  Note: {note('Modelo ' + ('relacional de la base operacional (OLTP)' if db == 'AdventureWorks2025' else 'dimensional de la bodega de datos') + ' de Adventure Works Cycles.')}",
           "}", ""]
    groups: dict[str, list[str]] = {}
    for t in meta["tables"]:
        group = t["schema"] if db == "AdventureWorks2025" else {"fact": "Hechos", "dim": "Dimensiones"}.get(classify(t), "Otras")
        groups.setdefault(group, []).append(t["full_name"])
        color = SCHEMA_COLORS.get(t["schema"] if db == "AdventureWorks2025" else classify(t), SCHEMA_COLORS["other"])[0]
        pk = (t.get("primary_key") or {}).get("columns", [])
        desc = es.get(t["name"]) or t.get("description") or ""
        if desc and t.get("description") and es.get(t["name"]):
            desc = f"{es[t['name']]}. {t['description']}"
        out.append(f"Table {t['schema']}.{q(t['name'])} [headercolor: {color}] {{")
        for c in t["columns"]:
            attrs = []
            if len(pk) == 1 and c["name"] in pk:
                attrs.append("pk")
            if c.get("identity"):
                attrs.append("increment")
            if not c["nullable"]:
                attrs.append("not null")
            if c.get("description"):
                attrs.append(f"note: {note(c['description'])}")
            typ = fmt_type(c).replace(" ", "")
            out.append(f"  {q(c['name'])} {q(typ) if not re.fullmatch(r'[A-Za-z0-9_(),]+', typ) else typ}" + (f" [{', '.join(attrs)}]" if attrs else ""))
        if len(pk) > 1:
            out += ["", "  indexes {", f"    ({', '.join(q(c) for c in pk)}) [pk]", "  }"]
        if desc:
            rows = f" ({t['row_count']:,} filas)"
            out.append(f"  Note: {note(desc + rows)}")
        out += ["}", ""]
    for t in meta["tables"]:
        for f in t["foreign_keys"]:
            ref = f["ref_table"].split(".", 1)
            child = f"{t['schema']}.{q(t['name'])}"
            parent = f"{ref[0]}.{q(ref[1])}"
            cols = f["columns"][0] if len(f["columns"]) == 1 else None
            lhs = f"{child}.{q(cols)}" if cols else f"{child}.({', '.join(q(c) for c in f['columns'])})"
            rhs = f"{parent}.{q(f['ref_columns'][0])}" if cols else f"{parent}.({', '.join(q(c) for c in f['ref_columns'])})"
            extra = " [delete: cascade]" if f.get("on_delete") == "CASCADE" else ""
            out.append(f"Ref {q(f['name'])}: {lhs} > {rhs}{extra}")
    out.append("")
    for g, names in groups.items():
        out.append(f"TableGroup {q(g)} {{")
        out += [f"  {n.split('.', 1)[0]}.{q(n.split('.', 1)[1])}" for n in names]
        out += ["}", ""]
    path = ROOT / "docs" / "dbml" / f"{db}.dbml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out), encoding="utf-8")
    print(f"{path.relative_to(ROOT)}: {len(meta['tables'])} tablas, {sum(len(t['foreign_keys']) for t in meta['tables'])} relaciones, {len(groups)} grupos")


if __name__ == "__main__":
    main()

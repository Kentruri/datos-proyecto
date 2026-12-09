#!/usr/bin/env python
"""Genera el diccionario de datos (Markdown) a partir de los metadatos JSON.

    python scripts/make_data_dictionary.py AdventureWorks2025   -> docs/anexos/diccionario_AdventureWorks2025.md
    python scripts/make_data_dictionary.py AdventureWorksDW2025
    python scripts/make_data_dictionary.py aw_datamart
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from make_diagrams import fmt_type  # noqa: E402

META = ROOT / "docs" / "metadata"
OUT = ROOT / "docs" / "anexos"


def md_escape(s) -> str:
    return "" if s is None else str(s).replace("|", "\\|").replace("\n", " ").strip()


def table_section(t: dict) -> str:
    pk_cols = set((t.get("primary_key") or {}).get("columns", []))
    fk_map = {}
    for f in t["foreign_keys"]:
        for c, rc in zip(f["columns"], f["ref_columns"]):
            fk_map[c] = f"{f['ref_table']}.{rc}"
    lines = [f"### {t['full_name']}", ""]
    if t.get("description"):
        lines += [md_escape(t["description"]), ""]
    lines += [f"*Filas: {t['row_count']:,} · Columnas: {len(t['columns'])} · "
              f"Llave primaria: {', '.join(pk_cols) if pk_cols else '(ninguna)'} · "
              f"FKs salientes: {len(t['foreign_keys'])} · Referenciada por: {len(t.get('referenced_by', []))}*", ""]
    lines += ["| Columna | Tipo | Nulo | Llave | Descripción |", "|---|---|:-:|---|---|"]
    for c in t["columns"]:
        key = []
        if c["name"] in pk_cols:
            key.append("PK")
        if c["name"] in fk_map:
            key.append(f"FK → {fk_map[c['name']]}")
        extra = []
        if c.get("identity"):
            extra.append("identity")
        if c.get("computed"):
            extra.append("calculada")
        desc = md_escape(c.get("description"))
        if extra:
            desc = f"({', '.join(extra)}) {desc}".strip()
        lines.append(f"| {c['name']} | {fmt_type(c)} | {'sí' if c['nullable'] else 'no'} | {', '.join(key)} | {desc} |")
    if t.get("check_constraints"):
        lines += ["", "Restricciones CHECK: " + "; ".join(f"`{md_escape(ch['definition'])}`" for ch in t["check_constraints"])]
    if t.get("referenced_by"):
        lines += ["", "Referenciada por: " + ", ".join(t["referenced_by"])]
    return "\n".join(lines) + "\n"


def main():
    db = sys.argv[1] if len(sys.argv) > 1 else "AdventureWorks2025"
    meta = json.loads((META / f"{db}.json").read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    s = meta["summary"]
    out = [f"# Diccionario de datos: {db}", "",
           f"Extraído el {meta['extracted_at']} · {s['schemas']} esquemas · {s['tables']} tablas · "
           f"{s['columns']} columnas · {s['foreign_keys']} llaves foráneas · {s['rows']:,} filas", ""]
    for sch in meta["schemas"]:
        tables = [t for t in meta["tables"] if t["schema"] == sch["name"]]
        if not tables:
            continue
        out += [f"## Esquema {sch['name']}", ""]
        if sch.get("description"):
            out += [md_escape(sch["description"]), ""]
        out += ["| Tabla | Filas | Columnas | Descripción |", "|---|---:|---:|---|"]
        for t in tables:
            out.append(f"| {t['name']} | {t['row_count']:,} | {len(t['columns'])} | {md_escape(t['description'])} |")
        out.append("")
        for t in tables:
            out.append(table_section(t))
    if meta.get("objects"):
        out += ["## Otros objetos (vistas, procedimientos, funciones, triggers)", "",
                "| Tipo | Objeto | Descripción |", "|---|---|---|"]
        for o in meta["objects"]:
            out.append(f"| {o['type_desc']} | {o['schema']}.{o['name']} | {md_escape(o.get('description'))} |")
        out.append("")
    if meta.get("user_types"):
        out += ["## Tipos definidos por el usuario", "", "| Tipo | Tipo base | Longitud |", "|---|---|---:|"]
        for u in meta["user_types"]:
            out.append(f"| {u['name']} | {u['base_type']} | {u['max_length']} |")
        out.append("")
    path = OUT / f"diccionario_{db}.md"
    path.write_text("\n".join(out), encoding="utf-8")
    print(f"{path.relative_to(ROOT)} ({len(out)} líneas)")


if __name__ == "__main__":
    main()

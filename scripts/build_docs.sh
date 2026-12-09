#!/usr/bin/env bash
# Convierte los documentos Markdown de docs/ a PDF (pandoc + xelatex), anexando los diccionarios
# e informes generados automáticamente. Salida: docs/pdf/*.pdf
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p docs/pdf
TMP=$(mktemp -d)

annex() {  # $1 = título del anexo, $2 = archivo markdown; degrada los encabezados un nivel
  { echo; echo "## $1"; echo; sed -E -e 's/^(#+) /#\1 /' -e 's/→/->/g' "$2"; } 
}

build() {  # $1 = documento base (sin .md), resto = pares "título|archivo" de anexos
  local doc="$1"; shift
  local src="docs/$doc.md" out="$TMP/$doc.md"
  cp "$src" "$out"
  for pair in "$@"; do annex "${pair%%|*}" "${pair#*|}" >> "$out"; done
  .venv/bin/python scripts/fit_tables.py "$out" "$out.fit.md" && mv "$out.fit.md" "$out"   # anchos de columna proporcionales
  sed -i '' -E 's#(\.\./diagrams/[A-Za-z0-9_]+)\.png\)#\1.pdf)#g' "$out"                     # diagramas en vectorial dentro del PDF
  pandoc "$out" -o "docs/pdf/$doc.pdf" --pdf-engine=xelatex --resource-path=docs:docs/anexos:. -H docs/_latex_header.tex \
    --toc --toc-depth=2 -V geometry:margin=2.2cm -V mainfont="Helvetica Neue" -V monofont="Menlo" \
    -V fontsize=10pt -V colorlinks=true -V linkcolor=blue -V urlcolor=blue --number-sections=false \
    2>&1 | grep -v "Missing character" || true
  echo "  -> docs/pdf/$doc.pdf ($(du -h "docs/pdf/$doc.pdf" | cut -f1))"
}

# uso: ./scripts/build_docs.sh [01 02 03 04 05]   (sin argumentos construye los cinco)
WANT="${*:-01 02 03 04 05}"
want() { [[ " $WANT " == *" $1 "* ]]; }

want 01 && build 01_modelo_relacional_oltp   # versión concisa: el diccionario se entrega como archivo aparte
want 02 && build 02_modelo_dimensional_dw    "Anexo A. Diccionario de datos de AdventureWorksDW2025|docs/anexos/diccionario_AdventureWorksDW2025.md"
want 03 && build 03_migracion_sqlserver_postgres "Anexo A. Informe de validación de la migración|docs/anexos/validacion_migracion.md"
want 04 && build 04_etl_datamarts            "Anexo A. Diccionario de datos del datamart|docs/anexos/diccionario_aw_datamart.md" \
                                             "Anexo B. Informe de validación del ETL|docs/anexos/etl_validacion.md"
want 05 && build 05_visualizacion
rm -rf "$TMP"
echo "listo"

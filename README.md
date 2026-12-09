# Proyecto Adventure Works: de la base operacional a los datamarts de ventas

Proyecto del curso **Introducción a Ciencia de Datos** (Universidad del Valle, 2026). Trabaja con las bases de datos de
ejemplo de Microsoft **AdventureWorks2025** (OLTP) y **AdventureWorksDW2025** (bodega de datos) para cubrir cinco tareas:

| # | Tarea | Entregables | Documento |
|---|---|---|---|
| 1 | Modelo relacional de la base operacional y descripción detallada | `diagrams/oltp_*.{png,svg,pdf}`, `docs/anexos/diccionario_AdventureWorks2025.md` | `docs/01_modelo_relacional_oltp.md` |
| 2 | Modelo dimensional de la bodega: procesos de negocio, datamarts y dimensiones | `diagrams/dw_*.{png,svg,pdf}`, `docs/anexos/diccionario_AdventureWorksDW2025.md` | `docs/02_modelo_dimensional_dw.md` |
| 3 | Investigación y migración de la bodega de SQL Server a PostgreSQL con pgloader | `sql/pgloader_preparar_copia.sql`, `sql/pgloader_adventureworks_dw.load`, `sql/dw_postgres_views_functions.sql`, `docs/anexos/pgloader_resumen.txt` | `docs/03_migracion_sqlserver_postgres.md` |
| 4 | Herramienta ETL que construye los datamarts Internet Sales y Reseller Sales desde la OLTP | paquete `etl/`, `sql/datamart_schema.sql`, `diagrams/dm_*.png`, `docs/anexos/etl_validacion.md` | `docs/04_etl_datamarts.md` |
| 5 | Módulo de visualización (reportes de ambos datamarts) | `dashboard/app.py` (Streamlit + Plotly), `docs/img/dashboard_*.png` | `docs/05_visualizacion.md` |

Los PDF de los cinco documentos (con sus anexos) se generan en `docs/pdf/` con `make docs`.

## Arquitectura

```
AdventureWorks2025.bak ─┐  restore   ┌─────────────────────────┐   extract_schema.py    docs/metadata/*.json ─▶ make_diagrams.py ─▶ diagrams/
AdventureWorksDW2025.bak┴───────────▶│ SQL Server 2025 (Docker) │──────────────────────▶ make_data_dictionary.py ─▶ docs/anexos/
                                     │  OLTP + DW               │
                                     └───────────┬──────────────┘
                     migrate_dw_to_postgres.py   │            etl/ (extract → transform → load → validate)
                          (tarea 3)              ▼                    (tarea 4)
                     ┌──────────────────────┐          ┌──────────────────────┐        ┌──────────────────────┐
                     │ PostgreSQL           │          │ PostgreSQL           │  ◀──── │ dashboard/app.py     │
                     │ adventureworks_dw    │          │ aw_datamart (estrella)│        │ Streamlit (tarea 5)  │
                     └──────────────────────┘          └──────────────────────┘        └──────────────────────┘
```

## Requisitos

- macOS o Linux con **Docker** (SQL Server 2025 corre en un contenedor; en Apple Silicon activar *Use Rosetta for x86_64/amd64 emulation* en Docker Desktop).
- **PostgreSQL 16** local (por ejemplo `brew install postgresql@16 && brew services start postgresql@16`).
- **Python 3.11** y **Graphviz** (`brew install graphviz`) para los diagramas; **pandoc** y una distribución LaTeX (xelatex) o LibreOffice para los PDF.
- Los respaldos `AdventureWorks2025.bak` y `AdventureWorksDW2025.bak` en la raíz del proyecto
  (descarga: https://learn.microsoft.com/en-us/sql/samples/adventureworks-install-configure).

## Puesta en marcha paso a paso

```bash
# 0. entorno de Python y configuración
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
cp .env.example .env            # ajustar credenciales si hace falta

# 1. SQL Server en Docker y restauración de los dos respaldos
docker compose up -d
./scripts/restore_databases.sh

# 2. metadatos, diagramas y diccionarios (tareas 1 y 2)
python scripts/extract_schema.py            # docs/metadata/AdventureWorks2025.json y AdventureWorksDW2025.json
python scripts/make_diagrams.py oltp        # diagrams/oltp_*
python scripts/make_diagrams.py dw          # diagrams/dw_*
python scripts/make_data_dictionary.py AdventureWorks2025
python scripts/make_data_dictionary.py AdventureWorksDW2025

# 3. migración de la bodega a PostgreSQL con pgloader (tarea 3)
docker cp sql/pgloader_preparar_copia.sql aw-sqlserver:/tmp/   # copia de la bodega con money -> decimal(19,4)
docker exec aw-sqlserver /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P 'AdventureWorks2025!' -C -i /tmp/pgloader_preparar_copia.sql
createdb adventureworks_dw && createdb aw_datamart
docker run --rm --platform linux/amd64 -v "$PWD/sql:/sql" ghcr.io/dimitri/pgloader:latest \
    pgloader /sql/pgloader_adventureworks_dw.load              # tablas, datos, índices, llaves y secuencias
psql -d adventureworks_dw -f sql/dw_postgres_views_functions.sql  # vistas y funciones traducidas a mano

# 4. ETL de los datamarts (tarea 4)
python -m etl.run_etl all                    # extract → transform → load → validate
python scripts/extract_pg_schema.py aw_datamart && python scripts/make_diagrams.py dm
python scripts/make_data_dictionary.py aw_datamart

# 5. módulo de visualización (tarea 5)
streamlit run dashboard/app.py               # http://localhost:8501
python dashboard/test_app.py                 # prueba headless de las seis vistas

# documentos en PDF
./scripts/build_docs.sh
```

El `Makefile` encadena estos pasos (`make setup`, `make restore`, `make metadata`, `make migrate`, `make etl`, `make dashboard`, `make test`, `make docs`, `make all`).

## Estructura del repositorio

```
.
├── AdventureWorks2025.bak, AdventureWorksDW2025.bak   respaldos originales (no versionados)
├── docker-compose.yml         SQL Server 2025 Developer (amd64) con los .bak montados
├── .env.example               conexiones a SQL Server y PostgreSQL
├── requirements.txt           pandas, pyarrow, SQLAlchemy, psycopg, pymssql, streamlit, plotly, graphviz, python-dotenv
├── scripts/
│   ├── restore_databases.sh          restaura los .bak dentro del contenedor (sqlcmd)
│   ├── extract_schema.py             catálogo SQL Server → JSON (tablas, columnas, PK/FK, descripciones, vistas, procs...)
│   ├── extract_pg_schema.py          catálogo PostgreSQL → JSON (mismo formato)
│   ├── make_diagrams.py              JSON → diagramas Graphviz (vista general, por esquema, estrella, completo)
│   ├── make_data_dictionary.py       JSON → diccionario de datos en Markdown
│   ├── migrate_dw_to_postgres.py     alternativa en Python a pgloader (no se usó en la entrega final)
│   └── build_docs.sh                 Markdown + anexos → PDF
├── etl/                       herramienta ETL (config, extract, transform, load, run_etl)
├── sql/                       DDL del datamart, DDL generado de la migración, vistas originales y traducidas
├── dashboard/                 app.py (Streamlit), smoke_test.py, test_app.py, screenshots.py
├── diagrams/                  diagramas generados (.dot, .svg, .pdf, .png)
├── data/                      staging/ (Parquet crudo) y transformed/ (Parquet listo para cargar); generado por el ETL
└── docs/                      documentos de las cinco tareas, metadata/, anexos/, img/ y pdf/
```

## Resultados principales

- OLTP: 6 esquemas, 71 tablas, 486 columnas, 90 llaves foráneas, 760.167 filas. DW: 31 tablas (16 dimensiones, 10 hechos), 1.047.563 filas.
- Migración de la DW a PostgreSQL con pgloader: 30 tablas y 1.047.554 filas en 8,5 s, sin errores, conteos y sumas idénticos, 5 vistas y 3 funciones traducidas a mano.
- ETL: 12 tablas (9 dimensiones, 2 hechos, 1 puente), 170.656 filas en menos de 10 s; `fact_internet_sales` coincide exactamente con `FactInternetSales` de Microsoft (60.398 filas, 29.358.677,22 USD).
- Dashboard: seis vistas con filtros, 40+ gráficos con tabla y descarga CSV, generador de reportes y consultas SQL.

## Sustentación

- `sustentacion/AdventureWorks_sustentacion.pptx` y `.pdf`: las 12 diapositivas con notas del presentador (la versión que se presenta está en Google Slides).
- `sustentacion/powerbi_corregido/index.html`: réplica del resumen ejecutivo de Power BI con las cifras correctas y un botón para comparar con el error de convertir con `Sales.CurrencyRate.AverageRate`. Las ventas ya están en dólares: no se multiplican por ninguna tasa.
- Cifras de control: ventas totales 109.846.381 USD (internet 29.358.677, revendedores 80.487.704), margen bruto 11,4 %, 31.465 pedidos, 274.914 unidades.

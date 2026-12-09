# Atajos del proyecto. Requiere Docker, PostgreSQL 16 local, Python 3.11, Graphviz, pandoc.
-include .env
PY=.venv/bin/python
SHELL:=/bin/bash

.PHONY: setup sqlserver restore metadata migrate etl etl-limpio powerbi datamart-diagrams dashboard test docs all

setup:                     ## entorno virtual y dependencias
	python3 -m venv .venv && $(PY) -m pip install -q -r requirements.txt
	@[ -f .env ] || cp .env.example .env

sqlserver:                 ## SQL Server 2025 en Docker
	docker compose up -d

restore: sqlserver         ## restaurar AdventureWorks2025 y AdventureWorksDW2025
	./scripts/restore_databases.sh

metadata:                  ## tareas 1 y 2: metadatos, diagramas y diccionarios
	$(PY) scripts/extract_schema.py
	$(PY) scripts/make_diagrams.py oltp && $(PY) scripts/make_diagrams.py dw
	$(PY) scripts/make_data_dictionary.py AdventureWorks2025 && $(PY) scripts/make_data_dictionary.py AdventureWorksDW2025

migrate:                   ## tarea 3: migración de la DW a PostgreSQL con pgloader (imagen de Docker)
	docker cp sql/pgloader_preparar_copia.sql aw-sqlserver:/tmp/pgloader_preparar_copia.sql
	docker exec aw-sqlserver /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P '$(MSSQL_PASSWORD)' -C -b -i /tmp/pgloader_preparar_copia.sql
	-dropdb -h localhost adventureworks_dw 2>/dev/null
	createdb -h localhost adventureworks_dw
	docker run --rm --platform linux/amd64 -v "$(CURDIR)/sql:/sql" ghcr.io/dimitri/pgloader:latest pgloader /sql/pgloader_adventureworks_dw.load
	psql -h localhost -d adventureworks_dw -q -f sql/dw_postgres_views_functions.sql

etl:                       ## tarea 4: ETL de los datamarts
	-createdb -h localhost aw_datamart 2>/dev/null
	$(PY) -m etl.run_etl all

etl-limpio:                ## demo: borra la bodega aw_datamart y la llena desde cero con el ETL
	@echo ""; echo "== 1. Bodega limpia: se borra la base aw_datamart =="
	-@dropdb -h localhost --if-exists --force aw_datamart
	@psql -h localhost -d template1 -Atc "SELECT 'aw_datamart existe: ' || CASE WHEN count(*) > 0 THEN 'sí' ELSE 'no (bodega vacía)' END FROM pg_database WHERE datname = 'aw_datamart'"
	@echo ""; echo "== 2. Se corre el ETL: extraer, transformar, cargar y validar =="
	@$(MAKE) --no-print-directory etl
	@echo "== 3. La bodega quedó llena =="
	@psql -h localhost -d aw_datamart -q -f sql/demo_bodega.sql

powerbi:                   ## exporta la bodega cargada por el ETL a powerbi/aw_datamart_powerbi.xlsx
	$(PY) -m etl.export_powerbi

datamart-diagrams: etl     ## diagramas y diccionario del datamart
	$(PY) scripts/extract_pg_schema.py aw_datamart && $(PY) scripts/make_diagrams.py dm
	$(PY) scripts/make_data_dictionary.py aw_datamart

dashboard:                 ## tarea 5: módulo de visualización
	.venv/bin/streamlit run dashboard/app.py

test:                      ## pruebas del dashboard
	$(PY) dashboard/smoke_test.py && $(PY) dashboard/test_app.py

docs:                      ## PDF de los cinco documentos
	./scripts/build_docs.sh

all: restore metadata migrate etl datamart-diagrams docs

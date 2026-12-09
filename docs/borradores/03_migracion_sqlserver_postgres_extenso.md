---
title: "Tarea 3. Migración de la bodega de datos AdventureWorksDW2025 de SQL Server a PostgreSQL"
subtitle: "Introducción a Ciencia de Datos – Universidad del Valle"
author: "Kevin"
date: "Octubre de 2026"
lang: es
---

## 1. Introducción y objetivo

La tarea 3 pide investigar cómo se puede migrar una base de datos de SQL Server a PostgreSQL, realizar la migración de la bodega de datos AdventureWorksDW2025 y documentar el proceso. Este informe presenta primero el estado del arte de las herramientas y estrategias de migración, luego las diferencias técnicas entre los dos motores que condicionan cualquier migración, y finalmente el procedimiento que se diseñó y ejecutó en el proyecto, con sus resultados y su validación.

El punto de partida es la bodega restaurada en SQL Server 2025 (contenedor Docker, ver tarea 2): 1 esquema (`dbo`), 31 tablas, 359 columnas, 44 llaves foráneas y 1.047.563 filas. El destino es un servidor PostgreSQL 16.9 instalado localmente (Homebrew) con una base de datos nueva llamada `adventureworks_dw`.

## 2. Investigación: cómo migrar de SQL Server a PostgreSQL

Una migración completa tiene cuatro componentes: (1) el esquema (tablas, tipos, restricciones e índices), (2) los datos, (3) el código de base de datos (vistas, funciones, procedimientos y triggers escritos en Transact-SQL) y (4) la validación. Las herramientas disponibles cubren esos componentes en distinto grado.

### 2.1 Herramientas y estrategias disponibles

| Herramienta / estrategia | Tipo | Esquema | Datos | Código T-SQL | Observaciones |
|----------------|----------|:---:|:---:|:---:|------------------------------|
| **pgloader** | Software libre (Common Lisp) | Sí | Sí | No | Se conecta a SQL Server vía FreeTDS y carga esquema y datos en un solo comando con reglas de conversión de tipos configurables. Muy rápido (usa COPY). No migra vistas ni procedimientos. |
| **AWS Schema Conversion Tool (SCT) + AWS DMS** | Gratuita (orientada a AWS) | Sí | Sí | Parcial | SCT convierte el esquema y traduce automáticamente gran parte del T-SQL a PL/pgSQL, generando un informe de evaluación con los objetos que requieren intervención manual; DMS replica los datos (carga completa y captura de cambios). |
| **Babelfish for Aurora PostgreSQL** | Servicio de AWS | No aplica | Sí | Compatibilidad | No migra el código: agrega a PostgreSQL un punto de conexión TDS que entiende T-SQL, de modo que las aplicaciones existentes siguen funcionando sin reescritura. |
| **sqlserver2pgsql** (Dalibo) | Software libre (Perl) | Sí | Sí | No | Convierte un script DDL generado por SSMS a PostgreSQL y genera trabajos de Pentaho Kettle para copiar los datos. |
| **EDB Migration Toolkit, Ispirer, Full Convert, DBConvert, SQLines** | Comerciales (algunas con versión gratuita) | Sí | Sí | Parcial | Interfaces gráficas o CLI; SQLines y Ispirer incluyen traductores de sintaxis T-SQL a PL/pgSQL. |
| **tds_fdw** (Foreign Data Wrapper) | Extensión de PostgreSQL | Manual | Sí | No | PostgreSQL consulta las tablas de SQL Server como tablas externas; la migración se hace con `INSERT INTO ... SELECT`. Útil para migraciones graduales o integración. |
| **Exportación/importación de archivos** (`bcp`, asistente de SSMS, SSIS + `COPY`) | Herramientas nativas | Manual | Sí | No | Se exporta cada tabla a CSV y se carga con `COPY`. Sencillo pero laborioso: el esquema y los tipos se escriben a mano. |
| **Script propio** (Python: pymssql/pyodbc + psycopg, o SQLAlchemy/pandas) | Desarrollo a medida | Sí | Sí | No | Se lee el catálogo de SQL Server, se traduce el DDL y se copian los datos con COPY. Máximo control y transparencia; requiere programar la traducción de tipos. |

Cualquiera de estas opciones deja un residuo de trabajo manual: el código T-SQL (vistas con funciones propietarias, procedimientos, triggers) rara vez se traduce sin revisión, y siempre hay que validar conteos y sumas de control.

### 2.2 Diferencias entre SQL Server y PostgreSQL que condicionan la migración

| Aspecto | SQL Server | PostgreSQL | Implicación |
|----------|--------------|--------------|-----------------|
| Esquema por defecto | `dbo` | `public` | Se mapea `dbo` a `public` (o se crea un esquema `dbo`). |
| Identificadores | No distingue mayúsculas (`DimCustomer` = `dimcustomer`) | Los identificadores sin comillas se convierten a minúsculas; con comillas distinguen mayúsculas | Conviene normalizar a minúsculas para no obligar a entrecomillar en cada consulta. |
| Enteros | `tinyint` (0-255), `smallint`, `int`, `bigint` | No existe `tinyint` | `tinyint` se migra a `smallint`. |
| Booleanos | `bit` | `boolean` | Conversión directa (0/1 a false/true). |
| Moneda | `money` (4 decimales), `smallmoney` | No existe `money` con la misma semántica (existe `money` dependiente del locale, desaconsejado) | Se usa `numeric(19,4)`, que conserva la precisión exacta. |
| Cadenas Unicode | `nvarchar(n)` mide `n` caracteres, pero el catálogo reporta la longitud en bytes (2 por carácter); `nvarchar(max)` | Todo `varchar` es Unicode (UTF-8); `text` sin límite | `nvarchar(n)` pasa a `varchar(n)` (dividiendo entre 2 la longitud del catálogo); `(max)` pasa a `text`. |
| Fechas | `datetime` (precisión 3,33 ms), `datetime2`, `smalldatetime`, `date` | `timestamp` (microsegundos), `date` | Conversión directa. |
| Identificadores únicos | `uniqueidentifier` | `uuid` | Conversión directa. |
| Binarios | `varbinary(max)`, `image` | `bytea` | Conversión directa. |
| XML | `xml` con métodos XQuery (`.value()`, `.query()`) | `xml` con funciones `xpath()` | El tipo se conserva; el código que lo consulta debe reescribirse. |
| Tipos jerárquicos y espaciales | `hierarchyid`, `geography`, `geometry` | No existen (PostGIS para espaciales) | Se migran como texto o se instala PostGIS. No aparecen en la bodega. |
| Autonumeración | `IDENTITY(1,1)` | `GENERATED BY DEFAULT AS IDENTITY` o `serial` | Tras cargar los datos hay que reposicionar la secuencia con `setval`. |
| Columnas calculadas | `AS (expresión)` con sintaxis T-SQL | `GENERATED ALWAYS AS (expr) STORED` | La expresión se traduce a mano. |
| Lenguaje procedimental | Transact-SQL | PL/pgSQL, SQL | `GETDATE()` a `now()`, `ISNULL` a `COALESCE`, `TOP n` a `LIMIT n`, `+` a `\|\|` para concatenar, `CONVERT` a `CAST`/`::`, `DATEDIFF`/`DATEADD` a aritmética de intervalos, `LEN` a `length`, etc. |
| Intercalación (collation) | `SQL_Latin1_General_CP1_CI_AS`, insensible a mayúsculas por defecto | Sensible a mayúsculas por defecto (`ILIKE` o `citext` para lo contrario) | Las comparaciones de texto pueden cambiar de resultado. |
| Índices agrupados | Un índice `CLUSTERED` por tabla ordena físicamente los datos | No hay índices agrupados permanentes (`CLUSTER` es una operación puntual) | Solo se recrean los índices como no agrupados. |
| Respaldo/restauración | `.bak` propietario | `pg_dump`/`pg_restore` | Los `.bak` solo pueden leerse desde SQL Server. |

## 3. Estrategia adoptada en el proyecto

Se desarrolló un **script de migración propio en Python** (`scripts/migrate_dw_to_postgres.py`), por tres razones: (1) el proceso queda documentado en código legible y reproducible con un solo comando, lo que es más pedagógico que una herramienta de caja negra; (2) permite controlar exactamente la traducción de cada tipo de dato y validar el resultado de forma automática; y (3) reutiliza la infraestructura del proyecto (el extractor de metadatos de la tarea 1 y las conexiones `pymssql`/`psycopg`). Además se evaluó `pgloader`, que produce un resultado equivalente en un solo comando (`pgloader mssql://sa:clave@localhost/AdventureWorksDW2025 postgresql:///adventureworks_dw`), pero no ofrece validación integrada ni control fino sobre tipos como `money` (lo convierte a `numeric` genérico) y depende de FreeTDS compilado con soporte específico.

### 3.1 Arquitectura del script

El script se ejecuta con `python scripts/migrate_dw_to_postgres.py` y realiza cinco fases:

1. **Extracción de metadatos.** Reutiliza `extract_schema.extract()` para leer del catálogo de SQL Server (`sys.tables`, `sys.columns`, `sys.types`, `sys.key_constraints`, `sys.foreign_keys`, `sys.index_columns`) las tablas, columnas con su tipo base, longitud, precisión y escala, nulabilidad, columnas identity, llaves primarias, restricciones únicas y llaves foráneas. Se excluye `sysdiagrams`, tabla interna de SQL Server Management Studio sin valor de negocio.
2. **Generación del DDL.** Cada tipo se traduce con la función `pg_type()` según la tabla de la sección 3.2; los identificadores se pasan a minúsculas y se entrecomillan (para tolerar nombres como `schema`, `object` o `event`, que son palabras reservadas); el esquema `dbo` se mapea a `public`; las columnas identity se declaran `GENERATED BY DEFAULT AS IDENTITY`. Las tablas se crean **sin restricciones** para acelerar la carga. El DDL completo se guarda en `sql/dw_postgres_schema.sql` (574 líneas: 30 `CREATE TABLE`, 34 llaves primarias/únicas, 44 llaves foráneas y 44 índices).
3. **Copia de datos.** Para cada tabla se ejecuta un `SELECT` en SQL Server (las columnas `xml` se convierten a texto con `CAST`) y las filas se envían a PostgreSQL con `COPY ... FROM STDIN` en lotes de 20.000 filas mediante `cursor.copy()` de psycopg 3, que es la vía más rápida de carga masiva. Los tipos de Python que devuelve pymssql (`Decimal`, `datetime`, `bool`, `bytes`, `str`) se serializan automáticamente.
4. **Restricciones e índices.** Una vez cargados los datos se agregan las llaves primarias y únicas, luego las foráneas, y se crea un índice de apoyo sobre cada columna de llave foránea (ni SQL Server ni PostgreSQL los crean automáticamente y son esenciales para las uniones hechos-dimensiones). Finalmente se reposicionan las 21 secuencias identity con `setval(pg_get_serial_sequence(...), max + 1)`.
5. **Validación.** Para cada tabla se comparan el conteo de filas y la suma de hasta cuatro columnas numéricas (excluyendo las identity) entre origen y destino, con una tolerancia relativa de 10^-6 por el paso de `money` a `numeric`. El resultado se escribe en `docs/anexos/validacion_migracion.md` y el registro completo en `docs/anexos/migracion_log.txt`.

### 3.2 Tabla de traducción de tipos aplicada

| SQL Server | PostgreSQL | Columnas en la DW |
|---|---|---:|
| `int` | `integer` | 94 |
| `smallint` / `tinyint` | `smallint` | 15 / 23 |
| `bit` | `boolean` | 6 |
| `money` | `numeric(19,4)` | 25 |
| `float` / `real` | `double precision` / `real` | 10 / 2 |
| `nvarchar(n)` / `sysname` | `varchar(n)` (longitud en caracteres) | 133 / 5 |
| `nvarchar(max)` | `text` | (incluido arriba) |
| `nchar(n)` / `char(n)` / `varchar(n)` | `char(n)` / `char(n)` / `varchar(n)` | 12 / 1 / 1 |
| `datetime` / `date` | `timestamp` / `date` | 18 / 9 |
| `varbinary(max)` | `bytea` | 4 |
| `xml` | `xml` | 1 |
| `uniqueidentifier` | `uuid` | 0 (previsto para la OLTP) |
| `hierarchyid`, `geography` | `text` (con aviso) | 0 (previsto para la OLTP) |

El script es genérico: puede migrar también la base operacional (`--source AdventureWorks2025 --target adventureworks_oltp`); en ese caso los tipos `hierarchyid` y `geography` se convierten a texto y las columnas calculadas se cargan como valores materializados.

## 4. Ejecución y resultados

Entorno: macOS (Apple Silicon), SQL Server 2025 Developer en Docker (imagen `mcr.microsoft.com/mssql/server:2025-latest`, emulada x86-64 con Rosetta), PostgreSQL 16.9 (Homebrew), Python 3.11 con `pymssql 2.4` y `psycopg 3.3`.

```
$ python scripts/migrate_dw_to_postgres.py
Migración AdventureWorksDW2025 (SQL Server) -> adventureworks_dw (PostgreSQL)
Fase 1: 30 tablas, 354 columnas, 44 FKs
Fase 2: DDL escrito en sql/dw_postgres_schema.sql
Fase 2: 30 tablas creadas en PostgreSQL
Fase 3: dbo.DimCustomer          18,484 filas en 0.2 s
Fase 3: dbo.FactInternetSales    60,398 filas en 0.6 s
Fase 3: dbo.FactProductInventory 776,286 filas en 1.7 s
Fase 3: dbo.FactResellerSales    60,855 filas en 0.7 s
...
Fase 3: 1,047,554 filas copiadas
Fase 4: 34 PK/UNIQUE, 88 FK+índices, 21 secuencias ajustadas
Fase 5: validación OK -> docs/anexos/validacion_migracion.md
Tiempo total: 5.6 s
```

Resumen de la migración:

| Indicador | Valor |
|---|---:|
| Tablas migradas | 30 (se omite `sysdiagrams`) |
| Columnas | 354 |
| Filas copiadas | 1.047.554 |
| Llaves primarias y únicas recreadas | 34 |
| Llaves foráneas recreadas | 44 |
| Índices creados sobre llaves foráneas | 44 |
| Secuencias identity reposicionadas | 21 |
| Tiempo total (extracción + DDL + carga + restricciones + validación) | 5,6 s |
| Tamaño en PostgreSQL | 146 MB (208 MB en SQL Server) |

La tabla más grande, `FactProductInventory` (776.286 filas), se copió en 1,7 segundos, lo que confirma la ventaja de usar `COPY` frente a inserciones fila a fila.

## 5. Objetos que requirieron traducción manual

El catálogo de la bodega contiene 5 vistas y 3 funciones escalares escritas en T-SQL. Ninguna herramienta automática las convierte con garantías, así que se tradujeron a mano y se guardaron en `sql/dw_postgres_views_functions.sql` (las definiciones originales se exportaron desde `sys.sql_modules` a `sql/dw_sqlserver_views_functions_original.sql` como referencia). Ejemplos de las transformaciones necesarias:

| Construcción T-SQL original | Equivalente PostgreSQL |
|---|---|
| `DateDiff(yy, c.[BirthDate], GetDate())` con corrección por mes y día (cálculo de la edad en `vDMPrep`) | `EXTRACT(YEAR FROM age(CURRENT_DATE, c.birthdate))::int` |
| `Left([Model], 1) + Right([Model], 3) + ' ' + [Region]` (`vTimeSeries`) | `left(model, 1) \|\| right(model, 3) \|\| ' ' \|\| region` |
| `Convert(Integer, [CalendarYear]) * 100` | `calendaryear::int * 100` |
| `[dbo].[udfBuildISO8601Date](y, m, 25)` con `CAST(... AS datetime)` de una cadena armada | `make_timestamp(y, m, d, 0, 0, 0)` |
| `udfTwoDigitZeroFill` (IF/ELSE con `CONVERT(char(2), ...)`) | `lpad(n::text, 2, '0')` |
| `udfMinimumDate` (IF/ELSE) | `LEAST(x, y)` |
| `WHERE (FiscalYear = '2013')` (comparación implícita texto-entero) | `WHERE fiscalyear = 2013` |
| Identificadores `[dbo].[FactInternetSales]`, `[OrderDateKey]` | `factinternetsales`, `orderdatekey` |

Tras aplicar el archivo con `psql -d adventureworks_dw -f sql/dw_postgres_views_functions.sql`, las cinco vistas devuelven exactamente las mismas filas que en SQL Server:

| Vista | Filas en SQL Server | Filas en PostgreSQL |
|---|---:|---:|
| vDMPrep | 60.398 | 60.398 |
| vTimeSeries | 370 | 370 |
| vTargetMail | 18.484 | 18.484 |
| vAssocSeqOrders | 13.006 | 13.006 |
| vAssocSeqLineItems | 32.166 | 32.166 |

## 6. Validación

El informe automático (`docs/anexos/validacion_migracion.md`, reproducido en el anexo) muestra para las 30 tablas la igualdad de conteos y de sumas de control. Algunos ejemplos:

| Tabla | Filas origen | Filas destino | Columnas de control | Suma origen | Suma destino | Estado |
|---|---:|---:|---|---:|---:|:-:|
| DimCustomer | 18.484 | 18.484 | GeographyKey, YearlyIncome, TotalChildren, NumberChildrenAtHome | 4.768.064 · 1.059.240.000 · 34.091 · 18.559 | idénticas | OK |
| FactInternetSales | 60.398 | 60.398 | ProductKey, OrderDateKey, DueDateKey, ShipDateKey | 26.427.624 · 1.215.795.730.492 · ... | idénticas | OK |
| FactResellerSales | 60.855 | 60.855 | ProductKey, OrderDateKey, DueDateKey, ShipDateKey | 25.090.847 · 1.224.622.065.017 · ... | idénticas | OK |
| FactProductInventory | 776.286 | 776.286 | ProductKey, DateKey, UnitCost, UnitsIn | 235.602.801 · ... · 128.657.992,06 · 270.969 | idénticas | OK |
| FactCurrencyRate | 14.264 | 14.264 | CurrencyKey, DateKey, AverageRate, EndOfDayRate | 757.106 · ... · 7.475,68 · 7.475,74 | idénticas | OK |

Adicionalmente se verificó con consultas directas que las llaves foráneas se cumplen (PostgreSQL las valida al crearlas: si hubiera huérfanos, el `ALTER TABLE` fallaría) y que los valores de `money` conservan sus cuatro decimales en `numeric(19,4)`.

## 7. Problemas encontrados y decisiones

- **Compatibilidad de respaldos.** Los archivos `.bak` provienen de SQL Server 2025 y no pueden restaurarse en versiones anteriores, por lo que fue necesaria la imagen `2025-latest`. Además, esa imagen solo existe para x86-64; en Apple Silicon se ejecuta con emulación (Rosetta), con un rendimiento suficiente para este volumen.
- **Longitud de `nvarchar` en bytes.** El catálogo (`sys.columns.max_length`) reporta el doble de la longitud declarada; sin la división entre 2 las columnas quedarían sobredimensionadas.
- **Palabras reservadas.** `DatabaseLog` tiene columnas `schema`, `object`, `event` y `tsql`; entrecomillar todos los identificadores evitó errores de sintaxis.
- **`tinyint` y `money`.** No existen en PostgreSQL; se resolvió con `smallint` y `numeric(19,4)`.
- **Columnas identity.** `COPY` respeta los valores originales gracias a `GENERATED BY DEFAULT`, pero la secuencia queda en 1; el `setval` final evita colisiones en inserciones futuras.
- **Tabla `FactFinance` y `NewFactCurrencyRate` sin llave primaria** en el origen; se migraron tal cual (sin PK), como en SQL Server.
- **Código T-SQL.** Las funciones de fecha y la concatenación con `+` son las diferencias que más trabajo manual exigieron; PostgreSQL además es estricto con la comparación texto-entero (`FiscalYear = '2013'` funciona en SQL Server por conversión implícita, pero se corrigió a un literal entero).
- **Diferencias de intercalación.** Las vistas de minería comparan nombres de modelo (`'Mountain-100'`); como los datos conservan las mayúsculas originales, los resultados coinciden, pero en un entorno productivo habría que revisar toda comparación de texto.

## 8. Conclusiones

La migración de la bodega AdventureWorksDW2025 a PostgreSQL se completó de forma íntegra y verificable: 30 tablas, 1.047.554 filas y todas las restricciones, en menos de seis segundos de ejecución, con conteos y sumas de control idénticos en ambos motores y con las cinco vistas de negocio traducidas y validadas. El ejercicio muestra que el esquema y los datos se migran con alto grado de automatización (tanto con un script propio como con herramientas como pgloader o AWS SCT), mientras que el código T-SQL sigue exigiendo traducción manual y pruebas de equivalencia. La bodega migrada (`adventureworks_dw`) se usa en la tarea 4 como referencia para contrastar los datamarts construidos por el ETL propio.

## Referencias

- Microsoft Learn, *AdventureWorks sample databases*: https://learn.microsoft.com/en-us/sql/samples/adventureworks-install-configure
- Microsoft Learn, *Quickstart: Run SQL Server Linux container images with Docker*: https://learn.microsoft.com/en-us/sql/linux/quickstart-install-connect-docker
- pgloader, *Migrating a MS SQL Database to PostgreSQL*: https://pgloader.readthedocs.io/en/latest/ref/mssql.html
- AWS, *Schema Conversion Tool: SQL Server to PostgreSQL*: https://docs.aws.amazon.com/SchemaConversionTool/latest/userguide/CHAP_Source.SQLServer.ToPostgreSQL.html
- AWS, *Babelfish for Aurora PostgreSQL*: https://aws.amazon.com/rds/aurora/babelfish/
- PostgreSQL wiki, *Microsoft SQL Server to PostgreSQL Migration by Ian Harding*; *Converting from other Databases to PostgreSQL*: https://wiki.postgresql.org/wiki/Converting_from_other_Databases_to_PostgreSQL
- PostgreSQL 16 Documentation, *COPY*, *Data Types*, *Identity columns*: https://www.postgresql.org/docs/16/
- psycopg 3, *Using COPY TO and COPY FROM*: https://www.psycopg.org/psycopg3/docs/basic/copy.html
- pymssql: https://pymssql.readthedocs.io/

Anexo A: informe de validación completo (generado automáticamente, ver docs/anexos/validacion_migracion.md).

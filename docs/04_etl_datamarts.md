---
title: "Tarea 4. Herramienta ETL para los datamarts Internet Sales y Reseller Sales"
subtitle: "Introducción a Ciencia de Datos – Universidad del Valle"
author: "Kevin"
date: "Noviembre de 2026"
lang: es
---

## 1. Introducción y objetivo

La tarea 4 pide construir una herramienta ETL (extracción, transformación y carga) que obtenga los datamarts de **ventas por internet** (Internet Sales) y **ventas por revendedores** (Reseller Sales) a partir de la base de datos operacional AdventureWorks2025, y documentar las dimensiones que participan, el nivel de granularidad y los indicadores (medidas) de cada tabla de hechos.

La herramienta se desarrolló como un paquete de Python (`etl/`) que lee la base operacional en SQL Server, transforma los datos con pandas siguiendo la metodología dimensional de Kimball y los carga en una base de datos PostgreSQL (`aw_datamart`) con un esquema en estrella. Se eligió PostgreSQL como destino para dar continuidad a la tarea 3 y porque el módulo de visualización de la tarea 5 consume este datamart. El diseño del modelo se inspiró en la bodega oficial AdventureWorksDW2025 (tarea 2), lo que permitió usarla como referencia de validación: el datamart de ventas por internet construido por el ETL reproduce **exactamente** las cifras de `FactInternetSales` de Microsoft.

## 2. Diseño del datamart

### 2.1 Procesos de negocio y granularidad

| Datamart | Proceso de negocio | Tabla de hechos | Granularidad (grano) | Filas |
|---|---|---|---|---:|
| Internet Sales | Venta directa a consumidores por el sitio web | `fact_internet_sales` | Una fila por **línea de pedido de venta** realizado en línea (`OnlineOrderFlag = 1`) por un cliente individual | 60.398 |
| Reseller Sales | Venta a tiendas revendedoras atendidas por la fuerza comercial | `fact_reseller_sales` | Una fila por **línea de pedido de venta** tomado por un vendedor (`OnlineOrderFlag = 0`) a una tienda | 60.919 |

El grano es el más fino disponible en el origen (cada fila de `Sales.SalesOrderDetail`), lo que permite agregar por cualquier combinación de dimensiones sin perder información. En el OLTP los dos canales conviven en las mismas tablas (`SalesOrderHeader` y `SalesOrderDetail`); la marca `OnlineOrderFlag` y el tipo de cliente (`Sales.Customer.PersonID` para personas, `StoreID` para tiendas) los separan: los 27.659 pedidos en línea provienen de 18.484 clientes individuales y los 3.806 pedidos de revendedores provienen de 635 cuentas de cliente asociadas a 701 tiendas.

Además se construyó una tabla puente `bridge_internet_sales_reason` (27.647 filas) que relaciona cada pedido en línea con los motivos de compra declarados por el cliente (relación muchos a muchos), como en la bodega oficial.

### 2.2 Dimensiones que participan

| Dimensión | Filas | Llave natural (OLTP) | Origen principal | Participa en |
|---|---:|---|---|---|
| `dim_date` | 1.462 | fecha | Generada (2022-01-01 a 2025-12-31) | Ambos hechos, como dimensión de **rol**: fecha de pedido, de vencimiento y de envío |
| `dim_product` | 607 | `ProductID` + período de vigencia | `Production.Product`, `ProductSubcategory`, `ProductCategory`, `ProductModel`, `ProductDescription`, `ProductListPriceHistory`, `ProductCostHistory` | Ambos (**SCD tipo 2**) |
| `dim_customer` | 18.485 | `CustomerID` | `Sales.Customer`, `Person.Person` (XML `Demographics`), `EmailAddress`, `PersonPhone`, `BusinessEntityAddress`, `Address`, `StateProvince`, `CountryRegion` | Internet Sales |
| `dim_reseller` | 702 | `StoreID` (`BusinessEntityID`) | `Sales.Store` (XML `Demographics`), dirección de tipo *Main Office*, `SalesPerson` | Reseller Sales |
| `dim_employee` | 291 | `BusinessEntityID` | `HumanResources.Employee`, `Person.Person`, `EmployeeDepartmentHistory`, `Department`, `Sales.SalesPerson`, `SalesTerritory`; jefe vía `OrganizationNode.GetAncestor(1)` | Reseller Sales (vendedor) |
| `dim_sales_territory` | 11 | `TerritoryID` | `Sales.SalesTerritory`, `Person.CountryRegion` | Ambos (conformada) |
| `dim_promotion` | 17 | `SpecialOfferID` | `Sales.SpecialOffer` | Ambos (conformada) |
| `dim_currency` | 106 | `CurrencyCode` | `Sales.Currency` (moneda del pedido según `CurrencyRate`; USD por defecto) | Ambos (conformada) |
| `dim_sales_reason` | 11 | `SalesReasonID` | `Sales.SalesReason` | Internet Sales (vía tabla puente) |

Cada dimensión tiene una **llave subrogada** entera generada por el ETL (`*_key`), conserva la llave natural del OLTP para trazabilidad y contiene una fila "desconocido" con llave `-1` (práctica de Kimball para que ninguna línea de venta se pierda cuando falte una correspondencia; en esta carga ninguna línea la necesitó). Las dimensiones `dim_date`, `dim_product`, `dim_sales_territory`, `dim_promotion` y `dim_currency` son **conformadas**: las comparten los dos hechos, de modo que ambos datamarts pueden analizarse juntos (lo que hace el módulo de visualización en su vista comparativa). El modelo es una **estrella pura**: las jerarquías (categoría > subcategoría > producto; grupo > país > territorio; país > estado > ciudad del cliente) se desnormalizaron dentro de cada dimensión en lugar de crear tablas de copo de nieve como `DimGeography` o `DimProductSubcategory` de la bodega oficial.

Atributos destacados por dimensión:

- **dim_date**: llave `AAAAMMDD`, día, semana, mes (nombre en inglés y español), trimestre, semestre y año calendario, y trimestre, semestre y año **fiscal** (el año fiscal de Adventure Works empieza el 1 de julio), indicador de fin de semana.
- **dim_product**: número y nombre, color, talla y unidad, peso y unidad, línea (Mountain, Road, Standard, Touring), clase (High, Medium, Low), estilo (Womens, Mens, Universal), modelo, subcategoría, categoría, descripción en inglés, costo estándar y precio de lista **vigentes en la versión**, precio a distribuidor (60 % del precio de lista, como en la DW), fechas de venta y las columnas de control SCD2 `version`, `start_date`, `end_date`, `is_current`.
- **dim_customer**: nombre completo, correo, teléfono y, extraídos del XML `Person.Demographics`, fecha de nacimiento, estado civil, género, rango de ingreso anual, hijos (total y en casa), educación, ocupación, propietario de vivienda, autos, distancia al trabajo, fecha de primera compra y compras del año; dirección de domicilio (ciudad, estado, país, código postal) y territorio.
- **dim_reseller**: nombre de la tienda y, del XML `Store.Demographics`, tipo de negocio (Value Added Reseller, Specialty Bike Shop, Warehouse), ventas y ingresos anuales, banco, año de apertura, especialidad, metros cuadrados, marcas, tipo de internet y número de empleados; vendedor asignado; dirección de la oficina principal y territorio.
- **dim_employee**: identificación, cuenta, nombre, cargo, departamento actual, datos personales, banderas, y para los vendedores el territorio, cuota, bono, comisión y ventas del año; jerarquía de mando mediante `manager_employee_key` (autorreferencia).
- **dim_sales_territory**: nombre, país (código y nombre) y grupo (North America, Europe, Pacific).
- **dim_promotion**: nombre, porcentaje de descuento, tipo, categoría (No Discount, Reseller, Customer), vigencia y cantidades mínima y máxima.
- **dim_currency**: código ISO y nombre. **dim_sales_reason**: nombre y tipo de motivo (Marketing, Promotion, Other).

### 2.3 Indicadores (medidas) de las tablas de hechos

Ambas tablas de hechos comparten las mismas medidas, calculadas por línea de pedido:

| Medida | Cálculo | Tipo de aditividad |
|---|---|---|
| `order_quantity` | `SalesOrderDetail.OrderQty` | Aditiva |
| `unit_price` | `SalesOrderDetail.UnitPrice` (precio realmente cobrado) | No aditiva (promediar) |
| `extended_amount` | `order_quantity × unit_price` | Aditiva |
| `unit_price_discount_pct` | `SalesOrderDetail.UnitPriceDiscount` | No aditiva |
| `discount_amount` | `extended_amount × unit_price_discount_pct` | Aditiva |
| `product_standard_cost` | costo estándar unitario de la versión del producto vigente en la fecha del pedido | No aditiva |
| `total_product_cost` | `order_quantity × product_standard_cost` | Aditiva |
| `sales_amount` | `extended_amount − discount_amount` (igual a `LineTotal` del OLTP) | Aditiva |
| `tax_amount` | impuesto del encabezado (`TaxAmt`) prorrateado a la línea en proporción a su importe | Aditiva |
| `freight` | flete del encabezado (`Freight`) prorrateado a la línea | Aditiva |
| `gross_margin` | `sales_amount − total_product_cost` | Aditiva |

Además cada hecho conserva las **dimensiones degeneradas** `sales_order_number` y `sales_order_line_number` (llave primaria), el número de revisión, la guía del transportista y la orden de compra del cliente, las fechas de pedido, vencimiento y envío en formato fecha, y los identificadores del OLTP (`sales_order_id`, `sales_order_detail_id`) para trazabilidad. `fact_internet_sales` tiene 29 columnas y `fact_reseller_sales` 30 (añade `reseller_key` y `employee_key` en lugar de `customer_key`).

### 2.4 Diagramas del modelo

![Figura 1. Hechos y dimensiones de los datamarts construidos por el ETL (naranja: hechos; azul: dimensiones).](../diagrams/dm_00_bus_hechos_dimensiones.png)

![Figura 2. Esquema estrella del datamart Internet Sales.](../diagrams/dm_01_estrella_fact_internet_sales.png){height=85%}

![Figura 3. Esquema estrella del datamart Reseller Sales.](../diagrams/dm_02_estrella_fact_reseller_sales.png){height=85%}

El DDL completo, con comentarios por tabla, está en `sql/datamart_schema.sql`; el diccionario de datos generado desde el catálogo de PostgreSQL se incluye como Anexo A.

## 3. Arquitectura de la herramienta ETL

```
SQL Server (AdventureWorks2025)            área de staging                 datamart PostgreSQL
┌────────────────────────┐   extract    ┌──────────────────┐  transform  ┌──────────────────┐   load   ┌───────────────┐
│ Sales.*, Production.*, │ ──────────▶ │ data/staging/    │ ──────────▶ │ data/transformed/│ ───────▶ │ aw_datamart   │
│ Person.*, HumanRes.*   │  11 consultas│ 11 Parquet       │  pandas     │ 12 Parquet       │  COPY    │ 12 tablas     │
└────────────────────────┘   SQL        └──────────────────┘             └──────────────────┘          └───────┬───────┘
                                                                                                       validate │
                                                                                            docs/anexos/etl_validacion.md
```

| Módulo | Responsabilidad |
|---|---|
| `etl/config.py` | Lee el archivo `.env` (servidores, credenciales, nombres de bases) y crea conexiones `pymssql`, `psycopg` y URLs de SQLAlchemy. |
| `etl/extract.py` | Diccionario `QUERIES` con 11 consultas SQL declarativas (solo selección y uniones, sin lógica de negocio); ejecuta cada una con pandas y la persiste en `data/staging/*.parquet`. |
| `etl/transform.py` | Construye cada dimensión (`build_dim_*`) y los hechos (`build_facts`, `build_bridge`) a partir del staging; aplica las reglas de negocio; ejecuta controles de calidad; persiste en `data/transformed/*.parquet`. |
| `etl/load.py` | Crea el esquema estrella (`sql/datamart_schema.sql`), carga las tablas en orden de dependencias con `COPY` dentro de una transacción y registra cada paso en la tabla de auditoría `etl_run_log`. |
| `etl/run_etl.py` | Orquestador de línea de comandos (`all`, `extract`, `transform`, `load`, `validate`); registro en `docs/anexos/etl_log.txt`; conciliación contra el OLTP y contra la DW oficial. |

Decisiones de diseño:

- **Área de staging en Parquet.** Separar físicamente las fases permite reejecutar la transformación o la carga sin volver a consultar SQL Server, inspeccionar los datos intermedios y depurar. Parquet conserva tipos y es compacto (5,5 MB para 169.479 filas).
- **Transformación en pandas.** Las reglas (SCD2, análisis de XML, prorrateos, búsqueda de llaves) se expresan de forma vectorizada y comprobable; la transformación completa tarda 0,6 s.
- **Carga masiva con `COPY`.** Las 170.656 filas se cargan en 4,7 s. Toda la carga ocurre en una transacción: si una tabla falla, el datamart queda en el estado anterior.
- **Carga completa (full refresh).** Se recrea el esquema en cada corrida (`--no-recreate` trunca en lugar de recrear). El volumen lo permite; una carga incremental se apoyaría en `ModifiedDate` y en las llaves naturales conservadas.
- **Auditoría.** `etl_run_log` guarda por corrida (`run_id`) cada tabla cargada, filas, tiempos y estado, y el resultado de la validación.

## 4. Fase de extracción

Las 11 consultas leen 169.479 filas en unos 3 segundos. Cada consulta une de una vez las tablas necesarias para una dimensión, de modo que el staging ya tiene forma "ancha":

| Fuente (staging) | Filas | Tablas del OLTP consultadas |
|---|---:|---|
| `sales_territory` | 10 | `Sales.SalesTerritory`, `Person.CountryRegion` |
| `currency` | 105 | `Sales.Currency` |
| `special_offer` | 16 | `Sales.SpecialOffer` |
| `sales_reason` | 10 | `Sales.SalesReason` |
| `product` | 504 | `Production.Product`, `ProductModel`, `ProductSubcategory`, `ProductCategory`, `ProductModelProductDescriptionCulture` (cultura `en`), `ProductDescription` |
| `product_price_history` | 395 | `Production.ProductListPriceHistory`, `ProductCostHistory` |
| `customer` | 18.484 | `Sales.Customer` (solo `StoreID IS NULL`), `Person.Person`, `EmailAddress`, `PersonPhone`, `BusinessEntityAddress` (tipo *Home*), `Address`, `StateProvince`, `CountryRegion`, `SalesTerritory` |
| `reseller` | 701 | `Sales.Store`, `Person.Person` (vendedor), `BusinessEntityAddress` (tipo *Main Office*), `Address`, `StateProvince`, `CountryRegion`, `SalesTerritory` |
| `employee` | 290 | `HumanResources.Employee`, `Person.Person`, `EmailAddress`, `PersonPhone`, `EmployeeDepartmentHistory`, `Department`, `Sales.SalesPerson`, `SalesTerritory`; el jefe se obtiene con `OrganizationNode.GetAncestor(1)` (tipo `hierarchyid`) |
| `sales_order` | 121.317 | `Sales.SalesOrderHeader`, `SalesOrderDetail`, `Customer`, `CurrencyRate` |
| `sales_order_reason` | 27.647 | `Sales.SalesOrderHeaderSalesReason`, `SalesOrderHeader` (solo pedidos en línea) |

Las columnas XML (`Demographics`) se extraen como texto (`CAST(... AS nvarchar(max))`) para analizarlas en Python; las columnas `money` y `decimal` se convierten a `float` para el cálculo.

## 5. Fase de transformación: reglas aplicadas

1. **Dimensión de tiempo generada.** Se crea un calendario diario desde el 1 de enero del primer año hasta el 31 de diciembre del último año presente en las fechas de pedido, vencimiento y envío (2022 a 2025). Los atributos fiscales se derivan con la regla del 1 de julio.
2. **Dimensión de producto con SCD tipo 2.** Cada período de `ProductListPriceHistory` (395 períodos de 293 productos) genera una versión del producto con su precio de lista y su costo estándar (`ProductCostHistory` del mismo período); los 211 productos sin historial (componentes no vendibles) reciben una única versión con los valores actuales. Resultado: 606 versiones (más la fila desconocida), exactamente el mismo número de filas que `DimProduct` en la bodega oficial. Cada versión tiene `start_date`, `end_date` e `is_current`.
3. **Asociación hecho-versión de producto.** Cada línea de pedido se une a la versión vigente en su fecha de pedido (`start_date ≤ OrderDate ≤ end_date`). Si ninguna versión cubre la fecha (64 líneas de pedidos posteriores al cierre del último período de precio), se usa la última versión iniciada antes del pedido; así no se pierde ninguna venta. La bodega oficial, en cambio, descartó esas líneas: `FactResellerSales` tiene 60.855 filas frente a las 60.919 del OLTP, y la diferencia son precisamente esas 64 líneas.
4. **Análisis de XML.** Los documentos `IndividualSurvey` (clientes) y `StoreSurvey` (tiendas) se procesan con `xml.etree.ElementTree` extrayendo 13 y 10 elementos respectivamente. El código de tipo de negocio se decodifica (BM = Value Added Reseller, BS = Specialty Bike Shop, OS = Warehouse; la correspondencia se verificó con los conteos de la bodega oficial: 238, 231 y 232 tiendas). Las fechas con sufijo `Z` y las banderas `0/1` se convierten a `date` y `boolean`.
5. **Códigos a descripciones.** Línea de producto (M/R/S/T), clase (H/M/L) y estilo (W/M/U) se conservan como código y se agregan sus descripciones.
6. **Llaves subrogadas y búsqueda.** Las dimensiones se numeran de forma determinista (ordenadas por la llave natural); los hechos obtienen sus llaves con `map` sobre la llave natural. Moneda: `CurrencyRate.ToCurrencyCode` del pedido, o `USD` cuando el pedido no tiene tasa de cambio (pedidos en dólares). Cualquier búsqueda fallida devuelve `-1` (fila desconocida).
7. **Número de línea.** `sales_order_line_number` se calcula como la posición de la línea dentro del pedido ordenada por `SalesOrderDetailID` (1, 2, 3, ...), igual que en la DW.
8. **Medidas derivadas y prorrateo.** `extended_amount`, `discount_amount`, `sales_amount`, `total_product_cost` y `gross_margin` se calculan por línea. El impuesto y el flete existen solo en el encabezado del pedido; se reparten entre las líneas en proporción a `LineTotal / SubTotal`, y la diferencia de redondeo (a 4 decimales) se asigna a la última línea del pedido, de modo que la suma por pedido reproduce exactamente el encabezado (la validación confirma una diferencia total de 0,0).
9. **Controles de calidad en la transformación.** Se cuentan las líneas con llaves desconocidas, las líneas donde `sales_amount ≠ extended − discount`, duplicados de la llave (pedido, línea), cantidades no positivas y las diferencias de impuesto y flete contra los encabezados; todos dan 0.

## 6. Fase de carga y validación

La carga crea el esquema (`sql/datamart_schema.sql`: 12 tablas con `PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE`, `COMMENT ON TABLE` e índices sobre las llaves foráneas de los hechos) y copia las tablas en este orden: `dim_date`, `dim_sales_territory`, `dim_currency`, `dim_promotion`, `dim_sales_reason`, `dim_product`, `dim_customer`, `dim_reseller`, `dim_employee`, `fact_internet_sales`, `fact_reseller_sales`, `bridge_internet_sales_reason`. Las llaves foráneas garantizan la integridad referencial en el motor: una fila de hecho sin su dimensión haría fallar la carga.

La fase `validate` produce `docs/anexos/etl_validacion.md` (Anexo B), que concilia el datamart con la base operacional consultando ambos motores:

| Grupo | Control | OLTP | Datamart | Estado |
|---|---|---:|---:|:-:|
| Internet Sales | líneas de pedido | 60.398 | 60.398 | OK |
| Internet Sales | pedidos distintos | 27.659 | 27.659 | OK |
| Internet Sales | ventas (`SUM LineTotal` vs `SUM sales_amount`) | 29.358.677,22 | 29.358.677,22 | OK |
| Internet Sales | impuesto (encabezados vs prorrateado) | 2.348.694,23 | 2.348.694,23 | OK |
| Internet Sales | flete (encabezados vs prorrateado) | 733.967,67 | 733.967,67 | OK |
| Reseller Sales | líneas de pedido | 60.919 | 60.919 | OK |
| Reseller Sales | pedidos distintos | 3.806 | 3.806 | OK |
| Reseller Sales | ventas | 80.487.704,18 | 80.487.704,19 | OK (redondeo a 4 decimales por línea) |
| Reseller Sales | impuesto | 7.838.280,23 | 7.838.280,23 | OK |
| Reseller Sales | flete | 2.449.462,58 | 2.449.462,58 | OK |
| Ambos hechos | filas con alguna llave desconocida (`-1`) | 0 | 0 | OK |

Comparación informativa con la bodega oficial de Microsoft (migrada a PostgreSQL en la tarea 3):

| Tabla del datamart | Tabla de la DW oficial | Filas DW | Filas datamart | Ventas DW | Ventas datamart | Costo DW | Costo datamart |
|---|---|---:|---:|---:|---:|---:|---:|
| `fact_internet_sales` | `FactInternetSales` | 60.398 | 60.398 | 29.358.677,22 | 29.358.677,22 | 17.277.794 | 17.277.794 |
| `fact_reseller_sales` | `FactResellerSales` | 60.855 | 60.919 | 80.450.596,98 | 80.487.704,19 | 79.980.114 | 80.010.807 |

El datamart de internet coincide con la bodega oficial fila por fila en número, ventas, unidades y costo (margen bruto 41,1 % en ambos), lo que valida la lógica de versiones de producto y de costos. La comparación se hace sobre totales porque la edición 2025 de la base operacional desplazó las fechas de los pedidos al período 2022-2025, mientras que la bodega oficial conserva las fechas originales (diciembre de 2010 a enero de 2014). En revendedores la única diferencia son las 64 líneas que la DW oficial excluyó (el margen bruto es 0,6 % en ambos: en esta muestra Adventure Works vende a los revendedores casi al costo).

## 7. Ejecución de la herramienta

```
# preparación (una vez): SQL Server en Docker con la OLTP restaurada, PostgreSQL con la base aw_datamart,
# entorno virtual con requirements.txt y archivo .env con las conexiones
python -m etl.run_etl all          # extraer + transformar + cargar + validar
python -m etl.run_etl extract      # solo extracción (data/staging)
python -m etl.run_etl transform    # solo transformación (data/transformed)
python -m etl.run_etl load         # solo carga (recrea el esquema; --no-recreate para truncar)
python -m etl.run_etl validate     # solo conciliación
```

Resultado de una corrida completa (registro en `docs/anexos/etl_log.txt`):

| Fase | Filas | Tiempo |
|---|---:|---:|
| Extracción (11 consultas a SQL Server) | 169.479 | ≈ 3 s |
| Transformación (12 tablas) | 170.656 | 0,6 s |
| Carga (COPY en una transacción) | 170.656 | 4,7 s |
| Validación (OLTP y DW oficial) | | ≈ 1 s |

| Tabla cargada | Filas | Tabla cargada | Filas |
|---|---:|---|---:|
| dim_date | 1.462 | dim_employee | 291 |
| dim_sales_territory | 11 | fact_internet_sales | 60.398 |
| dim_currency | 106 | fact_reseller_sales | 60.919 |
| dim_promotion | 17 | bridge_internet_sales_reason | 27.647 |
| dim_sales_reason | 11 | | |
| dim_product | 607 | | |
| dim_customer | 18.485 | | |
| dim_reseller | 702 | | |

## 8. Respuestas a las preguntas de la tarea

**¿Cuáles son las dimensiones que participan?** En Internet Sales: fecha (tres roles: pedido, vencimiento, envío), producto, cliente, promoción, moneda y territorio de ventas, más motivo de venta a través de la tabla puente. En Reseller Sales: fecha (tres roles), producto, revendedor, empleado (vendedor), promoción, moneda y territorio de ventas. Fecha, producto, promoción, moneda y territorio son dimensiones conformadas compartidas por ambos datamarts.

**¿Cuál es el nivel de granularidad de los datos?** Una fila por línea de pedido de venta (producto × pedido), es decir, el detalle transaccional más fino del origen: `Sales.SalesOrderDetail`. Un pedido con cinco productos genera cinco filas de hechos. Las fechas se registran al día; los importes en la moneda del pedido con cuatro decimales.

**¿Cuáles son los indicadores (medidas) de cada tabla de hechos?** Ambas tablas comparten once medidas: cantidad pedida, precio unitario, importe extendido, porcentaje de descuento, importe del descuento, costo estándar unitario, costo total del producto, importe de la venta, impuesto, flete y margen bruto (sección 2.3). De ellas se derivan los indicadores de negocio del módulo de visualización: ventas totales, unidades, número de pedidos (conteo distinto de la dimensión degenerada), ticket promedio, descuento medio y margen bruto porcentual.

## 9. Conclusiones

La herramienta ETL construye los dos datamarts en menos de diez segundos a partir de la base operacional, con un diseño dimensional documentado (estrella, llaves subrogadas, dimensión de producto con historial tipo 2, dimensiones conformadas, dimensión de rol para la fecha, dimensiones degeneradas, tabla puente y filas desconocidas), con controles de calidad automáticos y con una conciliación exacta contra el origen. La coincidencia total con `FactInternetSales` de la bodega oficial de Microsoft demuestra que las reglas de transformación reproducen el proceso original, y la diferencia de 64 líneas en revendedores muestra una decisión de diseño propia y justificada: conservar todas las ventas del origen.

## Referencias

- Kimball, R. y Ross, M. (2013). *The Data Warehouse Toolkit: The Definitive Guide to Dimensional Modeling*, 3.ª ed. Wiley.
- Microsoft Learn, *AdventureWorks sample databases*: https://learn.microsoft.com/en-us/sql/samples/adventureworks-install-configure
- pandas: https://pandas.pydata.org/docs/ · Apache Parquet / pyarrow: https://arrow.apache.org/docs/python/
- psycopg 3, *COPY*: https://www.psycopg.org/psycopg3/docs/basic/copy.html
- PostgreSQL 16 Documentation: https://www.postgresql.org/docs/16/

Anexo A: diccionario de datos del datamart (generado automáticamente, ver docs/anexos/diccionario_aw_datamart.md).
Anexo B: informe de validación del ETL (ver docs/anexos/etl_validacion.md).

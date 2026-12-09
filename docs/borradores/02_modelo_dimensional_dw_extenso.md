---
title: "Tarea 2. Modelo dimensional de la bodega de datos AdventureWorksDW2025"
subtitle: "Introducción a Ciencia de Datos – Universidad del Valle"
author: "Kevin"
date: "Octubre de 2026"
lang: es
geometry: margin=2.5cm
header-includes:
  - |
    ```{=latex}
    \makeatletter
    \renewcommand{\@makecaption}[2]{\vskip\abovecaptionskip{\small #2\par}\vskip\belowcaptionskip}
    \makeatother
    ```
---

## 1. Introducción

Una base de datos operacional como AdventureWorks2025, analizada en la Tarea 1, está diseñada para registrar transacciones con un modelo normalizado (71 tablas en seis esquemas y 90 llaves foráneas) que protege la integridad de cada escritura, pero encarece las consultas analíticas que cruzan muchas tablas y agregan cientos de miles de filas. Una bodega de datos (data warehouse) responde a la necesidad contraria: es un repositorio integrado, orientado a temas, histórico y de solo lectura, construido para consultar grandes volúmenes con rapidez y con el vocabulario del negocio.

El enfoque de Ralph Kimball, adoptado en este trabajo, organiza la bodega mediante el modelado dimensional: cada proceso de negocio medible se representa en una tabla de hechos que almacena sus métricas con una granularidad declarada, rodeada de tablas de dimensiones que describen el contexto de cada hecho (quién, qué, cuándo, dónde). Esta disposición es el esquema estrella; las dimensiones compartidas entre procesos, llamadas dimensiones conformadas, forman el bus que integra los datamarts.

AdventureWorksDW2025 es la bodega de ejemplo que Microsoft distribuye junto con la base operacional para la compañía ficticia Adventure Works Cycles, fabricante de bicicletas. El objetivo de esta tarea es obtener su modelo dimensional por ingeniería inversa, diagramarlo, describirlo en detalle e identificar los procesos de negocio que soporta, sus datamarts y sus dimensiones, como referencia de diseño para las tareas siguientes.

## 2. Obtención de la bodega y del modelo dimensional

La bodega se obtuvo del respaldo oficial AdventureWorksDW2025.bak, restaurado en SQL Server 2025 Developer ejecutado en Docker con la imagen mcr.microsoft.com/mssql/server:2025-latest. El archivo docker-compose.yml define el contenedor (plataforma linux/amd64, emulada con Rosetta en Apple Silicon) y monta los respaldos en solo lectura; el script scripts/restore_databases.sh consulta con RESTORE FILELISTONLY los archivos lógicos del respaldo, ejecuta RESTORE DATABASE con las cláusulas MOVE necesarias y verifica el resultado en sys.databases. La base quedó con nivel de compatibilidad 170, intercalación SQL_Latin1_General_CP1_CI_AS y 208 MB; AdventureWorksDWBuildVersion registra la versión 17.0.1000.3 del ejemplo.

El modelo dimensional se reconstruyó por ingeniería inversa del catálogo. El script scripts/extract_schema.py (Python 3 con el conector pymssql) consulta las vistas sys.tables, sys.columns, sys.types, sys.key_constraints, sys.index_columns, sys.foreign_keys, sys.foreign_key_columns, sys.check_constraints, sys.partitions (conteo de filas), sys.objects y sys.extended_properties, y consolida el resultado en docs/metadata/AdventureWorksDW2025.json. Como la bodega no incluye descripciones extendidas de tablas ni columnas, las interpretaciones de este documento provienen del análisis de nombres, tipos, llaves y contenido, contrastado con la documentación de Microsoft y la bibliografía de modelado dimensional.

A partir del JSON, scripts/make_data_dictionary.py produce el diccionario de datos completo (Anexo A) y scripts/make_diagrams.py genera con Graphviz (motor dot) el diagrama de bus, un esquema estrella por cada tabla de hechos con todas sus columnas y el modelo completo en SVG y PDF. La clasificación se apoya en los prefijos de la bodega: Fact para hechos (naranja) y Dim para dimensiones (azul); el resto son tablas auxiliares. Todas las cifras se verificaron contra los metadatos extraídos y con consultas directas a la base restaurada.

## 3. Visión general de la bodega

La tabla siguiente resume las cifras generales de la bodega según el catálogo.

| Indicador | Valor |
|------|------------|
| Motor | SQL Server 2025 Developer en Docker (mcr.microsoft.com/mssql/server:2025-latest) |
| Nivel de compatibilidad | 170 |
| Intercalación | SQL_Latin1_General_CP1_CI_AS |
| Tamaño en disco | 208 MB |
| Esquemas | 1 (dbo) |
| Tablas | 31 |
| Columnas | 359 |
| Llaves foráneas | 44 |
| Filas totales | 1.047.563 |
| Vistas | 5 |
| Funciones escalares | 3 |
| Procedimientos almacenados, triggers, restricciones CHECK y tipos de usuario | 0 |

Las 31 tablas se reparten en 16 dimensiones (atributos descriptivos), 10 tablas de hechos (medidas y llaves foráneas) y 5 auxiliares ajenas al modelo dimensional. Las dimensiones son las siguientes.

| Dimensión | Filas | Columnas | Contenido |
|-------|---:|---:|------------------|
| DimAccount | 99 | 10 | Plan de cuentas contable con jerarquía padre-hijo |
| DimCurrency | 105 | 3 | Monedas (código ISO y nombre) |
| DimCustomer | 18.484 | 29 | Clientes individuales del canal Internet con perfil demográfico |
| DimDate | 3.652 | 19 | Calendario diario 2005-2014 con jerarquías calendario y fiscal |
| DimDepartmentGroup | 7 | 3 | Grupos de departamentos con jerarquía padre-hijo |
| DimEmployee | 296 | 31 | Empleados, organigrama y fuerza de ventas |
| DimGeography | 655 | 11 | Ciudad, estado o provincia, país, código postal y territorio |
| DimOrganization | 14 | 5 | Estructura corporativa (operaciones y divisiones) |
| DimProduct | 606 | 36 | Productos con versiones históricas (SCD tipo 2) |
| DimProductCategory | 4 | 5 | Categorías de producto |
| DimProductSubcategory | 37 | 6 | Subcategorías de producto |
| DimPromotion | 16 | 16 | Promociones y descuentos |
| DimReseller | 701 | 20 | Tiendas revendedoras |
| DimSalesReason | 10 | 4 | Motivos de compra declarados por el cliente |
| DimSalesTerritory | 11 | 6 | Territorios de venta (grupo, país, región) |
| DimScenario | 3 | 2 | Escenarios financieros (Actual, Budget, Forecast) |

Las tablas de hechos, ordenadas por volumen, son las siguientes.

| Tabla de hechos | Filas | Columnas | Contenido |
|----------------------|---:|---:|--------------|
| FactProductInventory | 776.286 | 7 | Inventario diario por producto |
| FactInternetSalesReason | 64.515 | 3 | Puente entre líneas de venta por Internet y motivos de compra |
| FactResellerSales | 60.855 | 27 | Líneas de pedido del canal de revendedores |
| FactInternetSales | 60.398 | 26 | Líneas de pedido del canal Internet |
| FactFinance | 39.409 | 8 | Saldos contables mensuales por cuenta, organización, departamento y escenario |
| FactCurrencyRate | 14.264 | 5 | Tipos de cambio diarios frente al dólar |
| FactSurveyResponse | 2.727 | 8 | Respuestas de encuestas de interés por categorías de producto |
| FactAdditionalInternationalProductDescription | 1.911 | 3 | Descripciones de productos en 64 culturas adicionales |
| FactSalesQuota | 163 | 7 | Cuotas trimestrales de venta por vendedor |
| FactCallCenter | 120 | 14 | Operación diaria del centro de llamadas por turno |

Las auxiliares son AdventureWorksDWBuildVersion (1 fila, versión del ejemplo), DatabaseLog (96 eventos DDL de la construcción de la base), NewFactCurrencyRate (50 filas de preparación o staging usadas en tutoriales de Integration Services), ProspectiveBuyer (2.059 clientes potenciales con el perfil demográfico de DimCustomer, para aplicar modelos de minería) y sysdiagrams (9 diagramas internos de Management Studio).

La tabla siguiente resume las convenciones de diseño de la bodega.

| Convención | Descripción | Ejemplos |
|--------|-----------------|-----------|
| Prefijos Dim y Fact | Identifican el papel de cada tabla en el modelo dimensional | DimProduct, FactInternetSales |
| Llaves subrogadas (sufijo Key) | Enteros generados en la bodega, casi siempre columnas identity. Desacoplan la bodega de los identificadores del OLTP, permiten conservar versiones de una entidad y miembros desconocidos, y compactan las llaves foráneas de los hechos | CustomerKey, ProductKey; DateKey usa un entero con formato AAAAMMDD |
| Llaves alternas (sufijo AlternateKey) | Conservan el identificador natural del sistema fuente, con frecuencia protegido por una restricción de unicidad (prefijo AK) | ProductAlternateKey (BK-M82S-38), CurrencyAlternateKey (ISO 4217), CustomerAlternateKey (AW00011000), FullDateAlternateKey |
| Llaves de rol | Cuando una dimensión se usa varias veces en un hecho, la llave foránea antepone el rol | OrderDateKey, DueDateKey, ShipDateKey |
| Atributos multilingües | Versiones English, Spanish y French de nombres de días, meses, productos, categorías, promociones, países, educación y ocupación; DimProduct añade descripciones en nueve idiomas | EnglishMonthName, SpanishProductName, FrenchPromotionType |
| Miembros por defecto | Filas especiales que evitan llaves foráneas nulas en los hechos | DimSalesTerritory fila 11 (NA), DimPromotion "No Discount" |
| Nulabilidad | Las llaves foráneas de los hechos son NOT NULL; la mayoría de atributos de dimensión admiten nulos | Todas las medidas de FactInternetSales son NN |
| Sin objetos operacionales | No hay columnas de auditoría, restricciones CHECK, procedimientos ni triggers | El OLTP sí tiene rowguid y ModifiedDate |

Estas convenciones obedecen a que la bodega fue concebida como fuente del cubo multidimensional de Analysis Services.

## 4. Diagrama del modelo dimensional

La Figura 1 presenta el modelo en su nivel más alto: hechos, dimensiones y relaciones declaradas.

![Figura 1. Bus de hechos (naranja) y dimensiones (azul) de AdventureWorksDW2025; las líneas continuas son llaves foráneas de hechos a dimensiones y las punteadas, llaves foráneas entre dimensiones.](../diagrams/dw_00_bus_hechos_dimensiones.png)

El diagrama se lee de izquierda a derecha: los hechos con su número de filas y, a la derecha, las dimensiones. Cada línea continua es una llave foránea de un hecho hacia una dimensión: las líneas que salen de un hecho muestran cuántas dimensiones lo describen (FactResellerSales, con nueve llaves hacia siete dimensiones, es el más conectado) y las que llegan a una dimensión, cuántos procesos la comparten (DimDate recibe líneas de ocho hechos y es la dimensión más conformada). Las líneas punteadas unen dimensiones entre sí: entre dimensiones distintas indican normalización tipo copo de nieve (DimProduct hacia DimProductSubcategory y esta hacia DimProductCategory; DimCustomer y DimReseller hacia DimGeography y esta hacia DimSalesTerritory; DimEmployee hacia DimSalesTerritory; DimOrganization hacia DimCurrency) y, como bucle sobre una misma dimensión, una jerarquía padre-hijo con llave foránea recursiva (DimAccount, DimDepartmentGroup, DimOrganization y DimEmployee). Dos casos particulares: FactInternetSalesReason se une con línea continua a otra tabla de hechos, FactInternetSales, porque es una tabla puente que hereda la llave del pedido; y FactAdditionalInternationalProductDescription aparece aislada porque no declara llaves foráneas, aunque su ProductKey se corresponde con DimProduct.

En un esquema estrella puro cada tabla de hechos se une directamente a dimensiones planas y desnormalizadas, que contienen todos sus atributos jerárquicos en la misma fila: el modelo es simple, exige una sola unión por dimensión y las herramientas de consulta lo optimizan bien. En un copo de nieve las dimensiones se normalizan en tablas satélite (la categoría se separa del producto), lo que ahorra algo de espacio y facilita mantener las jerarquías a costa de más uniones y de un modelo menos intuitivo; Kimball lo desaconseja salvo para tablas satélite pequeñas (outriggers). AdventureWorksDW2025 es en lo esencial un conjunto de estrellas, pues todos los hechos apuntan directamente a sus dimensiones, pero incorpora ramas de copo de nieve deliberadas en las jerarquías de producto y geografía y una tabla satélite de moneda para las organizaciones, con el fin de ilustrar en Analysis Services cómo se definen dimensiones a partir de varias tablas; esta combinación se conoce como esquema estrella extendido.

Los diagramas de detalle de la sección 8 (Figuras 2 a 9) muestran cada estrella con todas sus columnas: la tabla de hechos al centro y las dimensiones a ambos lados; columnas en negrita cuando participan en alguna llave; la marca NN indica NOT NULL; la columna derecha señala PK o FK; las aristas van del hijo al padre con una pata de gallo en el extremo "muchos" (la tabla de hechos); y las aristas punteadas son relaciones entre dimensiones. El modelo completo con las 31 tablas se adjunta en diagrams/dw_99_completo.pdf y dw_99_completo.svg; por su tamaño no se incrusta.

## 5. Procesos de negocio que soporta la bodega

En la metodología de Kimball el primer paso del diseño es seleccionar el proceso de negocio que se quiere medir; cada proceso se materializa en una tabla de hechos con una granularidad declarada (qué representa cada fila), de modo que, a la inversa, las tablas de hechos revelan los procesos que la bodega soporta. Los hechos transaccionales registran eventos individuales; los de tipo snapshot periódico, el estado de algo al cierre de un periodo regular.

| Proceso de negocio | Tabla de hechos | Granularidad (una fila por...) | Tipo de hecho | Dimensiones |
|--------|--------|----------|-------|-----------|
| Ventas por Internet | FactInternetSales | Línea de pedido de venta en línea | Transaccional | Product, Date (3 roles), Customer, Promotion, Currency, SalesTerritory |
| Ventas por revendedores | FactResellerSales | Línea de pedido de venta a una tienda | Transaccional | Product, Date (3 roles), Reseller, Employee, Promotion, Currency, SalesTerritory |
| Motivos de compra por Internet | FactInternetSalesReason | Combinación de línea de pedido y motivo | Puente, sin medidas | SalesReason, más las de FactInternetSales |
| Cuotas de venta de la fuerza comercial | FactSalesQuota | Vendedor y trimestre | Snapshot periódico trimestral | Employee, Date |
| Finanzas y contabilidad | FactFinance | Cuenta, organización, grupo de departamento, escenario y mes | Snapshot periódico mensual | Account, Organization, DepartmentGroup, Scenario, Date |
| Inventario de productos | FactProductInventory | Producto y día | Snapshot periódico diario | Product, Date |
| Tipos de cambio | FactCurrencyRate | Moneda y día | Snapshot periódico diario | Currency, Date |
| Operación del centro de llamadas | FactCallCenter | Día y turno | Snapshot periódico por turno | Date |
| Encuestas a clientes | FactSurveyResponse | Cliente, fecha y subcategoría de interés | Transaccional, sin medidas | Customer, Date |

Ventas por Internet. Es el proceso central: 60.398 líneas de 27.659 pedidos en línea de 18.484 clientes individuales, entre diciembre de 2010 y enero de 2014, por cerca de 29,4 millones de dólares. Cada línea conserva cantidad, precio, descuento, costo, impuesto y flete, base del análisis de ingresos y márgenes por producto, cliente, geografía, promoción, moneda y fecha.

Ventas por revendedores. Es el canal mayorista: 60.855 líneas de 3.796 pedidos de 635 tiendas, atendidos por 17 vendedores, por cerca de 80,5 millones de dólares. Su estructura es idéntica a la anterior, salvo que el cliente es un revendedor e interviene un empleado de ventas, lo que habilita el análisis de desempeño comercial.

Motivos de compra por Internet. Un cliente puede declarar varios motivos al comprar (precio, promoción, publicidad, calidad); esta relación muchos a muchos se resuelve con la tabla puente FactInternetSalesReason, que asocia 53.969 líneas de pedido con uno o más de los diez motivos de DimSalesReason.

Cuotas de venta. FactSalesQuota guarda 163 metas trimestrales de los 17 vendedores entre el último trimestre de 2010 y el tercero de 2013, base para medir el cumplimiento frente a las ventas por revendedores.

Finanzas y contabilidad. FactFinance contiene 39.409 saldos mensuales de 71 cuentas para 9 organizaciones y 7 grupos de departamento en los escenarios Actual y Budget (Forecast existe en la dimensión sin filas), lo que soporta la comparación entre presupuesto y ejecución real en la jerarquía contable.

Inventario de productos. FactProductInventory es un snapshot diario completo: una fila por cada una de las 606 versiones de producto y cada uno de los 1.281 días entre el 28 de diciembre de 2010 y el 30 de junio de 2014 (606 por 1.281 es igual a 776.286), con entradas, salidas, existencia y costo unitario.

Tipos de cambio. FactCurrencyRate registra para 14 monedas y 1.158 días la tasa promedio y la de cierre frente al dólar, lo que permite convertir las ventas en distintas monedas a una moneda de reporte común.

Operación del centro de llamadas. FactCallCenter resume la operación por día y turno (AM, PM1, PM2 y midnight) durante los 30 días de mayo de 2014: operadores, llamadas, respuestas automáticas, pedidos, incidencias y nivel de servicio.

Encuestas a clientes. FactSurveyResponse contiene 2.727 respuestas de 1.656 clientes entre febrero y abril de 2012; cada fila indica una subcategoría de producto de interés. FactAdditionalInternationalProductDescription no representa un proceso pese a su prefijo: es una tabla de atributos multilingües de producto (sección 8.10).

## 6. Datamarts

Un datamart es un subconjunto de la bodega orientado a un área temática o proceso de negocio concreto, con sus tablas de hechos y las dimensiones que las describen. En la arquitectura de bus de Kimball los datamarts no son bases aisladas sino estrellas que comparten dimensiones conformadas, de modo que las medidas de distintos procesos pueden compararse a través de ellas (ventas frente a cuotas por vendedor y trimestre, ventas frente a inventario por producto y día). Agrupando los hechos por área temática se identifican seis datamarts.

| Datamart | Tablas de hechos | Dimensiones propias | Dimensiones conformadas compartidas |
|-------|----------|----------|----------|
| Ventas | FactInternetSales, FactResellerSales, FactSalesQuota, FactInternetSalesReason | DimCustomer, DimReseller, DimEmployee, DimPromotion, DimSalesReason, DimGeography | DimDate, DimProduct (con subcategoría y categoría), DimCurrency, DimSalesTerritory |
| Financiero | FactFinance | DimAccount, DimOrganization, DimDepartmentGroup, DimScenario | DimDate, DimCurrency (a través de DimOrganization) |
| Inventario | FactProductInventory | Ninguna | DimDate, DimProduct |
| Servicio al cliente (centro de llamadas) | FactCallCenter | Ninguna (turno y tipo de jornada como atributos del hecho) | DimDate |
| Marketing y clientes | FactSurveyResponse, ProspectiveBuyer, vistas vTargetMail y vDMPrep | DimCustomer, DimGeography | DimDate, DimProductCategory, DimProductSubcategory |
| Tipos de cambio | FactCurrencyRate | Ninguna | DimDate, DimCurrency |

El datamart de ventas es el más rico: reúne los dos canales, las cuotas y los motivos de compra, y sus dimensiones conformadas permiten, por ejemplo, sumar las ventas de ambos canales por producto y mes en una sola consulta. El financiero es independiente en sus dimensiones de negocio, pero se integra con el resto mediante DimDate y DimCurrency. El de tipos de cambio no responde a una pregunta propia sino que da soporte al de ventas, cuyos importes están en la moneda original de cada pedido. La misma organización se observa en el cubo de ejemplo "Adventure Works" de Analysis Services, construido sobre esta bodega, donde los datamarts aparecen como grupos de medida (Internet Sales, Reseller Sales, Sales Targets, Exchange Rates, Financial Reporting, Sales Reasons) unidos por las dimensiones compartidas Date, Product y Currency.

La matriz de bus dimensional, propuesta por Kimball para documentar esta integración, tiene una fila por tabla de hechos y una columna por dimensión; la marca en la intersección indica que el hecho usa la dimensión. Los encabezados abrevian los nombres según la tabla de siglas que sigue.

| Tabla de hechos | Ac | Cu | Cs | Dt | Dg | Em | Ge | Or | Pr | PC | PS | Pm | Re | SR | ST | Sc |
|--------------------------------|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|
| FactInternetSales |  | X | X | X3 |  |  | o |  | X | o | o | X |  | o | X |  |
| FactResellerSales |  | X |  | X3 |  | X | o |  | X | o | o | X | X |  | X |  |
| FactInternetSalesReason |  | o | o | o |  |  |  |  | o |  |  | o |  | X | o |  |
| FactSalesQuota |  |  |  | X |  | X |  |  |  |  |  |  |  |  | o |  |
| FactFinance | X | o |  | X | X |  |  | X |  |  |  |  |  |  |  | X |
| FactProductInventory |  |  |  | X |  |  |  |  | X | o | o |  |  |  |  |  |
| FactCurrencyRate |  | X |  | X |  |  |  |  |  |  |  |  |  |  |  |  |
| FactCallCenter |  |  |  | X |  |  |  |  |  |  |  |  |  |  |  |  |
| FactSurveyResponse |  |  | X | X |  |  | o |  |  | d | d |  |  |  |  |  |
| FactAdditionalInternationalProductDescription |  |  |  |  |  |  |  |  | d |  |  |  |  |  |  |  |

| Sigla | Dimensión | Sigla | Dimensión |
|---|------|---|------|
| Ac | DimAccount | Pr | DimProduct |
| Cu | DimCurrency | PC | DimProductCategory |
| Cs | DimCustomer | PS | DimProductSubcategory |
| Dt | DimDate | Pm | DimPromotion |
| Dg | DimDepartmentGroup | Re | DimReseller |
| Em | DimEmployee | SR | DimSalesReason |
| Ge | DimGeography | ST | DimSalesTerritory |
| Or | DimOrganization | Sc | DimScenario |

Marcas: X, llave foránea declarada; X3, tres llaves foráneas hacia la misma dimensión (roles de fecha de pedido, vencimiento y envío); o, dimensión alcanzable indirectamente a través de otra dimensión (copo de nieve) o de la tabla puente; d, llave presente en el hecho sin llave foránea declarada. La columna Dt confirma que DimDate es la dimensión conformada por excelencia (nueve de los diez hechos); le siguen DimProduct y DimCurrency (tres hechos cada una) y DimSalesTerritory y DimCustomer (dos). Un ETL debe construir estas cinco dimensiones con especial cuidado, porque cualquier inconsistencia rompería la comparabilidad entre datamarts.

## 7. Dimensiones

Cada dimensión se describe con sus llaves subrogada y alterna, volumen, atributos principales, jerarquías, tipo de dimensión lentamente cambiante (SCD), hechos a los que sirve y papel en el modelo; el detalle columna a columna está en el Anexo A.

### 7.1 DimAccount

| Aspecto | Descripción |
|-----|------------------|
| Llaves | Subrogada AccountKey (int, identity); alterna AccountCodeAlternateKey (código de cuenta) |
| Volumen | 99 filas, 10 columnas |
| Atributos principales | AccountDescription, AccountType (Assets, Liabilities, Revenue, Expenditures, Balances, Flow, Statistical), Operator (+, - o ~), ValueType (Currency o Units), CustomMembers y CustomMemberOptions |
| Jerarquías | Padre-hijo mediante ParentAccountKey, con tres raíces: Balance Sheet, Net Income y Statistical Accounts |
| SCD | Tipo 1 (sin historial) |
| Hechos que sirve | FactFinance |
| Clasificación | Dimensión padre-hijo, exclusiva del datamart financiero |

Modela el plan de cuentas como un árbol de profundidad variable: Operator indica cómo se agrega el saldo de cada cuenta en su cuenta padre (sumar, restar o no agregar), el operador unario de Analysis Services, y CustomMembers guarda expresiones MDX para cuentas calculadas.

### 7.2 DimCurrency

| Aspecto | Descripción |
|-----|------------------|
| Llaves | Subrogada CurrencyKey (int, identity); alterna CurrencyAlternateKey (código ISO 4217 de tres letras) |
| Volumen | 105 filas, 3 columnas |
| Atributos principales | CurrencyName |
| Jerarquías | Ninguna |
| SCD | Tipo 1 |
| Hechos que sirve | FactInternetSales, FactResellerSales, FactCurrencyRate; también DimOrganization |
| Clasificación | Dimensión conformada; tabla satélite de DimOrganization |

Es la dimensión más sencilla y una de las más compartidas; sus 105 monedas coinciden con Sales.Currency del OLTP.

### 7.3 DimCustomer

| Aspecto | Descripción |
|-----|------------------|
| Llaves | Subrogada CustomerKey (int, identity); alterna CustomerAlternateKey (número de cuenta, por ejemplo AW00011000) |
| Volumen | 18.484 filas, 29 columnas |
| Atributos principales | Nombre completo, Title, BirthDate, MaritalStatus, Gender, EmailAddress, Phone, dirección, YearlyIncome, TotalChildren, NumberChildrenAtHome, Education y Occupation (inglés, español y francés), HouseOwnerFlag, NumberCarsOwned, CommuteDistance, DateFirstPurchase |
| Jerarquías | Geográfica a través de GeographyKey (copo de nieve hacia DimGeography y DimSalesTerritory) |
| SCD | Tipo 1 |
| Hechos que sirve | FactInternetSales, FactSurveyResponse |
| Clasificación | Dimensión de cliente individual con atributos demográficos; copo de nieve |

Contiene solo a los clientes individuales del canal Internet (todos con al menos una compra en línea); las tiendas se modelan aparte en DimReseller. Su riqueza demográfica es la base de las vistas de minería vTargetMail y vDMPrep.

### 7.4 DimDate

| Aspecto | Descripción |
|-----|------------------|
| Llaves | Subrogada DateKey (int con formato AAAAMMDD, no identity); alterna FullDateAlternateKey (tipo date) |
| Volumen | 3.652 filas, 19 columnas (del 1 de enero de 2005 al 31 de diciembre de 2014) |
| Atributos principales | DayNumberOfWeek, DayNameOfWeek (tres idiomas), DayNumberOfMonth, DayNumberOfYear, WeekNumberOfYear, MonthName (tres idiomas), MonthNumberOfYear, CalendarQuarter, CalendarYear, CalendarSemester, FiscalQuarter, FiscalYear, FiscalSemester |
| Jerarquías | Calendario (año, semestre, trimestre, mes, día) y fiscal (año, semestre, trimestre); el año fiscal comienza el 1 de julio |
| SCD | No aplica (dimensión generada, estática) |
| Hechos que sirve | Todos salvo FactAdditionalInternationalProductDescription |
| Clasificación | Dimensión conformada y de rol (fecha de pedido, de vencimiento y de envío en las ventas) |

Es la única dimensión sin columna identity: su llave AAAAMMDD facilita el particionamiento y la lectura directa. Los hechos solo cubren de finales de 2010 a mediados de 2014, así que la mayor parte del calendario está vacía, algo habitual en dimensiones de fecha generadas por adelantado.

### 7.5 DimDepartmentGroup

| Aspecto | Descripción |
|-----|------------------|
| Llaves | Subrogada DepartmentGroupKey (int, identity); sin llave alterna |
| Volumen | 7 filas, 3 columnas |
| Atributos principales | DepartmentGroupName |
| Jerarquías | Padre-hijo mediante ParentDepartmentGroupKey: la raíz Corporate agrupa seis áreas (Executive General and Administration, Inventory Management, Manufacturing, Quality Assurance, Research and Development, Sales and Marketing) |
| SCD | Tipo 1 |
| Hechos que sirve | FactFinance |
| Clasificación | Dimensión padre-hijo del datamart financiero |

Es una agrupación contable de los departamentos, distinta de los 16 departamentos operativos que aparecen como atributo DepartmentName en DimEmployee.

### 7.6 DimEmployee

| Aspecto | Descripción |
|-----|------------------|
| Llaves | Subrogada EmployeeKey (int, identity); alterna EmployeeNationalIDAlternateKey (documento de identidad) |
| Volumen | 296 filas, 31 columnas |
| Atributos principales | Nombre, Title, HireDate, BirthDate, LoginID, EmailAddress, Phone, MaritalStatus, Gender, contacto de emergencia, SalariedFlag, PayFrequency, BaseRate, VacationHours, SickLeaveHours, DepartmentName, SalesPersonFlag, CurrentFlag, EmployeePhoto |
| Jerarquías | Organigrama padre-hijo mediante ParentEmployeeKey (una sola raíz, el director general); territorio mediante SalesTerritoryKey |
| SCD | Tipo 2: StartDate, EndDate y Status; 296 filas para 290 empleados (6 versiones cerradas) |
| Hechos que sirve | FactResellerSales (vendedor), FactSalesQuota |
| Clasificación | Dimensión padre-hijo con versiones históricas; copo de nieve hacia DimSalesTerritory |

Solo 17 filas tienen SalesPersonFlag activo y son las que aparecen en ventas y cuotas; el resto soporta el organigrama completo. Las seis filas con EndDate corresponden a empleados que cambiaron de departamento, de modo que la versión antigua conserva el departamento con el que se registraron los hechos anteriores.

### 7.7 DimGeography

| Aspecto | Descripción |
|-----|------------------|
| Llaves | Subrogada GeographyKey (int, identity); sin llave alterna explícita (ciudad, estado y código postal actúan como llave natural) |
| Volumen | 655 filas, 11 columnas |
| Atributos principales | City, StateProvinceCode, StateProvinceName, CountryRegionCode, CountryRegionName (tres idiomas), PostalCode, IpAddressLocator |
| Jerarquías | País, estado o provincia, ciudad y código postal; enlace a DimSalesTerritory |
| SCD | Tipo 1 |
| Hechos que sirve | Ninguno directamente; la referencian DimCustomer y DimReseller |
| Clasificación | Tabla satélite compartida (copo de nieve) |

Cubre seis países: Estados Unidos (376 localidades), Canadá (73), Alemania (65), Reino Unido (53), Francia (48) y Australia (40). Compartirla entre clientes y revendedores garantiza una misma jerarquía territorial para ambos canales.

### 7.8 DimOrganization

| Aspecto | Descripción |
|-----|------------------|
| Llaves | Subrogada OrganizationKey (int, identity); sin llave alterna |
| Volumen | 14 filas, 5 columnas |
| Atributos principales | OrganizationName, PercentageOfOwnership, CurrencyKey (moneda de reporte de la unidad) |
| Jerarquías | Padre-hijo mediante ParentOrganizationKey: AdventureWorks Cycle agrupa North America Operations, European Operations y Pacific Operations, que a su vez agrupan divisiones y países |
| SCD | Tipo 1 |
| Hechos que sirve | FactFinance |
| Clasificación | Dimensión padre-hijo; copo de nieve hacia DimCurrency |

El porcentaje de propiedad (100, 75, 50 o 25 por ciento) y la moneda local de cada unidad permiten consolidar estados financieros ponderando la participación y convirtiendo importes.

### 7.9 DimProduct

| Aspecto | Descripción |
|-----|------------------|
| Llaves | Subrogada ProductKey (int, identity); alterna ProductAlternateKey (número de producto), con restricción única sobre (ProductAlternateKey, StartDate) |
| Volumen | 606 filas, 36 columnas |
| Atributos principales | ProductName (tres idiomas), descripciones en nueve idiomas, StandardCost, ListPrice, DealerPrice, Color, Size, SizeRange, Weight, ProductLine, Class, Style, ModelName, DaysToManufacture, SafetyStockLevel, ReorderPoint, FinishedGoodsFlag, LargePhoto |
| Jerarquías | Producto, subcategoría y categoría mediante ProductSubcategoryKey (copo de nieve); modelo mediante ModelName |
| SCD | Tipo 2: StartDate, EndDate y Status; 606 filas para 504 productos del OLTP (427 con una versión, 52 con dos y 25 con tres; 406 vigentes) |
| Hechos que sirve | FactInternetSales, FactResellerSales, FactProductInventory |
| Clasificación | Dimensión conformada, con versiones históricas y copo de nieve |

Es la dimensión más ancha y el ejemplo más claro de SCD tipo 2: cuando cambia el costo estándar o el precio de lista se cierra la versión anterior con EndDate y se crea una fila nueva con otra llave subrogada, de modo que cada hecho apunta a la versión vigente en su momento. Las 209 filas sin subcategoría son componentes y materias primas no vendibles (FinishedGoodsFlag en cero) que sí tienen inventario.

### 7.10 DimProductCategory

| Aspecto | Descripción |
|-----|------------------|
| Llaves | Subrogada ProductCategoryKey (int, identity); alterna ProductCategoryAlternateKey (única) |
| Volumen | 4 filas, 5 columnas |
| Atributos principales | ProductCategoryName en inglés, español y francés (Bikes, Components, Clothing, Accessories) |
| Jerarquías | Nivel superior de la jerarquía de producto |
| SCD | Tipo 1 |
| Hechos que sirve | Ninguno directamente (a través de DimProductSubcategory y DimProduct); FactSurveyResponse copia su llave y nombre |
| Clasificación | Tabla satélite del copo de nieve de producto |

### 7.11 DimProductSubcategory

| Aspecto | Descripción |
|-----|------------------|
| Llaves | Subrogada ProductSubcategoryKey (int, identity); alterna ProductSubcategoryAlternateKey (única) |
| Volumen | 37 filas, 6 columnas |
| Atributos principales | ProductSubcategoryName en tres idiomas; ProductCategoryKey |
| Jerarquías | Nivel intermedio de la jerarquía de producto |
| SCD | Tipo 1 |
| Hechos que sirve | Ninguno directamente; FactSurveyResponse copia su llave y nombre |
| Clasificación | Tabla satélite del copo de nieve de producto |

Ambas replican Production.ProductCategory y Production.ProductSubcategory del OLTP; en una estrella estricta sus atributos serían columnas de DimProduct, y mantenerlas separadas ilustra el copo de nieve y facilita las traducciones.

### 7.12 DimPromotion

| Aspecto | Descripción |
|-----|------------------|
| Llaves | Subrogada PromotionKey (int, identity); alterna PromotionAlternateKey (identificador de oferta especial, única) |
| Volumen | 16 filas, 16 columnas |
| Atributos principales | PromotionName, PromotionType y PromotionCategory (tres idiomas cada uno), DiscountPct, StartDate, EndDate, MinQty, MaxQty |
| Jerarquías | Categoría (Customer, Reseller, No Discount) y tipo (Volume Discount, Seasonal Discount, Excess Inventory, New Product, Discontinued Product) |
| SCD | Tipo 1 |
| Hechos que sirve | FactInternetSales, FactResellerSales |
| Clasificación | Dimensión conformada entre los dos canales de venta |

La fila "No Discount" actúa como miembro por defecto: la usan el 96 por ciento de las líneas de venta por Internet, lo que evita llaves foráneas nulas en los hechos.

### 7.13 DimReseller

| Aspecto | Descripción |
|-----|------------------|
| Llaves | Subrogada ResellerKey (int, identity); alterna ResellerAlternateKey (número de cuenta de la tienda, única) |
| Volumen | 701 filas, 20 columnas |
| Atributos principales | ResellerName, BusinessType (Specialty Bike Shop, Value Added Reseller, Warehouse), NumberEmployees, OrderFrequency, OrderMonth, FirstOrderYear, LastOrderYear, ProductLine, AnnualSales, AnnualRevenue, BankName, MinPaymentType, MinPaymentAmount, YearOpened, dirección y teléfono |
| Jerarquías | Geográfica a través de GeographyKey |
| SCD | Tipo 1 |
| Hechos que sirve | FactResellerSales |
| Clasificación | Dimensión de cliente empresarial; copo de nieve hacia DimGeography |

Sus 701 filas coinciden con Sales.Store del OLTP y los tres tipos de negocio están casi igualmente representados (231, 238 y 232 tiendas).

### 7.14 DimSalesReason

| Aspecto | Descripción |
|-----|------------------|
| Llaves | Subrogada SalesReasonKey (int, identity); alterna SalesReasonAlternateKey |
| Volumen | 10 filas, 4 columnas |
| Atributos principales | SalesReasonName (Price, On Promotion, Magazine Advertisement, Television Advertisement, Manufacturer, Review, Demo Event, Sponsorship, Quality, Other), SalesReasonReasonType (Marketing, Promotion, Other) |
| Jerarquías | Tipo de motivo y motivo |
| SCD | Tipo 1 |
| Hechos que sirve | FactInternetSalesReason |
| Clasificación | Dimensión multivaluada, accesible mediante tabla puente |

### 7.15 DimSalesTerritory

| Aspecto | Descripción |
|-----|------------------|
| Llaves | Subrogada SalesTerritoryKey (int, identity); alterna SalesTerritoryAlternateKey (única) |
| Volumen | 11 filas, 6 columnas |
| Atributos principales | SalesTerritoryRegion, SalesTerritoryCountry, SalesTerritoryGroup (North America, Europe, Pacific), SalesTerritoryImage |
| Jerarquías | Grupo, país y región |
| SCD | Tipo 1 |
| Hechos que sirve | FactInternetSales, FactResellerSales; también DimGeography y DimEmployee |
| Clasificación | Dimensión conformada y tabla satélite |

A los diez territorios del OLTP se añade la fila 11 con valor "NA": un miembro desconocido que evita valores nulos en los empleados sin zona comercial, práctica recomendada por Kimball.

### 7.16 DimScenario

| Aspecto | Descripción |
|-----|------------------|
| Llaves | Subrogada ScenarioKey (int, identity); sin llave alterna |
| Volumen | 3 filas, 2 columnas |
| Atributos principales | ScenarioName: Actual, Budget, Forecast |
| Jerarquías | Ninguna |
| SCD | Tipo 1 |
| Hechos que sirve | FactFinance |
| Clasificación | Dimensión de escenario del datamart financiero |

Es pequeña pero determinante: sin ella los importes reales y presupuestados de FactFinance no podrían distinguirse.

## 8. Tablas de hechos

Para cada tabla de hechos se indican granularidad, llaves, dimensiones y medidas, clasificadas por aditividad: una medida aditiva se suma a lo largo de todas las dimensiones (cantidades e importes); una semiaditiva se suma en algunas pero no en otras, típicamente no en el tiempo (saldos y existencias); una no aditiva no se suma en ninguna (precios unitarios, porcentajes, tasas), aunque puede promediarse o recalcularse a partir de medidas aditivas.

### 8.1 FactInternetSales

| Aspecto | Descripción |
|-----|------------------|
| Granularidad | Una fila por línea de pedido de venta realizado en línea |
| Llave primaria | (SalesOrderNumber, SalesOrderLineNumber): dimensión degenerada, pues el número de pedido no tiene tabla de dimensión propia |
| Llaves foráneas | ProductKey, CustomerKey, PromotionKey, CurrencyKey, SalesTerritoryKey y las tres llaves de rol OrderDateKey, DueDateKey y ShipDateKey (8 llaves hacia 7 dimensiones) |
| Volumen y periodo | 60.398 filas; 27.659 pedidos, 18.484 clientes, 158 productos y 6 monedas; del 29 de diciembre de 2010 al 28 de enero de 2014 |
| Tipo | Transaccional; todas las medidas NOT NULL |
| Otras columnas | Atributos degenerados RevisionNumber, CarrierTrackingNumber y CustomerPONumber; copias datetime OrderDate, DueDate y ShipDate |

| Medida | Tipo | Significado | Aditividad |
|------------|------|--------------|----------|
| OrderQuantity | smallint | Unidades vendidas | Aditiva |
| UnitPrice | money | Precio unitario de venta | No aditiva |
| ExtendedAmount | money | Cantidad por precio unitario | Aditiva |
| UnitPriceDiscountPct | float | Porcentaje de descuento aplicado | No aditiva |
| DiscountAmount | float | Importe del descuento | Aditiva |
| ProductStandardCost | money | Costo estándar unitario | No aditiva |
| TotalProductCost | money | Costo total de la línea | Aditiva |
| SalesAmount | money | Importe neto de la venta | Aditiva |
| TaxAmt | money | Impuesto | Aditiva |
| Freight | money | Flete | Aditiva |

La estrella (Figura 2) permite calcular el margen bruto (SalesAmount menos TotalProductCost) por categoría de producto, perfil del cliente, promoción o país, en cualquier corte temporal de las tres fechas.

![Figura 2. Esquema estrella de FactInternetSales con sus siete dimensiones y las tablas satélite DimProductSubcategory y DimGeography.](../diagrams/dw_05_estrella_FactInternetSales.png){height=85%}

### 8.2 FactResellerSales

| Aspecto | Descripción |
|-----|------------------|
| Granularidad | Una fila por línea de pedido de venta a una tienda revendedora |
| Llave primaria | (SalesOrderNumber, SalesOrderLineNumber), dimensión degenerada |
| Llaves foráneas | ProductKey, ResellerKey, EmployeeKey, PromotionKey, CurrencyKey, SalesTerritoryKey y las tres llaves de rol de fecha (9 llaves hacia 8 dimensiones) |
| Volumen y periodo | 60.855 filas; 3.796 pedidos, 635 tiendas y 17 vendedores; del 29 de diciembre de 2010 al 29 de noviembre de 2013 |
| Tipo | Transaccional; medidas declaradas nulables, aunque sin nulos en los datos |
| Medidas | Las mismas diez de FactInternetSales, con igual significado y aditividad |

Comparte con FactInternetSales medidas, atributos degenerados, fechas de rol y las dimensiones de producto, promoción, moneda y territorio; se diferencia en que el comprador es un revendedor e interviene el vendedor responsable. Gracias a las dimensiones conformadas, ambos hechos pueden consolidarse en una vista de ventas totales (Figura 3).

![Figura 3. Esquema estrella de FactResellerSales, con DimReseller y DimEmployee en lugar de DimCustomer.](../diagrams/dw_08_estrella_FactResellerSales.png){height=85%}

### 8.3 FactInternetSalesReason

| Aspecto | Descripción |
|-----|------------------|
| Granularidad | Una fila por combinación de línea de pedido por Internet y motivo de compra |
| Llave primaria | (SalesOrderNumber, SalesOrderLineNumber, SalesReasonKey) |
| Llaves foráneas | Compuesta hacia FactInternetSales y simple hacia DimSalesReason |
| Volumen | 64.515 filas que cubren 53.969 de las 60.398 líneas de venta y 23.012 pedidos |
| Tipo | Tabla puente sin medidas (factless fact table) para la relación muchos a muchos entre ventas y motivos |

El análisis típico consiste en contar líneas o sumar el importe asociado por motivo, sin duplicar importes cuando una línea tiene varios motivos. Su diagrama (dw_06_estrella_FactInternetSalesReason) la muestra unida a DimSalesReason y a FactInternetSales.

### 8.4 FactSalesQuota

| Aspecto | Descripción |
|-----|------------------|
| Granularidad | Una fila por vendedor y trimestre |
| Llave primaria | SalesQuotaKey (int, identity), subrogada |
| Llaves foráneas | EmployeeKey, DateKey (primer día del trimestre) |
| Volumen y periodo | 163 filas para 17 vendedores, del cuarto trimestre de 2010 al tercero de 2013 |
| Tipo | Snapshot periódico trimestral |
| Medidas | SalesAmountQuota (money): meta de ventas del trimestre, aditiva entre vendedores y entre trimestres (la cuota anual es la suma de las trimestrales) |
| Otras columnas | CalendarYear y CalendarQuarter repiten información de DimDate; Date copia la fecha |

Comparada con FactResellerSales por vendedor y trimestre permite calcular el cumplimiento de metas (Figura 4).

![Figura 4. Esquema estrella de FactSalesQuota con DimEmployee, DimDate y la tabla satélite DimSalesTerritory.](../diagrams/dw_09_estrella_FactSalesQuota.png)

### 8.5 FactFinance

| Aspecto | Descripción |
|-----|------------------|
| Granularidad | Una fila por cuenta contable, organización, grupo de departamento, escenario y fecha de cierre mensual |
| Llave primaria | Ninguna declarada: FinanceKey es identity pero la tabla es un montón (heap) sin índices |
| Llaves foráneas | DateKey, OrganizationKey, DepartmentGroupKey, ScenarioKey, AccountKey |
| Volumen y periodo | 39.409 filas en 39 fechas de cierre entre diciembre de 2010 y diciembre de 2013; 34.563 del escenario Actual y 4.846 de Budget; 71 cuentas, 9 organizaciones y 7 grupos |
| Tipo | Snapshot periódico mensual |
| Medidas | Amount (float): aditiva en el tiempo para cuentas de resultados (ingresos y gastos) y semiaditiva para cuentas de balance (activos y pasivos), cuyo saldo anual es el último mensual y no la suma; entre cuentas debe agregarse según el operador unario de DimAccount |

La ausencia de llave primaria muestra que en una bodega la unicidad de los hechos no siempre se hace cumplir en el motor sino en el proceso de carga (Figura 5).

![Figura 5. Esquema estrella de FactFinance con las cuatro dimensiones financieras, DimDate y la tabla satélite DimCurrency.](../diagrams/dw_04_estrella_FactFinance.png)

### 8.6 FactProductInventory

| Aspecto | Descripción |
|-----|------------------|
| Granularidad | Una fila por producto y día |
| Llave primaria | (ProductKey, DateKey), ambas foráneas; MovementDate repite la fecha |
| Volumen y periodo | 776.286 filas (74 por ciento de la bodega): 606 versiones de producto por 1.281 días, del 28 de diciembre de 2010 al 30 de junio de 2014, exista o no movimiento |
| Tipo | Snapshot periódico diario |

| Medida | Tipo | Significado | Aditividad |
|------------|------|--------------|----------|
| UnitsIn | int | Unidades que entraron en el día | Aditiva |
| UnitsOut | int | Unidades que salieron en el día | Aditiva |
| UnitsBalance | int | Existencia al cierre del día | Semiaditiva (no se suma en el tiempo) |
| UnitCost | money | Costo unitario vigente | No aditiva |

UnitsBalance es el ejemplo clásico de medida semiaditiva: se suma entre productos para obtener la existencia de una categoría en una fecha, pero no a lo largo de los días, donde se toma el último valor o el promedio. El valor del inventario se obtiene multiplicando UnitsBalance por UnitCost fila a fila antes de agregar (Figura 6).

![Figura 6. Esquema estrella de FactProductInventory con DimProduct, DimDate y la tabla satélite DimProductSubcategory.](../diagrams/dw_07_estrella_FactProductInventory.png)

### 8.7 FactCurrencyRate

| Aspecto | Descripción |
|-----|------------------|
| Granularidad | Una fila por moneda y día |
| Llave primaria | (CurrencyKey, DateKey), ambas foráneas; Date repite la fecha |
| Volumen y periodo | 14.264 filas para 14 monedas y 1.158 días, de diciembre de 2010 a febrero de 2014 |
| Tipo | Snapshot periódico diario |
| Medidas | AverageRate (tasa promedio del día) y EndOfDayRate (tasa de cierre), ambas float y no aditivas: unidades de la moneda por dólar estadounidense, utilizables como factor de conversión o promediables |

Su función es permitir que los importes de ambos hechos de ventas, expresados en la moneda de cada pedido, se conviertan a una moneda común uniendo por CurrencyKey y OrderDateKey (Figura 7). La tabla auxiliar NewFactCurrencyRate (50 filas con moneda y fecha como texto y DateKey vacío) es un ejemplo de datos sin transformar usado en tutoriales de Integration Services.

![Figura 7. Esquema estrella de FactCurrencyRate con DimCurrency y DimDate.](../diagrams/dw_03_estrella_FactCurrencyRate.png)

### 8.8 FactCallCenter

| Aspecto | Descripción |
|-----|------------------|
| Granularidad | Una fila por día y turno del centro de llamadas |
| Llave primaria | FactCallCenterID (int, identity); restricción única sobre (DateKey, Shift) que garantiza la granularidad |
| Llaves foráneas | DateKey (única dimensión) |
| Volumen y periodo | 120 filas: 30 días de mayo de 2014 por cuatro turnos |
| Tipo | Snapshot periódico por turno |
| Otras columnas | Shift (AM, PM1, PM2, midnight) y WageType (weekday, holiday), atributos de baja cardinalidad almacenados en el hecho a modo de dimensiones degeneradas de texto |

| Medida | Tipo | Significado | Aditividad |
|------------|------|--------------|----------|
| LevelOneOperators, LevelTwoOperators, TotalOperators | smallint | Operadores de cada nivel en el turno | Semiaditivas (dotación, no se suma en el tiempo) |
| Calls | int | Llamadas recibidas | Aditiva |
| AutomaticResponses | int | Llamadas atendidas por respuesta automática | Aditiva |
| Orders | int | Pedidos tomados | Aditiva |
| IssuesRaised | smallint | Incidencias abiertas | Aditiva |
| AverageTimePerIssue | smallint | Tiempo promedio por incidencia | No aditiva |
| ServiceGrade | float | Nivel de servicio (proporción de llamadas abandonadas) | No aditiva |

![Figura 8. Esquema estrella de FactCallCenter, con DimDate como única dimensión.](../diagrams/dw_02_estrella_FactCallCenter.png)

### 8.9 FactSurveyResponse

| Aspecto | Descripción |
|-----|------------------|
| Granularidad | Una fila por cliente, fecha de respuesta y subcategoría de producto de interés |
| Llave primaria | SurveyResponseKey (int, identity) |
| Llaves foráneas | DateKey, CustomerKey |
| Volumen y periodo | 2.727 filas de 1.656 clientes en 59 fechas, de febrero a abril de 2012, sobre 2 categorías y 20 subcategorías |
| Tipo | Transaccional sin medidas; el análisis consiste en contar respuestas |
| Otras columnas | ProductCategoryKey, EnglishProductCategoryName, ProductSubcategoryKey y EnglishProductSubcategoryName copian la jerarquía de producto sin llave foránea declarada (desnormalización deliberada) |

Su estrella (Figura 9) sirve a análisis de marketing como qué perfiles demográficos se interesan por cada línea de producto.

![Figura 9. Esquema estrella de FactSurveyResponse con DimCustomer, DimDate y la tabla satélite DimGeography.](../diagrams/dw_10_estrella_FactSurveyResponse.png)

### 8.10 FactAdditionalInternationalProductDescription

| Aspecto | Descripción |
|-----|------------------|
| Granularidad | Una fila por producto y cultura |
| Llave primaria | (ProductKey, CultureName) |
| Llaves foráneas | Ninguna declarada; ProductKey se corresponde con DimProduct |
| Volumen | 1.911 filas: 64 culturas con alrededor de 30 productos cada una (afrikáans, catalán, hindi, coreano, ruso, zulú, entre otras) |
| Tipo | Sin medidas; única columna adicional ProductDescription (nvarchar(max)) |

Pese al prefijo Fact, desde el modelado dimensional es una tabla satélite de atributos multilingües de DimProduct, no un hecho; su diagrama (dw_01_estrella_FactAdditionalInternationalProductDescription) la muestra aislada por esa razón.

## 9. Otros objetos

La bodega define además cinco vistas y tres funciones escalares, orientadas a preparar datos para los modelos de minería de Analysis Services; no hay procedimientos ni triggers.

La vista vDMPrep es la base de las demás: une FactInternetSales con DimProduct, DimProductSubcategory, DimProductCategory, DimCustomer, DimGeography, DimSalesTerritory y DimDate, y deriva el modelo del producto, la región, la edad del cliente, el grupo de ingresos (Low, Moderate, High), el año calendario y fiscal, el mes, el pedido, la línea, la cantidad y el importe. Sobre ella se construyen vTimeSeries, que agrega cantidades e importes por mes y por combinación de modelo y región para modelos de series de tiempo; vTargetMail, que combina el perfil demográfico de DimCustomer con la bandera BikeBuyer (si el cliente compró una bicicleta), insumo de modelos de clasificación para correo dirigido; y el par vAssocSeqOrders y vAssocSeqLineItems, que exponen los pedidos del año fiscal 2013 como tabla de casos (pedido, cliente, región, grupo de ingresos) y tabla anidada (pedido, línea, modelo) para reglas de asociación y agrupación de secuencias.

Las tres funciones son utilidades de fechas: udfTwoDigitZeroFill convierte un entero menor que 100 en una cadena de dos caracteres rellenada con cero; udfBuildISO8601Date construye un datetime ISO 8601 a partir de año, mes y día, apoyándose en la anterior, y la usa vTimeSeries para fijar la fecha de reporte mensual; udfMinimumDate devuelve la menor de dos fechas. DatabaseLog documenta la construcción de la bodega con 96 eventos DDL (30 CREATE TABLE, 53 ALTER TABLE, 5 CREATE VIEW, 3 CREATE FUNCTION, 4 CREATE INDEX y una propiedad extendida), lo que corrobora que las llaves foráneas se añadieron después de crear las tablas.

## 10. Relación con la base operacional y con las siguientes tareas

La bodega es, en gran medida, una transformación de la base operacional AdventureWorks2025 estudiada en la Tarea 1, y conocer esa correspondencia es indispensable para construir un ETL propio; la tabla siguiente resume el origen de cada tabla.

| Tabla de la bodega | Origen en AdventureWorks2025 (filas) | Transformación principal |
|----------|---------------|---------------|
| DimProduct | Production.Product (504), ProductModel, ProductDescription y ProductModelProductDescriptionCulture, ProductCostHistory y ProductListPriceHistory | Versiones tipo 2 por cambios de costo y precio; nombres traducidos |
| DimProductCategory, DimProductSubcategory | Production.ProductCategory (4), Production.ProductSubcategory (37) | Copia con llaves subrogadas y traducciones |
| DimCustomer | Sales.Customer (19.820) con Person.Person, EmailAddress, PersonPhone y Address vía BusinessEntityAddress | Solo clientes individuales; atributos demográficos extraídos del XML Demographics |
| DimReseller | Sales.Store (701) con Person.Address y su XML Demographics | Perfil comercial de la tienda |
| DimGeography | Person.Address, StateProvince, CountryRegion y Sales.SalesTerritory | Combinaciones distintas de ciudad, estado y código postal |
| DimEmployee | HumanResources.Employee (290), EmployeeDepartmentHistory (296), Department, Person.Person, Sales.SalesPerson | Una versión por periodo de departamento (tipo 2) |
| DimPromotion, DimCurrency, DimSalesReason, DimSalesTerritory | Sales.SpecialOffer (16), Sales.Currency (105), Sales.SalesReason (10), Sales.SalesTerritory (10) | Copia con llaves subrogadas; territorio añade el miembro NA |
| FactInternetSales, FactResellerSales | Sales.SalesOrderHeader (31.465) y SalesOrderDetail (121.317) | Separación por OnlineOrderFlag; llaves naturales sustituidas por subrogadas vigentes en la fecha del pedido |
| FactInternetSalesReason | Sales.SalesOrderHeaderSalesReason (27.647) | Motivos de nivel pedido propagados a cada línea |
| FactSalesQuota, FactCurrencyRate | Sales.SalesPersonQuotaHistory (163), Sales.CurrencyRate (13.532) | Copia con llaves subrogadas |
| FactProductInventory | Production.ProductInventory (1.069) y el historial de transacciones | Expansión a snapshot diario |
| FactFinance, FactCallCenter, FactSurveyResponse, DimAccount, DimOrganization, DimDepartmentGroup, DimScenario, DimDate | Sin equivalente | Datos sintéticos añadidos por Microsoft para el cubo; DimDate se genera por programa |

La suma de líneas de los dos hechos de ventas (121.253) es prácticamente igual a la de Sales.SalesOrderDetail, lo que confirma que la bodega conserva el detalle completo de los pedidos y solo cambia su representación.

Este documento fija la especificación de las tareas siguientes. En la Tarea 3 la bodega completa se migrará a PostgreSQL (base adventureworks_dw) conservando las 31 tablas, sus llaves y el modelo dimensional aquí descrito, y se regenerarán los diagramas sobre la copia migrada para verificar la fidelidad. En la Tarea 4 un ETL propio en Python (pandas, SQLAlchemy y psycopg) poblará en PostgreSQL (base aw_datamart), a partir del OLTP, los datamarts Internet Sales y Reseller Sales con las estrellas de las Figuras 2 y 3 y sus dimensiones conformadas (DimDate, DimProduct con su jerarquía, DimCustomer, DimReseller, DimEmployee, DimPromotion, DimCurrency y DimSalesTerritory), reproduciendo las llaves subrogadas, la fecha de rol y el tratamiento tipo 2 de producto. En la Tarea 5 esos datamarts se explotarán con un tablero (Streamlit y Plotly) de ventas, márgenes y cumplimiento de cuotas. La matriz de bus de la sección 6 indica qué dimensiones deben conformarse para que ambos datamarts sean comparables.

## 11. Conclusiones

La ingeniería inversa del catálogo de AdventureWorksDW2025 permitió reconstruir su modelo dimensional sin depender de documentación externa: 31 tablas en un solo esquema (16 dimensiones, 10 tablas de hechos y 5 auxiliares), 44 llaves foráneas y algo más de un millón de filas. Los diagramas generados a partir de los metadatos muestran una bodega organizada, en lo esencial, como un conjunto de esquemas estrella conectados por dimensiones conformadas, con ramas de copo de nieve deliberadas en las jerarquías de producto y geografía.

La bodega soporta nueve procesos de negocio, cada uno con su tabla de hechos y su granularidad: dos procesos transaccionales de ventas (Internet y revendedores), su extensión de motivos de compra mediante una tabla puente, y seis procesos de snapshot periódico o sin medidas (cuotas, finanzas, inventario, tipos de cambio, centro de llamadas y encuestas), agrupados en seis datamarts integrados por el bus de dimensiones conformadas que encabezan DimDate, DimProduct, DimCurrency, DimSalesTerritory y DimCustomer.

La bodega es un catálogo práctico de las técnicas de Kimball: llaves subrogadas y alternas, dimensiones de rol y degeneradas, dimensiones lentamente cambiantes tipo 2 con versiones verificables (606 filas para 504 productos, 296 para 290 empleados), jerarquías padre-hijo, miembros desconocidos, tablas de hechos sin medidas, medidas aditivas, semiaditivas y no aditivas, y atributos multilingües. También deja ver decisiones discutibles, como la ausencia de llave primaria en FactFinance, las llaves sin restricción de FactSurveyResponse o el prefijo Fact de una tabla de atributos, lecciones útiles para diseñar los datamarts propios de las tareas siguientes.

## Referencias

- Microsoft Learn. AdventureWorks sample databases: instalación y configuración. https://learn.microsoft.com/sql/samples/adventureworks-install-configure
- Microsoft Learn. Tutorial de modelado multidimensional de Analysis Services (Adventure Works). https://learn.microsoft.com/analysis-services/multidimensional-tutorial/multidimensional-modeling-adventure-works-tutorial
- Microsoft Learn. Vistas de catálogo de objetos (sys.tables, sys.columns, sys.foreign_keys). https://learn.microsoft.com/sql/relational-databases/system-catalog-views/object-catalog-views-transact-sql
- Microsoft Learn. Ejecutar SQL Server en contenedores Docker. https://learn.microsoft.com/sql/linux/quickstart-install-connect-docker
- Kimball, R. y Ross, M. (2013). The Data Warehouse Toolkit: The Definitive Guide to Dimensional Modeling (3.ª ed.). Wiley.
- Graphviz. Graph Visualization Software. https://graphviz.org

Anexo A: diccionario de datos completo (generado automáticamente, ver docs/anexos/diccionario_AdventureWorksDW2025.md)

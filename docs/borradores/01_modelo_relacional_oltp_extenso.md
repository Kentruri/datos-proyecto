---
title: "Tarea 1. Modelo relacional de la base de datos operacional AdventureWorks2025"
subtitle: "Introducción a Ciencia de Datos – Universidad del Valle"
author: "Kevin"
date: "Octubre de 2026"
lang: es
---

## 1. Introducción

Adventure Works Cycles es la empresa ficticia que Microsoft utiliza como caso de estudio en sus bases de datos de ejemplo para SQL Server: un fabricante multinacional de bicicletas con sede en Bothell (Washington, Estados Unidos) que diseña y ensambla bicicletas de montaña, de ruta y de paseo, y que comercializa además componentes, ropa y accesorios. Fabrica parte de sus productos, compra el resto a proveedores y vende por dos canales: por internet a clientes individuales, y a través de revendedores (tiendas) atendidos por vendedores propios en diez territorios de Norteamérica, Europa y el Pacífico.

AdventureWorks2025 es la versión más reciente de su base de datos operacional (OLTP, *On-Line Transaction Processing*). Una base OLTP soporta la operación diaria, por lo que su modelo está normalizado, se compone de muchas tablas pequeñas enlazadas por llaves foráneas y aplica reglas de integridad en cada transacción, a diferencia de los datamarts que se construirán después, orientados a responder preguntas de negocio.

El objetivo de esta tarea es obtener el modelo relacional de la base, representarlo en un diagrama relacional y describir en detalle sus esquemas, tablas, relaciones y reglas de negocio como fundamento del proceso ETL posterior. Todo el material se extrajo del catálogo de la base restaurada, de modo que las cifras corresponden exactamente a la instancia del proyecto.

## 2. Obtención de la base de datos y del modelo

### 2.1 Restauración del respaldo en SQL Server 2025 sobre Docker

La base se obtuvo del respaldo AdventureWorks2025.bak publicado por Microsoft. Como el equipo de trabajo es una Mac con Apple Silicon, SQL Server 2025 (edición Developer) corre en un contenedor Docker definido en docker-compose.yml con la imagen mcr.microsoft.com/mssql/server:2025-latest, que solo existe para linux/amd64 y se ejecuta emulada. El script scripts/restore_databases.sh automatiza la restauración: espera al motor, obtiene con RESTORE FILELISTONLY los archivos lógicos del respaldo, ejecuta RESTORE DATABASE ... WITH MOVE y fija el modelo de recuperación SIMPLE. La base quedó con nivel de compatibilidad 170, intercalación SQL_Latin1_General_CP1_CI_AS y unos 336 MB; dbo.AWBuildVersion registra la versión 17.0.1000.3, del 6 de octubre de 2025.

### 2.2 Ingeniería inversa del modelo

El modelo se obtuvo por ingeniería inversa con el script scripts/extract_schema.py (Python 3 y el conector pymssql), que consulta las vistas de catálogo sys.schemas, sys.tables, sys.columns, sys.types, sys.computed_columns, sys.default_constraints, sys.key_constraints, sys.foreign_keys, sys.check_constraints, sys.objects y sys.extended_properties (descripciones MS_Description) y guarda en docs/metadata/AdventureWorks2025.json los esquemas, tablas con descripción y filas, columnas con tipo, nulabilidad, identidad, expresión calculada y valor por defecto, llaves, restricciones, objetos programables y tipos definidos por el usuario. A partir del JSON, scripts/make_data_dictionary.py genera el diccionario de datos (Anexo A) y scripts/make_diagrams.py construye los diagramas en lenguaje DOT con etiquetas HTML (una tabla por nodo, una arista por llave foránea), renderizados con Graphviz a SVG, PDF y PNG.

Un detalle técnico merece mención: los tipos CLR de SQL Server (hierarchyid y geography) no tienen fila propia en sys.types cuando se busca por system_type_id, de modo que una unión interna los omite. El extractor resuelve el tipo con una unión externa y toma el nombre del tipo de usuario cuando no hay tipo de sistema, con lo que las 486 columnas físicas de la base quedan inventariadas, incluidas Employee.OrganizationNode, Document.DocumentNode y ProductDocument.DocumentNode (hierarchyid) y Address.SpatialLocation (geography).

## 3. Visión general de la base de datos

La Tabla 1 resume las cifras globales y la Tabla 2 su distribución por esquema; los conteos de filas provienen de sys.partitions al momento de la extracción (27 de septiembre de 2026).

| Elemento | Cantidad |
|-------------------------------------------------------|---------:|
| Esquemas con tablas | 6 |
| Tablas | 71 |
| Columnas | 486 |
| Filas totales | 760.167 |
| Llaves primarias | 71 |
| Llaves foráneas | 90 |
| Restricciones CHECK | 89 |
| Índices (8 de ellos XML y 3 de texto completo) | 173 |
| Vistas | 20 |
| Procedimientos almacenados | 10 |
| Funciones (10 escalares y 1 de tabla) | 11 |
| Disparadores DML (más 1 disparador DDL de base de datos) | 10 |
| Tipos definidos por el usuario | 6 |

Tabla 1. Cifras globales de AdventureWorks2025.

| Esquema | Tablas | Filas | Columnas | FK | Propósito (descripción oficial del catálogo) |
|----------------|------:|--------:|------:|---:|--------------------------------------------------------|
| Person | 13 | 141.250 | 69 | 14 | Nombres y direcciones de clientes, proveedores y empleados |
| HumanResources | 6 | 934 | 39 | 6 | Empleados y departamentos |
| Production | 25 | 349.894 | 167 | 28 | Productos, inventario y manufactura |
| Purchasing | 5 | 13.426 | 49 | 9 | Proveedores y órdenes de compra |
| Sales | 19 | 253.735 | 137 | 33 | Clientes, órdenes de venta y territorios de venta |
| dbo | 3 | 928 | 21 | 0 | Tablas de soporte: versión, bitácora DDL y bitácora de errores |

Tabla 2. Distribución de tablas, filas, columnas y llaves foráneas salientes por esquema.

Production concentra el mayor volumen por los historiales de transacciones y las órdenes de trabajo (más de 340.000 filas), seguido de Sales por el detalle de las órdenes de venta (121.317 filas) y de Person por las casi 20.000 personas con sus datos de contacto.

### 3.1 Convenciones de diseño

- **Esquemas por área funcional:** cinco esquemas de negocio y dbo para soporte técnico. Las relaciones cruzan libremente los esquemas.
- **Nombres en PascalCase y en singular.** Las columnas foráneas toman el nombre de la llave referenciada (ProductID) o un nombre de rol cuando una tabla referencia dos veces a la misma (BillToAddressID y ShipToAddressID; ProductAssemblyID y ComponentID; FromCurrencyCode y ToCurrencyCode).
- **Prefijos** PK_, FK_Hija_Padre_Columna, CK_, AK_ (índices únicos alternos) e IX_ (índices no únicos).
- **Llaves sustitutas de identidad** en 39 de las 71 tablas; las demás heredan la llave de su supertipo (BusinessEntityID) o usan llaves compuestas.
- **Columnas de auditoría:** ModifiedDate (valor por defecto getdate()) en 69 tablas, todas salvo DatabaseLog y ErrorLog; rowguid (uniqueidentifier, valor por defecto newid()) en 29 tablas, con índice único en 27, creada para replicación de mezcla.
- **Seis tipos definidos por el usuario:** Name (nvarchar(50), 28 columnas), Flag (bit NOT NULL, 9 columnas como MakeFlag u OnlineOrderFlag), AccountNumber (nvarchar(15)), OrderNumber (nvarchar(25)), Phone (nvarchar(25)) y NameStyle (bit).
- **Tipos de datos:** predominan int (134 columnas), datetime (106), nvarchar (42), money (36), uniqueidentifier (29), Name (28) y nchar (21, para códigos fijos).
- **Diez columnas calculadas:** SalesOrderNumber y TotalDue en SalesOrderHeader, LineTotal en SalesOrderDetail, Customer.AccountNumber, PurchaseOrderHeader.TotalDue, LineTotal y StockedQty en PurchaseOrderDetail, WorkOrder.StockedQty, Employee.OrganizationLevel y Document.DocumentLevel.
- **Tipos especiales:** ocho columnas xml (demografía de personas y tiendas, contacto adicional, currículos, catálogo e instrucciones de modelos, diagramas y eventos DDL) con ocho índices XML; tres hierarchyid; una geography; tres varbinary(max). Document, JobCandidate y ProductReview tienen índices de texto completo.

## 4. Diagrama relacional

La Figura 1 muestra la vista general: las 71 tablas agrupadas por esquema, con su número de filas y columnas, y una arista por cada una de las 90 llaves foráneas. Destacan Production.Product (referenciada por 13 tablas), Person.Person (por 7) y Sales.SalesOrderHeader, la tabla con más llaves foráneas salientes (8).

![Figura 1. Vista general del modelo relacional de AdventureWorks2025: tablas agrupadas por esquema y llaves foráneas.](../diagrams/oltp_00_vision_general.png)

### 4.1 Cómo leer los diagramas

- Cada tabla es una caja con cabecera del color de su esquema: morado Person, rojo HumanResources, verde Production, naranja Purchasing, azul Sales y gris dbo.
- En los diagramas detallados cada fila es una columna con su tipo; **NN** indica NOT NULL. Las columnas que participan en alguna llave van en negrita y la columna derecha indica PK, FK o ambas.
- Las aristas van de la tabla hija (la que contiene la llave foránea) a la tabla padre, con una "pata de gallo" en el extremo hijo, es decir, en el lado "muchos"; en los diagramas detallados salen de la columna foránea concreta.
- Las tablas de otros esquemas aparecen como nodos punteados con el color de su esquema y aristas discontinuas.

Se adjuntan además diagrams/oltp_99_completo.pdf y .svg con el modelo completo (las 71 tablas con todas sus columnas), demasiado grande para incrustarlo aquí de forma legible.

### 4.2 Esquema Person

![Figura 2. Esquema Person: personas, entidades de negocio, contactos y direcciones.](../diagrams/oltp_02_Person.png)

### 4.3 Esquema HumanResources

![Figura 3. Esquema HumanResources: empleados, departamentos, turnos e historiales laborales.](../diagrams/oltp_01_HumanResources.png)

### 4.4 Esquema Production

![Figura 4. Esquema Production: productos, jerarquía de categorías, listas de materiales, inventario y órdenes de trabajo.](../diagrams/oltp_03_Production.png)

### 4.5 Esquema Purchasing

![Figura 5. Esquema Purchasing: proveedores, productos por proveedor y órdenes de compra.](../diagrams/oltp_04_Purchasing.png)

### 4.6 Esquema Sales

![Figura 6. Esquema Sales: clientes, tiendas, vendedores, territorios, órdenes de venta y tablas de apoyo.](../diagrams/oltp_05_Sales.png)

### 4.7 Esquema dbo

![Figura 7. Esquema dbo: tablas de soporte sin relaciones con el resto del modelo.](../diagrams/oltp_06_dbo.png){width=50%}

## 5. Descripción detallada por esquema

Cada subsección presenta el propósito del esquema, sus tablas (descripción traducida de MS_Description), sus relaciones principales y sus entidades centrales; el detalle columna por columna está en el Anexo A.

### 5.1 Person

Person almacena a todas las personas y organizaciones con las que la empresa se relaciona (clientes individuales, contactos de tiendas y de proveedores, empleados) con sus datos de contacto y direcciones, modelados una sola vez para actores de naturaleza distinta.

| Tabla | Filas | Descripción |
|--------------------------|-------:|-------------------------------------------------------------|
| BusinessEntity | 20.777 | Origen del identificador que conecta clientes, proveedores y empleados con direcciones y contactos |
| Person | 19.972 | Personas físicas: empleados, contactos de clientes y contactos de proveedores |
| EmailAddress | 19.972 | Correos electrónicos de las personas |
| Password | 19.972 | Contraseña (hash y sal) de autenticación de cada persona |
| PersonPhone | 19.972 | Teléfonos de las personas y su tipo |
| PhoneNumberType | 3 | Catálogo de tipos de teléfono (celular, casa, trabajo) |
| Address | 19.614 | Direcciones postales de clientes, empleados y proveedores |
| AddressType | 6 | Catálogo de tipos de dirección (facturación, envío, casa, etc.) |
| BusinessEntityAddress | 19.614 | Cruce que asigna direcciones (y su tipo) a las entidades de negocio |
| BusinessEntityContact | 909 | Cruce que asigna personas de contacto (y su tipo) a tiendas y proveedores |
| ContactType | 20 | Catálogo de tipos de contacto (dueño, gerente de compras, etc.) |
| StateProvince | 181 | Estados y provincias, con su país y su territorio de ventas |
| CountryRegion | 238 | Países y regiones con código ISO |

Tabla 3. Tablas del esquema Person.

**BusinessEntity como supertipo.** BusinessEntity es una tabla mínima cuyo único fin es generar un BusinessEntityID compartido. Person.Person, Sales.Store y Purchasing.Vendor lo usan como llave primaria y foránea a la vez, de modo que son subtipos excluyentes: las 20.777 entidades se reparten exactamente en 19.972 personas, 701 tiendas y 104 proveedores. A su vez Employee es subtipo de Person y SalesPerson de Employee, con la misma llave en los cuatro niveles. PersonType clasifica a cada persona con un código validado por CHECK: IN (cliente individual, 18.484), SC (contacto de tienda, 753), GC (289), EM (empleado, 273), VC (contacto de proveedor, 156) y SP (vendedor, 17).

**Direcciones y contactos.** BusinessEntityAddress (llave BusinessEntityID, AddressID, AddressTypeID) relaciona cada entidad con sus direcciones calificadas por tipo (19.614 asignaciones para 19.579 entidades) y BusinessEntityContact (BusinessEntityID, PersonID, ContactTypeID) vincula tiendas y proveedores con sus personas de contacto y su rol. EmailAddress, Password y PersonPhone cuelgan de Person con cardinalidad 1:N.

**Geografía.** Address referencia a StateProvince (181) y esta a CountryRegion (238) por el código ISO; StateProvince referencia además a Sales.SalesTerritory, lo que asigna un territorio a cada dirección. SpatialLocation (geography) guarda las coordenadas de las direcciones.

### 5.2 HumanResources

Contiene la información laboral de los 290 empleados, su posición en el organigrama, los departamentos y turnos, y el historial de sus movimientos y remuneración.

| Tabla | Filas | Descripción |
|---------------------------|------:|-------------------------------------------------------------|
| Employee | 290 | Datos laborales del empleado: cargo, fecha de contratación, jerarquía, banderas de estado |
| Department | 16 | Catálogo de departamentos y su grupo (Manufacturing, Sales and Marketing, etc.) |
| Shift | 3 | Catálogo de turnos de trabajo con hora de inicio y fin |
| EmployeeDepartmentHistory | 296 | Historial de asignación de cada empleado a departamentos y turnos |
| EmployeePayHistory | 316 | Historial de tarifas salariales y frecuencia de pago |
| JobCandidate | 13 | Currículos (en XML) recibidos por Recursos Humanos |

Tabla 4. Tablas del esquema HumanResources.

**Employee** es la entidad central. Su llave BusinessEntityID es también foránea hacia Person.Person, así que los datos personales no se repiten; en Employee quedan NationalIDNumber y LoginID (únicos), JobTitle, BirthDate, MaritalStatus, Gender, HireDate, SalariedFlag, VacationHours, SickLeaveHours y CurrentFlag. OrganizationNode (hierarchyid) codifica la posición en el organigrama y OrganizationLevel, calculada con GetLevel(), su profundidad.

**Historiales.** EmployeeDepartmentHistory (llave BusinessEntityID, StartDate, DepartmentID, ShiftID) tiene una fila por periodo de asignación a un departamento y turno, con EndDate nulo en el vigente; EmployeePayHistory (BusinessEntityID, RateChangeDate) registra cada cambio de tarifa. JobCandidate guarda el currículo en XML con índice de texto completo y su llave hacia Employee es opcional. Los 16 departamentos se agrupan en seis áreas.

### 5.3 Production

Production es el esquema más grande (25 tablas, 167 columnas, 349.894 filas). Modela el catálogo de productos y su clasificación, la documentación de los modelos, la lista de materiales, el inventario por ubicación, las órdenes de trabajo y el historial de movimientos de producto.

| Tabla | Filas | Descripción |
|---------------------------------------|--------:|-----------------------------------------------------------|
| Product | 504 | Productos vendidos o usados en la fabricación de los productos vendidos |
| ProductSubcategory | 37 | Subcategorías de producto (Mountain Bikes, Helmets, Wheels, etc.) |
| ProductCategory | 4 | Categorías de alto nivel: Bikes, Components, Clothing, Accessories |
| ProductModel | 128 | Modelos de producto, con descripción de catálogo e instrucciones de ensamble en XML |
| ProductDescription | 762 | Descripciones de productos en varios idiomas |
| Culture | 8 | Catálogo de idiomas en que se almacenan algunas descripciones |
| ProductModelProductDescriptionCulture | 762 | Cruce modelo, descripción e idioma |
| ProductPhoto | 101 | Fotografías de producto (miniatura y tamaño grande, varbinary) |
| ProductProductPhoto | 504 | Cruce producto y fotografía, con indicador de foto principal |
| Illustration | 5 | Diagramas de ensamble de bicicletas (XML) |
| ProductModelIllustration | 7 | Cruce modelo e ilustración |
| Document | 12 | Documentos de mantenimiento de producto, organizados en árbol (hierarchyid) |
| ProductDocument | 32 | Cruce producto y documento |
| ProductReview | 4 | Reseñas de clientes sobre productos comprados |
| UnitMeasure | 38 | Catálogo de unidades de medida |
| BillOfMaterials | 2.679 | Lista de materiales: relación jerárquica entre un ensamble y sus componentes |
| ProductCostHistory | 395 | Cambios del costo estándar de cada producto en el tiempo |
| ProductListPriceHistory | 395 | Cambios del precio de lista de cada producto en el tiempo |
| Location | 14 | Ubicaciones de inventario y de manufactura, con costo por hora y capacidad |
| ProductInventory | 1.069 | Existencias de cada producto por ubicación, estante y contenedor |
| WorkOrder | 72.591 | Órdenes de trabajo de fabricación |
| WorkOrderRouting | 67.131 | Operaciones (ruta) de cada orden de trabajo por ubicación |
| ScrapReason | 16 | Catálogo de causas de desecho en manufactura |
| TransactionHistory | 113.443 | Transacciones de compra, venta y trabajo del año en curso |
| TransactionHistoryArchive | 89.253 | Transacciones de años anteriores |

Tabla 5. Tablas del esquema Production.

**Product** es la tabla más referenciada de la base (13 tablas) y una de las más ricas: Name y ProductNumber (únicos), las banderas MakeFlag (fabricado o comprado) y FinishedGoodsFlag (vendible o no), Color, Size y Weight con sus unidades (dos llaves hacia UnitMeasure), niveles de reposición, StandardCost y ListPrice, los códigos ProductLine, Class y Style, y las fechas de venta y descontinuación. De los 504 productos, 295 son vendibles y 209 son componentes sin subcategoría; 239 se fabrican y 265 se compran.

**Jerarquía.** Product, ProductSubcategory y ProductCategory forman tres niveles: 4 categorías y 37 subcategorías (Bikes: 3 subcategorías y 97 productos; Components: 14 y 134; Clothing: 8 y 35; Accessories: 12 y 29). En paralelo, ProductModel (128) agrupa las variantes de talla y color de un diseño y concentra las descripciones multilingües, las ilustraciones y el catálogo en XML.

**Lista de materiales.** BillOfMaterials referencia dos veces a Product (ProductAssemblyID es el ensamble y ComponentID el componente), con cantidad, unidad, nivel y vigencia: una relación recursiva de muchos a muchos que permite recorrer la estructura completa de una bicicleta o el camino inverso (uspGetBillOfMaterials y uspGetWhereUsedProductID).

**Inventario y manufactura.** ProductInventory (llave ProductID, LocationID) guarda la cantidad de cada producto en cada una de las 14 ubicaciones. WorkOrder registra cada orden de fabricación y WorkOrderRouting, en patrón cabecera-detalle con llave (WorkOrderID, ProductID, OperationSequence), sus operaciones por ubicación con fechas, horas y costos. TransactionHistory y su archivo son una bitácora alimentada por disparadores (tipos P, S y W según provengan de compras, ventas u órdenes de trabajo); ReferenceOrderID apunta a la orden origen pero, por ser polimórfica, no es llave foránea.

### 5.4 Purchasing

Purchasing modela el abastecimiento: qué proveedores suministran qué productos y en qué condiciones, y las órdenes de compra emitidas.

| Tabla | Filas | Descripción |
|---------------------|------:|-------------------------------------------------------------|
| Vendor | 104 | Empresas a las que Adventure Works compra partes y otros bienes |
| ProductVendor | 460 | Cruce proveedor y producto: precio estándar, tiempo de entrega, cantidades mínima y máxima |
| PurchaseOrderHeader | 4.012 | Encabezado de la orden de compra: comprador, proveedor, método de envío, estado y totales |
| PurchaseOrderDetail | 8.845 | Líneas de la orden de compra: producto, cantidad, precio, cantidades recibida y rechazada |
| ShipMethod | 5 | Catálogo de transportadoras con tarifa base y tarifa por libra |

Tabla 6. Tablas del esquema Purchasing.

**Vendor** es subtipo de BusinessEntity (y por ello tiene direcciones y contactos en Person); guarda AccountNumber (único), Name, CreditRating de 1 a 5 y las banderas PreferredVendorStatus y ActiveFlag, esta última porque el disparador dVendor impide borrar proveedores. **ProductVendor** (llave ProductID, BusinessEntityID) cruza productos con proveedores con los términos comerciales de cada pareja: tiempo de entrega, precio estándar, último costo, cantidades mínima y máxima y unidad de medida.

**Órdenes de compra.** PurchaseOrderHeader y PurchaseOrderDetail siguen el patrón cabecera-detalle. El encabezado referencia al comprador (EmployeeID hacia HumanResources.Employee), al proveedor y al método de envío, y lleva Status (1 pendiente, 2 aprobada, 3 rechazada, 4 completa), RevisionNumber, fechas y los importes SubTotal, TaxAmt, Freight y TotalDue (calculado). El detalle (PurchaseOrderID, PurchaseOrderDetailID) registra OrderQty, UnitPrice, LineTotal y la recepción física (ReceivedQty, RejectedQty, StockedQty). ShipMethod es compartida con las órdenes de venta.

### 5.5 Sales

Sales es el esquema de mayor interés para el proyecto: contiene las órdenes de venta con su detalle, los clientes (individuales y tiendas), vendedores, territorios, promociones y monedas.

| Tabla | Filas | Descripción |
|----------------------------|--------:|-----------------------------------------------------------|
| Customer | 19.820 | Clientes actuales; cada uno es una persona o una tienda, ubicado en un territorio |
| Store | 701 | Clientes revendedores (tiendas), con vendedor asignado y perfil demográfico en XML |
| SalesPerson | 17 | Vendedores: territorio, cuota, bono, comisión y ventas del año |
| SalesPersonQuotaHistory | 163 | Historial de cuotas de venta por vendedor |
| SalesTerritory | 10 | Territorios de venta con país, grupo geográfico, ventas y costos del año |
| SalesTerritoryHistory | 17 | Historial de traslados de vendedores entre territorios |
| SalesOrderHeader | 31.465 | Encabezado de la orden de venta |
| SalesOrderDetail | 121.317 | Líneas de la orden de venta |
| SalesReason | 10 | Catálogo de motivos de compra (precio, promoción, publicidad, etc.) |
| SalesOrderHeaderSalesReason | 27.647 | Cruce orden de venta y motivos de compra |
| SpecialOffer | 16 | Catálogo de descuentos y promociones con vigencia y cantidades |
| SpecialOfferProduct | 538 | Cruce promoción y producto |
| CreditCard | 19.118 | Tarjetas de crédito de los clientes |
| PersonCreditCard | 19.118 | Cruce persona y tarjeta de crédito |
| Currency | 105 | Catálogo de monedas ISO |
| CurrencyRate | 13.532 | Tasas de cambio diarias entre monedas |
| CountryRegionCurrency | 109 | Cruce país y moneda |
| SalesTaxRate | 29 | Tasas de impuesto por estado o provincia y tipo de venta |
| ShoppingCartItem | 3 | Carritos de compra en línea aún no convertidos en orden |

Tabla 7. Tablas del esquema Sales.

**Customer: personas o tiendas.** Sales.Customer une los dos canales de venta mediante dos llaves foráneas opcionales: PersonID hacia Person.Person (cliente individual que compra por internet) y StoreID hacia Sales.Store (revendedor). En los datos, 18.484 clientes tienen solo PersonID, 701 solo StoreID y 635 ambos (una tienda representada por una persona de contacto); como hay 701 tiendas para 1.336 filas con StoreID, una tienda puede aparecer en varias filas de Customer. Customer referencia además al territorio y expone AccountNumber calculado. Store es subtipo de BusinessEntity, referencia a su vendedor (SalesPersonID) y guarda en Demographics (xml) ventas anuales, número de empleados, especialidad y tipo de negocio.

**SalesOrderHeader.** Es el encabezado de cada orden y la tabla con más llaves foráneas del modelo (8). Sus 26 columnas se agrupan así:

- Identificación y control: SalesOrderID (identidad), SalesOrderNumber (calculada, única), RevisionNumber (incrementada por el disparador uSalesOrderHeader), Status (de 1 en proceso a 6 cancelada; todas las órdenes actuales están en 5, enviada), rowguid y ModifiedDate.
- Fechas: OrderDate, DueDate y ShipDate; las órdenes van del 30 de mayo de 2022 al 29 de junio de 2025.
- Canal y actores: OnlineOrderFlag (1 si el cliente la registró en línea, 0 si la registró un vendedor), CustomerID (obligatoria), SalesPersonID (nula exactamente en las 27.659 órdenes en línea) y TerritoryID.
- Referencias del cliente: PurchaseOrderNumber (orden de compra del revendedor) y AccountNumber.
- Logística: BillToAddressID y ShipToAddressID (hacia Person.Address, con nombres de rol) y ShipMethodID (hacia Purchasing.ShipMethod).
- Pago: CreditCardID, CreditCardApprovalCode y CurrencyRateID (13.976 órdenes se registraron con tasa de cambio, es decir, en moneda distinta del dólar).
- Importes: SubTotal (mantenido por el disparador iduSalesOrderDetail como suma de LineTotal), TaxAmt, Freight, TotalDue (calculada como SubTotal + TaxAmt + Freight) y Comment.

**SalesOrderDetail.** Cada línea tiene llave (SalesOrderID, SalesOrderDetailID) y referencia el producto y la promoción con una única llave foránea compuesta (SpecialOfferID, ProductID) hacia SpecialOfferProduct, lo que garantiza que un producto solo se venda bajo una promoción que le aplica; la oferta 1, "No Discount", cubre los 295 productos vendibles y ampara 115.884 líneas. Las medidas son OrderQty (mayor que 0), UnitPrice, UnitPriceDiscount y LineTotal, calculada como UnitPrice x (1 - UnitPriceDiscount) x OrderQty. Las 121.317 líneas se reparten casi por igual entre canales (60.398 en línea y 60.919 de revendedores), pero los revendedores compran más variedad (250 productos frente a 130) y en mayores cantidades: con 3.806 de las 31.465 órdenes suman 90,8 de los 123,2 millones de dólares de TotalDue.

**Vendedores y territorios.** SalesPerson es subtipo de Employee y añade TerritoryID, SalesQuota, Bonus, CommissionPct, SalesYTD y SalesLastYear; SalesPersonQuotaHistory y SalesTerritoryHistory conservan la evolución de cuotas y asignaciones. SalesTerritory tiene diez territorios con país y grupo: seis en North America, tres en Europe (France, Germany y United Kingdom) y uno en Pacific (Australia); la referencian cinco tablas, incluida Person.StateProvince.

**Promociones, motivos y pagos.** SpecialOffer define 16 promociones (13 para revendedores, 2 para clientes y la oferta sin descuento) y SpecialOfferProduct (538 filas) las asocia a productos; SalesReason cataloga diez motivos de compra que SalesOrderHeaderSalesReason (27.647 filas) asigna a las órdenes. CreditCard y PersonCreditCard vinculan 19.118 tarjetas con personas; Currency, CurrencyRate (tasas diarias desde el dólar hacia 14 monedas) y CountryRegionCurrency soportan las órdenes en moneda extranjera; SalesTaxRate asocia impuestos a cada estado o provincia.

### 5.6 dbo

El esquema dbo no modela el negocio: agrupa tres tablas de soporte sin llaves foráneas, además de las funciones y procedimientos de utilidad general.

| Tabla | Filas | Descripción |
|----------------|-----:|-----------------------------------------------------------------|
| AWBuildVersion | 1 | Versión actual de la base de ejemplo (17.0.1000.3) y fecha de la versión |
| DatabaseLog | 927 | Bitácora de todos los cambios DDL, capturados por el disparador de base de datos ddlDatabaseTriggerLog (incluye la sentencia T-SQL y el evento en XML) |
| ErrorLog | 0 | Bitácora de errores capturados en bloques TRY...CATCH e insertados por el procedimiento uspLogError |

Tabla 8. Tablas del esquema dbo.

DatabaseLog registra la creación de todos los objetos durante la construcción original de la base; ErrorLog está vacía porque no se ha producido ningún error.

## 6. Integridad y reglas de negocio

### 6.1 Llaves primarias y unicidad

Las 71 tablas tienen llave primaria: 48 de una sola columna (una identidad entera o, en los subtipos, el BusinessEntityID heredado) y 23 compuestas, que corresponden a las doce tablas asociativas (su llave une las de las tablas que cruzan, como en ProductVendor o SpecialOfferProduct), a las seis tablas históricas (su llave añade la fecha de inicio de vigencia, como en ProductCostHistory), a los tres detalles de cabecera-detalle (SalesOrderDetail, PurchaseOrderDetail y WorkOrderRouting) y a EmailAddress y PersonPhone.

Las llaves alternas se protegen con 57 índices únicos (prefijo AK_) y una sola restricción UNIQUE (Document.rowguid); 27 de los índices cubren rowguid y los demás protegen llaves naturales como ProductNumber, LoginID, NationalIDNumber, AccountNumber de clientes y proveedores, SalesOrderNumber, CardNumber y el nombre de la mayoría de los catálogos.

### 6.2 Llaves foráneas y acciones referenciales

Las 90 llaves foráneas usan NO ACTION en borrado y actualización, con dos excepciones con ON DELETE CASCADE: FK_SalesOrderDetail_SalesOrderHeader_SalesOrderID y FK_SalesOrderHeaderSalesReason_SalesOrderHeader_SalesOrderID, de modo que eliminar una orden elimina sus líneas y sus motivos. En el resto del modelo se impide borrar un padre con hijos, política reforzada por disparadores que rechazan el intento (empleados y proveedores) y por banderas (CurrentFlag, ActiveFlag) que sustituyen el borrado físico por uno lógico.

Destacan las llaves de subtipo, en que la llave primaria es a la vez foránea (Person, Employee, SalesPerson, Store y Vendor); las de rol hacia una misma tabla (Address desde SalesOrderHeader, Product desde BillOfMaterials); la única compuesta, (SpecialOfferID, ProductID) de SalesOrderDetail; y las 20 que cruzan esquemas.

### 6.3 Restricciones CHECK

Las 89 restricciones CHECK codifican reglas de negocio de cinco tipos (definiciones citadas literalmente del catálogo):

- Dominios de códigos: `upper([Gender])='F' OR upper([Gender])='M'` y la regla análoga para MaritalStatus (S o M); PersonType limitado a GC, SP, EM, IN, VC o SC; Product.Class (H, M, L), ProductLine (R, M, T, S) y Style (U, M, W); TransactionType (P, S, W); PayFrequency (1 o 2).
- Rangos numéricos: `[VacationHours]>=(-40) AND [VacationHours]<=(240)`, `[SickLeaveHours]>=(0) AND [SickLeaveHours]<=(120)`, `[Rate]>=(6.50) AND [Rate]<=(200.00)`, CreditRating y ProductReview.Rating entre 1 y 5, y los códigos de estado de órdenes de venta (0 a 8) y de compra (1 a 4).
- Fechas coherentes: `[BirthDate]>='1930-01-01' AND [BirthDate]<=dateadd(year,(-18),getdate())` (ningún empleado menor de 18 años), `[HireDate]>='1996-07-01' AND [HireDate]<=dateadd(day,(1),getdate())`, `[DueDate]>=[OrderDate]`, `[ShipDate]>=[OrderDate] OR [ShipDate] IS NULL` y EndDate >= StartDate en todas las tablas con vigencia.
- Importes y cantidades no negativos: OrderQty > 0 y UnitPrice, UnitPriceDiscount, SubTotal, TaxAmt y Freight >= 0 en órdenes de venta y de compra, con reglas análogas para precios y costos de Product, comisiones y cuotas de SalesPerson y descuentos de SpecialOffer.
- Reglas estructurales: en BillOfMaterials, `[ProductAssemblyID]<>[ComponentID]` (un producto no puede ser componente de sí mismo) y `[ProductAssemblyID] IS NULL AND [BOMLevel]=(0) AND [PerAssemblyQty]=(1.00) OR [ProductAssemblyID] IS NOT NULL AND [BOMLevel]>=(1)`; en ProductInventory, `[Shelf] like '[A-Za-z]' OR [Shelf]='N/A'`.

### 6.4 Disparadores

Hay diez disparadores DML y uno DDL; su comportamiento, verificado en sys.sql_modules, es:

- Sales.iduSalesOrderDetail (AFTER INSERT, UPDATE, DELETE): inserta una transacción de tipo S en Production.TransactionHistory cuando cambian producto, cantidad, precio o descuento; recalcula SalesOrderHeader.SubTotal como suma de LineTotal; y ajusta el elemento TotalPurchaseYTD del XML Demographics de la persona cliente.
- Sales.uSalesOrderHeader (AFTER UPDATE): incrementa RevisionNumber si el cambio no fue solo de Status y, si cambió SubTotal, recalcula SalesYTD del vendedor y del territorio con las órdenes enviadas del año contable (ufnGetAccountingStartDate y ufnGetAccountingEndDate).
- Purchasing.iPurchaseOrderDetail y uPurchaseOrderDetail: insertan una transacción de tipo P en TransactionHistory y recalculan PurchaseOrderHeader.SubTotal.
- Purchasing.uPurchaseOrderHeader: incrementa RevisionNumber cuando el cambio no es de Status.
- Production.iWorkOrder y uWorkOrder: insertan una transacción de tipo W en TransactionHistory con la cantidad ordenada.
- HumanResources.dEmployee y Purchasing.dVendor (INSTEAD OF DELETE): interceptan el borrado sin ejecutarlo y lanzan el mensaje "Employees cannot be deleted. They can only be marked as not current" o su equivalente para proveedores.
- Person.iuPerson (AFTER INSERT, UPDATE): inicializa Demographics con un documento XML IndividualSurvey cuyo TotalPurchaseYTD es 0, o inserta ese elemento si falta.
- ddlDatabaseTriggerLog (DDL): registra en dbo.DatabaseLog cada sentencia de definición de datos.

Así, SubTotal, SalesYTD, RevisionNumber y TotalPurchaseYTD son agregados mantenidos automáticamente, y TransactionHistory es una tabla derivada de las tres tablas de detalle.

### 6.5 Procedimientos almacenados y funciones

Los diez procedimientos cubren consultas recursivas y mantenimiento de empleados: uspGetBillOfMaterials (lista de materiales de un producto a una fecha), uspGetWhereUsedProductID (en qué ensambles se usa un componente), uspGetEmployeeManagers y uspGetManagerEmployees (jefes y subordinados según OrganizationNode), uspSearchCandidateResumes (búsqueda de texto completo en currículos), uspUpdateEmployeeHireInfo, uspUpdateEmployeeLogin y uspUpdateEmployeePersonalInfo (actualizan Employee de forma controlada), uspLogError (inserta en ErrorLog desde un bloque CATCH) y uspPrintError (imprime el error capturado).

Las once funciones apoyan cálculos y presentación: ufnGetAccountingStartDate y ufnGetAccountingEndDate (límites del año contable), ufnGetProductListPrice, ufnGetProductStandardCost y ufnGetProductDealerPrice (precios y costo vigentes a una fecha), ufnGetStock (existencias), ufnGetDocumentStatusText, ufnGetPurchaseOrderStatusText y ufnGetSalesOrderStatusText (códigos de estado a texto), ufnLeadingZeros (base de Customer.AccountNumber) y la función de tabla ufnGetContactInformation (datos de contacto de una entidad).

### 6.6 Vistas

Las veinte vistas desnormalizan el modelo para su consumo: en HumanResources, vEmployee, vEmployeeDepartment, vEmployeeDepartmentHistory, vJobCandidate, vJobCandidateEducation y vJobCandidateEmployment (las tres últimas descomponen el XML del currículo); en Person, vAdditionalContactInfo y vStateProvinceCountryRegion; en Production, vProductAndDescription, vProductModelCatalogDescription y vProductModelInstructions; en Purchasing, vVendorWithAddresses y vVendorWithContacts; y en Sales, vIndividualCustomer, vPersonDemographics (descompone el XML Demographics en ingreso, hijos, educación, ocupación y distancia al trabajo), vSalesPerson, vSalesPersonSalesByFiscalYears, vStoreWithAddresses, vStoreWithContacts y vStoreWithDemographics.

## 7. Relevancia para las siguientes tareas del proyecto

Las tareas siguientes construirán dos datamarts en esquema estrella, Internet Sales y Reseller Sales, siguiendo la estructura de AdventureWorksDW2025; la Tabla 9 identifica las tablas fuente de cada elemento.

| Elemento del datamart | Tablas fuente en AdventureWorks2025 |
|--------------------------------|------------------------------------------------------------------|
| Hechos de ventas (ambos) | Sales.SalesOrderHeader y Sales.SalesOrderDetail |
| Separación de canales | SalesOrderHeader.OnlineOrderFlag (1 internet, 0 revendedores); equivalentemente Customer.PersonID frente a Customer.StoreID |
| Dimensión Cliente (internet) | Sales.Customer, Person.Person (incluido el XML Demographics), Person.EmailAddress, Person.PersonPhone, Person.BusinessEntityAddress, Person.Address |
| Dimensión Revendedor | Sales.Store (incluido el XML Demographics), Sales.Customer, Person.BusinessEntityAddress, Person.Address |
| Dimensión Empleado o Vendedor | Sales.SalesPerson, HumanResources.Employee, Person.Person, HumanResources.EmployeeDepartmentHistory y Department |
| Dimensión Producto | Production.Product, ProductSubcategory, ProductCategory, ProductModel, ProductDescription (vía ProductModelProductDescriptionCulture), ProductCostHistory y ProductListPriceHistory |
| Dimensión Territorio | Sales.SalesTerritory y Person.CountryRegion |
| Dimensión Geografía | Person.Address, StateProvince, CountryRegion y SalesTerritory |
| Dimensión Promoción | Sales.SpecialOffer y SpecialOfferProduct |
| Dimensión Moneda y tasas | Sales.Currency y CurrencyRate (a través de SalesOrderHeader.CurrencyRateID) |
| Dimensión Motivo de venta | Sales.SalesReason y SalesOrderHeaderSalesReason |
| Dimensión Fecha | Derivada de OrderDate, DueDate y ShipDate de SalesOrderHeader |

Tabla 9. Correspondencia entre los elementos de los datamarts y las tablas fuente.

Varios hallazgos condicionan el diseño del ETL. Primero, la separación de canales se apoya en OnlineOrderFlag, consistente con el resto del modelo: las 27.659 órdenes en línea tienen SalesPersonID nulo y clientes con PersonID, y las 3.806 de revendedores tienen vendedor y clientes con StoreID. Segundo, la dimensión de revendedores debe construirse desde Sales.Store (701 tiendas) y no desde Customer, porque una tienda puede aparecer en varias filas de Customer. Tercero, los atributos demográficos de clientes y tiendas están en documentos XML, así que habrá que extraerlos con las vistas vPersonDemographics y vStoreWithDemographics o con XQuery. Cuarto, las medidas salen del detalle (OrderQty, UnitPrice, UnitPriceDiscount, LineTotal) y del encabezado (TaxAmt y Freight, a prorratear por línea), y el costo vigente en la fecha de la orden debe buscarse en ProductCostHistory. Por último, las llaves naturales estables (SalesOrderNumber, ProductNumber, AccountNumber, códigos ISO) servirán para las llaves sustitutas y el linaje, y las tablas históricas con StartDate y EndDate son la fuente natural para dimensiones de cambio lento de tipo 2.

## 8. Conclusiones

El modelo relacional de AdventureWorks2025 se obtuvo íntegramente por ingeniería inversa del catálogo de SQL Server, de modo que el diagrama, el diccionario y las cifras de este documento reflejan exactamente la base restaurada. Con 71 tablas en seis esquemas, 90 llaves foráneas, 89 restricciones CHECK y 760.167 filas, es un ejemplo de manual de diseño OLTP normalizado: esquemas por área funcional, llaves sustitutas, catálogos, tablas asociativas, históricos con vigencia, patrón cabecera-detalle, supertipos y subtipos alrededor de BusinessEntity y reglas de negocio en restricciones y disparadores.

Para el proyecto importan sobre todo el esquema Sales, donde residen los hechos; Customer y OnlineOrderFlag, que separan limpiamente las ventas por internet de las de revendedores; la jerarquía de productos y la geografía de clientes, que aportan las dimensiones; y las columnas XML de demografía, que exigirán tratamiento especial en el ETL. También se detectó una limitación del extractor (cuatro columnas CLR no capturadas) que conviene corregir antes de reutilizarlo con la base analítica. Con este conocimiento del origen, la siguiente tarea puede abordar el diseño dimensional con cada atributo y cada medida rastreados hasta su fuente.

## Referencias

- Microsoft Learn. *AdventureWorks sample databases*. https://learn.microsoft.com/en-us/sql/samples/adventureworks-install-configure
- Microsoft Learn. *Catalog views (Transact-SQL)*. https://learn.microsoft.com/en-us/sql/relational-databases/system-catalog-views/catalog-views-transact-sql
- Microsoft Learn. *Quickstart: Run SQL Server Linux container images with Docker*. https://learn.microsoft.com/en-us/sql/linux/quickstart-install-connect-docker
- Graphviz. *Graph Visualization Software*. https://graphviz.org/
- pymssql. *A simple database interface for Python that builds on top of FreeTDS*. https://pymssql.readthedocs.io/
- Kimball, R. y Ross, M. (2013). *The Data Warehouse Toolkit: The Definitive Guide to Dimensional Modeling* (3.ª ed.). Wiley.

Anexo A: diccionario de datos completo (generado automáticamente, ver docs/anexos/diccionario_AdventureWorks2025.md).

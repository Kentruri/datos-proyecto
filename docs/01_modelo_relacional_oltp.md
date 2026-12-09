---
title: "Tarea 1. Modelo relacional de la base de datos AdventureWorks2025"
subtitle: "Introducción a Ciencia de Datos – Universidad del Valle"
lang: es
---

## 1. De qué se trata

Adventure Works Cycles es una empresa ficticia que fabrica y vende bicicletas, repuestos, ropa y accesorios en varios países. Microsoft la usa como ejemplo para sus productos de bases de datos, y AdventureWorks2025 es su base de datos operacional (OLTP): la que registra el día a día de la empresa, es decir, pedidos de clientes, compras a proveedores, órdenes de producción, inventario, empleados y contactos.

Esta tarea consistía en obtener el modelo relacional de esa base, dibujar su diagrama y describirla en detalle. Este documento resume lo que encontramos.

## 2. Cómo obtuvimos el modelo

La base se distribuye como un respaldo de SQL Server (`AdventureWorks2025.bak`), así que el primer paso fue levantar un SQL Server 2025 en Docker y restaurar el respaldo. Una vez en línea, no dibujamos el modelo a mano: un script en Python (`scripts/extract_schema.py`) lee las vistas de catálogo del motor (`sys.tables`, `sys.columns`, `sys.foreign_keys`, `sys.key_constraints`, `sys.extended_properties`, entre otras) y guarda todo en un archivo JSON. A partir de ese archivo, otro script (`scripts/make_diagrams.py`) genera los diagramas con Graphviz y un tercero produce el diccionario de datos con todas las columnas de todas las tablas.

La ventaja de hacerlo así es que el modelo refleja exactamente lo que hay en la base, incluidas las descripciones que Microsoft dejó en cada tabla y columna, y se puede regenerar en segundos si algo cambia.

## 3. La base de datos en números

| Qué | Cuánto |
|---|---:|
| Esquemas | 6 |
| Tablas | 71 |
| Columnas | 486 |
| Llaves foráneas | 90 |
| Filas en total | 760.167 |
| Vistas | 20 |
| Procedimientos almacenados | 10 |
| Funciones | 11 |
| Triggers | 10 |
| Tamaño | 336 MB |

Las tablas están repartidas en esquemas que corresponden a las áreas de la empresa:

| Esquema | Tablas | Filas | Para qué sirve |
|---|---:|---:|---|
| Sales | 19 | 253.735 | Clientes, pedidos de venta, vendedores, territorios, promociones, monedas y tarjetas |
| Production | 25 | 349.894 | Productos, categorías, modelos, inventario, órdenes de trabajo y listas de materiales |
| Person | 13 | 141.250 | Personas, direcciones, teléfonos y correos de clientes, empleados y proveedores |
| Purchasing | 5 | 13.426 | Proveedores y órdenes de compra |
| HumanResources | 6 | 934 | Empleados, departamentos, turnos e historial laboral |
| dbo | 3 | 928 | Tablas de soporte: versión de la base y bitácoras |

Algunas convenciones que se repiten en toda la base y conviene conocer:

- Casi todas las tablas tienen una columna `ModifiedDate` (fecha del último cambio) y muchas una `rowguid` (identificador único global). No son datos de negocio, son auditoría.
- Las llaves primarias suelen ser enteros autonuméricos (`ProductID`, `CustomerID`, `SalesOrderID`).
- Microsoft definió seis tipos propios sobre tipos estándar: `Name` (nvarchar(50)), `Phone` (nvarchar(25)), `AccountNumber` (nvarchar(15)), `OrderNumber` (nvarchar(25)), `Flag` y `NameStyle` (bit).
- Hay columnas con tipos especiales: XML (demografía de clientes y tiendas, hojas de vida), `hierarchyid` (organigrama de empleados), `geography` (coordenadas de direcciones) y binarios (fotos de productos).
- Diez columnas son calculadas, como `SalesOrderDetail.LineTotal` (precio por cantidad menos descuento) o `SalesOrderHeader.TotalDue` (subtotal más impuestos más flete).

## 4. Diagrama relacional

La Figura 1 muestra las 71 tablas agrupadas por esquema (un color por esquema) y las 90 relaciones entre ellas. Cada flecha va de la tabla que tiene la llave foránea hacia la tabla referenciada; la "pata de gallo" marca el lado de los muchos.

![Figura 1. Vista general del modelo relacional: tablas por esquema con sus llaves foráneas.](../diagrams/oltp_00_vision_general.png)

Como un solo diagrama con todas las columnas no cabe legiblemente en una página, hicimos además un diagrama por esquema (Figuras 2 a 7) con cada tabla completa: columnas, tipo de dato, `NN` cuando la columna no admite nulos y la marca PK o FK. Las tablas de otros esquemas que participan en las relaciones aparecen como cajas punteadas. El diagrama completo con todas las columnas de todas las tablas se adjunta como archivo aparte (`diagrams/oltp_99_completo.pdf`).

## 5. Descripción por esquema

### 5.1 Sales: las ventas

Es el esquema central para este proyecto. Un pedido de venta se guarda en dos tablas: `SalesOrderHeader` tiene los datos generales (cliente, vendedor, territorio, fechas de pedido, vencimiento y envío, direcciones de facturación y envío, método de envío, tarjeta, moneda, subtotal, impuestos, flete y total) y `SalesOrderDetail` tiene una fila por producto pedido (cantidad, precio unitario, descuento y promoción aplicada). Hay 31.465 pedidos con 121.317 líneas.

Un detalle importante: la columna `OnlineOrderFlag` dice si el pedido se hizo por internet o lo tomó un vendedor, y la tabla `Customer` puede apuntar a una persona (`PersonID`) o a una tienda (`StoreID`). Así se distinguen los dos canales de venta de la empresa: 27.659 pedidos en línea hechos por 18.484 clientes individuales, y 3.806 pedidos de revendedores hechos por 701 tiendas a través de 17 vendedores.

| Tabla | Filas | Qué guarda |
|---|---:|---|
| SalesOrderHeader | 31.465 | Encabezado de cada pedido de venta |
| SalesOrderDetail | 121.317 | Líneas de cada pedido (producto, cantidad, precio, descuento) |
| SalesOrderHeaderSalesReason | 27.647 | Motivos de compra declarados por el cliente en cada pedido |
| SalesReason | 10 | Catálogo de motivos de compra (precio, calidad, promoción, etc.) |
| Customer | 19.820 | Clientes: personas o tiendas, con su territorio |
| Store | 701 | Tiendas revendedoras, con su vendedor asignado y datos demográficos en XML |
| SalesPerson | 17 | Vendedores: cuota, bono, comisión y ventas del año |
| SalesPersonQuotaHistory | 163 | Historial de cuotas de los vendedores |
| SalesTerritory | 10 | Territorios de venta (región, país, grupo) |
| SalesTerritoryHistory | 17 | Traslados de vendedores entre territorios |
| SpecialOffer | 16 | Promociones y descuentos |
| SpecialOfferProduct | 538 | Qué productos aplican a cada promoción |
| Currency | 105 | Monedas (código ISO) |
| CurrencyRate | 13.532 | Tasas de cambio diarias desde el dólar |
| CountryRegionCurrency | 109 | Moneda de cada país |
| CreditCard | 19.118 | Tarjetas de crédito |
| PersonCreditCard | 19.118 | Tarjetas de cada persona |
| SalesTaxRate | 29 | Tasas de impuesto por estado o provincia |
| ShoppingCartItem | 3 | Carritos de compra en línea sin confirmar |

![Figura 2. Esquema Sales.](../diagrams/oltp_05_Sales.png)

### 5.2 Production: los productos

Aquí está el catálogo de productos y todo lo relacionado con fabricarlos. `Product` (504 productos) se clasifica en `ProductSubcategory` (37) y `ProductCategory` (4: bicicletas, componentes, ropa y accesorios), y se agrupa por `ProductModel` (128). Cada producto tiene costo estándar y precio de lista, y las tablas `ProductCostHistory` y `ProductListPriceHistory` guardan cómo han cambiado esos valores en el tiempo, lo que resulta clave para calcular márgenes históricos. Las descripciones existen en varios idiomas (`ProductDescription` con `Culture`). El lado de manufactura lo cubren `WorkOrder`, `WorkOrderRouting`, `BillOfMaterials` (qué piezas componen cada bicicleta), `Location` e `Inventory`.

| Tabla | Filas | Qué guarda |
|---|---:|---|
| Product | 504 | Catálogo de productos: nombre, número, color, talla, peso, costo, precio, línea, clase, estilo |
| ProductSubcategory | 37 | Subcategorías (Mountain Bikes, Helmets, Jerseys...) |
| ProductCategory | 4 | Categorías: Bikes, Components, Clothing, Accessories |
| ProductModel | 128 | Modelos, con descripción de catálogo e instrucciones en XML |
| ProductCostHistory | 395 | Historial de costos estándar por período |
| ProductListPriceHistory | 395 | Historial de precios de lista por período |
| ProductDescription | 762 | Descripciones de producto en varios idiomas |
| ProductModelProductDescriptionCulture | 762 | Relación modelo, descripción e idioma |
| Culture | 8 | Idiomas disponibles |
| ProductPhoto | 101 | Fotos (binarios) |
| ProductProductPhoto | 504 | Foto de cada producto |
| ProductReview | 4 | Reseñas de clientes |
| ProductInventory | 1.069 | Existencias por producto, ubicación y estante |
| Location | 14 | Ubicaciones de inventario y producción |
| WorkOrder | 72.591 | Órdenes de producción |
| WorkOrderRouting | 67.131 | Pasos de cada orden de producción por ubicación |
| BillOfMaterials | 2.679 | Lista de materiales: qué componentes forman cada producto |
| UnitMeasure | 38 | Unidades de medida |
| ScrapReason | 16 | Causas de desperdicio en producción |
| TransactionHistory | 113.443 | Movimientos de inventario del año (compras, ventas, producción) |
| TransactionHistoryArchive | 89.253 | Movimientos de años anteriores |
| Document | 12 | Documentos de mantenimiento (jerárquicos) |
| ProductDocument | 32 | Documentos de cada producto |
| Illustration | 5 | Diagramas de ensamble |
| ProductModelIllustration | 7 | Ilustraciones de cada modelo |

![Figura 3. Esquema Production.](../diagrams/oltp_03_Production.png)

### 5.3 Person: las personas y sus datos de contacto

Este esquema centraliza la información de contacto de todo el mundo: clientes, empleados, vendedores y contactos de proveedores y tiendas. La pieza clave es `BusinessEntity`: una tabla que solo reparte identificadores. Cada persona (`Person`), tienda (`Sales.Store`) y proveedor (`Purchasing.Vendor`) usa como llave primaria un `BusinessEntityID` que también es llave foránea hacia `BusinessEntity`. Es la manera en que el modelo representa un "supertipo" común a todos ellos. Las direcciones, teléfonos y correos se guardan en tablas aparte y se relacionan con la entidad de negocio mediante tablas de cruce. `Person.PersonType` dice qué clase de persona es: cliente individual (IN), empleado (EM), vendedor (SP), contacto de tienda (SC), de proveedor (VC) o general (GC).

| Tabla | Filas | Qué guarda |
|---|---:|---|
| BusinessEntity | 20.777 | Identificador común de personas, tiendas y proveedores |
| Person | 19.972 | Nombre, tipo de persona, demografía en XML |
| EmailAddress | 19.972 | Correos electrónicos |
| Password | 19.972 | Contraseñas (hash) de los clientes en línea |
| PersonPhone | 19.972 | Teléfonos |
| PhoneNumberType | 3 | Tipo de teléfono (casa, celular, trabajo) |
| Address | 19.614 | Direcciones (calle, ciudad, código postal, coordenadas) |
| AddressType | 6 | Tipo de dirección (casa, oficina principal, envío, facturación...) |
| BusinessEntityAddress | 19.614 | Direcciones de cada entidad, con su tipo |
| BusinessEntityContact | 909 | Personas de contacto de tiendas y proveedores |
| ContactType | 20 | Cargo del contacto |
| StateProvince | 181 | Estados y provincias, con su territorio de ventas |
| CountryRegion | 238 | Países (código ISO) |

![Figura 4. Esquema Person.](../diagrams/oltp_02_Person.png)

### 5.4 Purchasing: las compras

Refleja las compras de materia prima y mercancía a los proveedores, con la misma estructura encabezado-detalle de las ventas: `PurchaseOrderHeader` y `PurchaseOrderDetail`. `ProductVendor` indica qué proveedor suministra cada producto, a qué precio y en cuánto tiempo.

| Tabla | Filas | Qué guarda |
|---|---:|---|
| Vendor | 104 | Proveedores, con calificación crediticia y estado |
| ProductVendor | 460 | Productos que ofrece cada proveedor, precio y plazo de entrega |
| PurchaseOrderHeader | 4.012 | Encabezado de cada orden de compra (empleado, proveedor, método de envío) |
| PurchaseOrderDetail | 8.845 | Líneas de cada orden de compra (cantidad pedida, recibida y rechazada) |
| ShipMethod | 5 | Transportadoras y tarifas |

![Figura 5. Esquema Purchasing.](../diagrams/oltp_04_Purchasing.png)

### 5.5 HumanResources: los empleados

`Employee` tiene los 290 empleados con su cargo, fecha de ingreso, datos personales y su posición en el organigrama (columna `OrganizationNode`, de tipo `hierarchyid`, de la que se deriva el nivel jerárquico y el jefe de cada uno). Los datos personales están en `Person.Person` porque cada empleado también es una persona. Las tablas de historial registran los cambios de departamento y de salario.

| Tabla | Filas | Qué guarda |
|---|---:|---|
| Employee | 290 | Empleados: cargo, identificación, cuenta, fechas, género, estado civil, horas de vacaciones |
| Department | 16 | Departamentos y su grupo |
| EmployeeDepartmentHistory | 296 | Departamento y turno de cada empleado a lo largo del tiempo |
| EmployeePayHistory | 316 | Historial de salario por hora |
| Shift | 3 | Turnos de trabajo |
| JobCandidate | 13 | Hojas de vida de aspirantes (XML) |

![Figura 6. Esquema HumanResources.](../diagrams/oltp_01_HumanResources.png)

### 5.6 dbo: soporte

Tres tablas sin relación con el negocio: `AWBuildVersion` (versión de la base de ejemplo), `DatabaseLog` (bitácora de cambios de estructura, 927 registros) y `ErrorLog` (errores capturados por los procedimientos, vacía).

![Figura 7. Esquema dbo.](../diagrams/oltp_06_dbo.png){width=45%}

## 6. Reglas de integridad

Además de las llaves, la base protege los datos con varias reglas que vale la pena mencionar:

- **Llaves foráneas (90).** La mayoría no permite borrar un registro padre que tenga hijos. Solo dos borran en cascada: al eliminar un pedido se eliminan sus líneas y sus motivos de venta.
- **Restricciones CHECK (89).** Validan valores razonables: la cantidad de una línea debe ser mayor que cero, la fecha de vencimiento no puede ser anterior a la del pedido, un empleado debe tener al menos 18 años, el descuento de una promoción no puede ser negativo, la clase de un producto solo puede ser H, M o L.
- **Columnas únicas.** Por ejemplo el número de producto, el número de identificación nacional y la cuenta de red de los empleados, y el número de cuenta del cliente.
- **Triggers (10).** Mantienen la coherencia entre tablas: al insertar o modificar una línea de pedido se recalcula el subtotal del encabezado; al crear una orden de producción o recibir una compra se registra el movimiento en `TransactionHistory`; y algunos impiden borrar proveedores o empleados (en su lugar hay que marcarlos como inactivos).
- **Vistas (20), procedimientos (10) y funciones (11).** Las vistas arman consultas frecuentes ya resueltas, como `vIndividualCustomer`, `vStoreWithAddresses`, `vSalesPerson` o `vProductAndDescription`. Los procedimientos cubren tareas como obtener la lista de materiales de un producto (`uspGetBillOfMaterials`), recorrer el organigrama (`uspGetEmployeeManagers`) o actualizar datos de empleados. Las funciones calculan precios y costos de un producto a una fecha (`ufnGetProductListPrice`, `ufnGetProductStandardCost`) o traducen códigos de estado a texto.

El diccionario de datos completo (todas las columnas de las 71 tablas, con tipos, llaves y descripciones) se entrega como archivo aparte: `docs/anexos/diccionario_AdventureWorks2025.md`.

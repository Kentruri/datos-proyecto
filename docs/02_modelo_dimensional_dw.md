---
title: "Tarea 2. Modelo dimensional de la bodega de datos AdventureWorksDW2025"
lang: es
portada_titulo: "MODELO DIMENSIONAL DE LA BODEGA DE DATOS"
portada_entrega: "(Entrega 2)"
---

## 1. Introducción

En la tarea 1 vimos AdventureWorks2025, que es la base donde la empresa registra su día a día. La bodega de datos, AdventureWorksDW2025, tiene casi la misma información, pero organizada para analizarla y no para registrarla. En vez de muchas tablas pequeñas conectadas entre sí, tiene tablas de hechos, que guardan los números del negocio (cantidades, montos, costos), y alrededor de ellas tablas de dimensiones, que dan el contexto: cuándo pasó, qué producto, qué cliente, en qué territorio. A esa forma de organizar los datos se le llama modelo dimensional o esquema en estrella.

En esta tarea teníamos que sacar ese modelo, hacer un diagrama con sus hechos y dimensiones, describir la bodega y responder tres preguntas: qué procesos de negocio soporta, cuáles son sus datamarts y cuáles son sus dimensiones.

ARCHIVO ADJUNTO CON DIAGRAMAS: [pegar aquí el enlace de la carpeta]

## 2. Obtención del modelo

Básicamente hicimos lo mismo que en la tarea 1. La bodega también viene como un respaldo de SQL Server (AdventureWorksDW2025.bak), así que la restauramos en el mismo SQL Server 2025 que tenemos en Docker. Después corrimos el mismo script en Python, pero ahora sobre esta base: lee del catálogo del motor las tablas, columnas, llaves primarias y llaves foráneas, lo guarda en un archivo JSON y, con eso, otro script dibuja los diagramas con Graphviz.

Para saber cuáles tablas son hechos y cuáles son dimensiones nos fijamos en dos cosas. La primera es el nombre, porque Microsoft usa el prefijo Fact para los hechos y Dim para las dimensiones. La segunda, y creo que es la que de verdad lo confirma, son las llaves foráneas: las tablas de hechos son las que apuntan a varias dimensiones, mientras que las dimensiones no apuntan a ningún hecho, como mucho a otra dimensión.

## 3. La bodega en números

| Qué | Cuánto |
|---|---:|
| Tablas | 31 |
| Tablas de hechos | 10 |
| Dimensiones | 16 |
| Otras tablas (auxiliares) | 5 |
| Columnas | 359 |
| Llaves foráneas | 44 |
| Filas en total | 1.047.563 |
| Vistas | 5 |
| Funciones | 3 |
| Tamaño | 208 MB |

Todo está en un solo esquema (dbo), entonces aquí la separación no es por áreas como en la OLTP, sino por el prefijo Fact o Dim. Y algo curioso: aunque tiene menos de la mitad de las tablas que la OLTP, tiene más filas, porque las tablas de hechos crecen mucho. Solo FactProductInventory tiene 776.286 filas, que es el inventario de cada producto día por día.

Algunas cosas que se repiten en toda la bodega:

- Cada dimensión tiene su propia llave, un número que termina en Key (ProductKey, CustomerKey), y aparte guarda el código que el registro tenía en el sistema de origen, en una columna que termina en AlternateKey. O sea, la bodega no depende de los identificadores de la OLTP.
- Las fechas en los hechos se guardan como un número del tipo 20130115 (DateKey), que apunta a la dimensión de fechas.
- Muchos textos vienen en varios idiomas, por ejemplo EnglishProductName, SpanishProductName y FrenchProductName.
- Las tablas de hechos tienen sobre todo números y llaves; casi todo el texto descriptivo está en las dimensiones.

## 4. Diagrama del modelo dimensional

La Figura 1 muestra las 10 tablas de hechos (en naranja, a la izquierda) y las 16 dimensiones (en azul). Cada línea continua une un hecho con una dimensión que usa, y las punteadas son dimensiones que apuntan a otra dimensión, por ejemplo DimProduct, que apunta a DimProductSubcategory, y esta a DimProductCategory. Las líneas que salen y vuelven a la misma caja son jerarquías, como en DimEmployee, donde cada empleado apunta a su jefe.

![Figura 1. Hechos y dimensiones de AdventureWorksDW2025.](../diagrams/dw_00_bus_hechos_dimensiones.png)

Igual que en la tarea 1, este diagrama general no muestra las columnas para que se pueda leer. Por eso hicimos también un diagrama de estrella por cada tabla de hechos, con todas sus columnas, el tipo de dato y las marcas PK y FK. Aquí van los dos de ventas, que son los más importantes para el proyecto; los demás, y el modelo completo con todas las columnas, están en la carpeta adjunta.

![Figura 2. Estrella de ventas por internet (FactInternetSales).](../diagrams/dw_05_estrella_FactInternetSales.png)

![Figura 3. Estrella de ventas a revendedores (FactResellerSales).](../diagrams/dw_08_estrella_FactResellerSales.png)

## 5. Procesos de negocio que soporta la bodega

En una bodega, cada tabla de hechos corresponde más o menos a un proceso del negocio que se quiere medir. En esta encontramos nueve:

| Proceso | Tabla de hechos | Qué es cada fila | Filas |
|---|---|---|---:|
| Ventas por internet | FactInternetSales | Una línea de un pedido que un cliente hizo en la tienda en línea | 60.398 |
| Ventas a revendedores | FactResellerSales | Una línea de un pedido de una tienda revendedora, tomado por un vendedor | 60.855 |
| Motivos de compra por internet | FactInternetSalesReason | Un motivo de compra declarado para una línea de un pedido en línea | 64.515 |
| Cuotas de venta | FactSalesQuota | La meta de ventas de un vendedor en un trimestre | 163 |
| Finanzas | FactFinance | El valor de una cuenta contable en un mes, para una organización, un departamento y un escenario (real o presupuesto) | 39.409 |
| Inventario | FactProductInventory | Las existencias de un producto en un día: entradas, salidas y saldo | 776.286 |
| Tipos de cambio | FactCurrencyRate | La tasa de cambio de una moneda frente al dólar en un día | 14.264 |
| Centro de llamadas | FactCallCenter | Un turno de un día del call center: llamadas, pedidos, operadores y nivel de servicio | 120 |
| Encuestas a clientes | FactSurveyResponse | La respuesta de un cliente sobre una categoría de producto en una fecha | 2.727 |

Las dos de ventas son las principales, y además son las que vamos a reconstruir en la tarea 4. Tienen casi las mismas medidas: cantidad, precio unitario, descuento, costo del producto, monto de la venta, impuesto y flete. La diferencia es a quién se le vende: en internet el pedido se relaciona con un cliente (DimCustomer), y en revendedores con una tienda (DimReseller) y con el empleado que hizo la venta (DimEmployee).

También cambia la forma en que se registra cada proceso. Las ventas, los motivos de compra y las encuestas guardan cada transacción una por una. En cambio inventario, tipos de cambio, finanzas, cuotas y call center son más bien fotos periódicas: un saldo por día, por mes o por trimestre.

Hay una décima tabla de hechos, FactAdditionalInternationalProductDescription, pero creo que no es un proceso de negocio como tal: guarda la descripción de los productos en 64 idiomas (1.911 filas) y no está conectada con ninguna dimensión.

## 6. Datamarts

Un datamart es básicamente una parte de la bodega dedicada a un área de la empresa. En AdventureWorksDW no están separados físicamente, todo está en el mismo esquema, pero si agrupamos las tablas de hechos por área quedan estos seis:

| Datamart | Tablas de hechos | Dimensiones que usa |
|---|---|---|
| Ventas | FactInternetSales, FactResellerSales, FactInternetSalesReason, FactSalesQuota | DimDate, DimProduct, DimCustomer, DimReseller, DimEmployee, DimPromotion, DimCurrency, DimSalesTerritory, DimSalesReason |
| Finanzas | FactFinance | DimDate, DimAccount, DimOrganization, DimDepartmentGroup, DimScenario |
| Inventario | FactProductInventory | DimDate, DimProduct |
| Servicio al cliente | FactCallCenter | DimDate |
| Mercadeo | FactSurveyResponse (y la tabla ProspectiveBuyer) | DimDate, DimCustomer |
| Tipos de cambio | FactCurrencyRate | DimDate, DimCurrency |

Lo que conecta estos datamarts entre sí son las dimensiones que comparten, que se llaman dimensiones conformadas. DimDate la usan 8 de las 10 tablas de hechos, y DimProduct, DimCustomer, DimEmployee y DimCurrency aparecen en más de un datamart. Gracias a eso se pueden cruzar cosas, por ejemplo las ventas de un vendedor con su cuota, o lo que se vendió de un producto con su inventario.

## 7. Dimensiones

Son 16. Esta es la lista con lo que describe cada una y qué procesos la usan:

| Dimensión | Filas | Qué describe | La usan |
|---|---:|---|---|
| DimDate | 3.652 | El calendario de 2005 a 2014: día, mes, trimestre, semestre y año, tanto calendario como fiscal | 8 de las 10 tablas de hechos |
| DimProduct | 606 | Los productos: nombre, color, talla, peso, costo, precio, modelo y línea | Ventas e inventario |
| DimProductSubcategory | 37 | Subcategorías de producto | A través de DimProduct |
| DimProductCategory | 4 | Categorías: Bikes, Components, Clothing y Accessories | A través de DimProductSubcategory |
| DimCustomer | 18.484 | Clientes de la tienda en línea, con datos como ingresos, educación, ocupación e hijos | Ventas por internet y encuestas |
| DimReseller | 701 | Tiendas revendedoras: tipo de negocio, ventas anuales y número de empleados | Ventas a revendedores |
| DimGeography | 655 | Ciudad, estado o provincia y país | A través de DimCustomer y DimReseller |
| DimEmployee | 296 | Empleados, incluidos los vendedores, con su jefe | Ventas a revendedores y cuotas |
| DimSalesTerritory | 11 | Territorios de venta: región, país y grupo (Norteamérica, Europa y Pacífico) | Ventas |
| DimPromotion | 16 | Promociones y descuentos | Ventas |
| DimCurrency | 105 | Monedas | Ventas y tipos de cambio |
| DimSalesReason | 10 | Motivos de compra: precio, calidad, promoción, publicidad, etc. | Motivos de compra por internet |
| DimAccount | 99 | Plan de cuentas contables, con su cuenta padre | Finanzas |
| DimOrganization | 14 | Divisiones de la empresa por país o región, con su moneda | Finanzas |
| DimDepartmentGroup | 7 | Grupos de departamentos: ventas y mercadeo, manufactura, investigación, etc. | Finanzas |
| DimScenario | 3 | Escenario: real, presupuesto o pronóstico | Finanzas |

Además hay algunas cosas de cómo están armadas que vale la pena mencionar:

- DimDate es una dimensión de rol. Las dos tablas de ventas la usan tres veces: para la fecha del pedido, la de vencimiento y la de envío.
- No todo es una estrella pura. Algunas dimensiones se parten en varias tablas, lo que se llama copo de nieve: DimProduct apunta a DimProductSubcategory y esta a DimProductCategory, y los clientes y revendedores apuntan a DimGeography, que a su vez apunta a DimSalesTerritory.
- Hay jerarquías dentro de la misma tabla. En DimEmployee cada empleado apunta a su jefe, en DimAccount cada cuenta apunta a su cuenta padre, y lo mismo pasa con DimOrganization y DimDepartmentGroup.
- DimProduct y DimEmployee guardan historial. DimProduct tiene 606 filas, pero son solo 504 productos: cuando un producto cambia de costo o de precio no se sobrescribe, sino que se crea una fila nueva con su fecha de inicio y de fin (StartDate y EndDate). Con los empleados pasa igual: 296 filas para 290 personas. Esto se conoce como dimensión lentamente cambiante de tipo 2.

## 8. Otras tablas y objetos

Además de los hechos y las dimensiones, la bodega trae:

- Cinco tablas auxiliares: AdventureWorksDWBuildVersion (la versión de la base), DatabaseLog (bitácora de cambios de estructura, 96 registros), NewFactCurrencyRate (50 filas que usan los tutoriales de Microsoft para practicar cargas de tipos de cambio), ProspectiveBuyer (2.059 posibles clientes, pensada para minería de datos) y sysdiagrams (9 diagramas guardados por SQL Server Management Studio).
- Cinco vistas que preparan datos para minería de datos: vDMPrep, vTargetMail (para predecir quién compra una bicicleta), vTimeSeries (ventas en el tiempo por modelo y región), vAssocSeqOrders y vAssocSeqLineItems (productos que se compran juntos).
- Tres funciones pequeñas de apoyo para fechas y texto: udfBuildISO8601Date, udfMinimumDate y udfTwoDigitZeroFill.

El diccionario de datos completo (todas las columnas de las 31 tablas, con tipos y llaves) se entrega como archivo aparte: docs/anexos/diccionario_AdventureWorksDW2025.md.

---
title: "Tarea 3. Migración de la bodega de datos de SQL Server a PostgreSQL"
lang: es
portada_titulo: "MIGRACIÓN DE LA BODEGA DE DATOS A POSTGRESQL"
portada_entrega: "(Entrega 3)"
---

## 1. Introducción

En la tarea 2 describimos la bodega de datos AdventureWorksDW2025, que viene en SQL Server. En esta tarea había que investigar cómo se puede pasar una base de datos de SQL Server a PostgreSQL, hacer esa migración con la bodega y contar cómo fue el proceso.

La idea de una migración es que la base quede igual en el otro motor: las mismas tablas, los mismos datos y las mismas relaciones. Pero SQL Server y PostgreSQL no manejan exactamente el mismo SQL, así que hay cosas que toca traducir por el camino, y de eso se trata buena parte de este informe.

## 2. Cómo se puede migrar de SQL Server a PostgreSQL

Una migración tiene básicamente cuatro partes: la estructura (tablas, tipos de datos, llaves e índices), los datos, el código que vive dentro de la base (vistas, funciones, procedimientos y triggers) y la validación, o sea, comprobar que todo llegó bien. Investigando encontramos varias formas de hacerlo:

| Opción | Qué es | Qué migra | Lo bueno y lo malo |
|---|---|---|---|
| pgloader | Herramienta gratuita de código abierto | Estructura y datos | Con un solo comando se conecta a SQL Server y copia todo a PostgreSQL. Es muy rápida, pero no traduce las vistas ni los procedimientos. |
| AWS Schema Conversion Tool y AWS DMS | Herramientas de Amazon | Estructura, datos y parte del código | La primera traduce la estructura y buena parte del código, y avisa qué hay que corregir a mano; la segunda copia los datos. Está pensada para migrar a la nube de Amazon. |
| Babelfish for Aurora PostgreSQL | Servicio de Amazon | No migra, hace compatible | Le enseña a PostgreSQL a entender el SQL de SQL Server, para que las aplicaciones sigan funcionando sin reescribirlas. |
| sqlserver2pgsql | Script gratuito escrito en Perl | Estructura y datos | Convierte el script de creación de SQL Server a PostgreSQL y prepara la copia de los datos. |
| Exportar a CSV y cargar con COPY | Herramientas propias de cada motor | Solo datos | Se exporta cada tabla a un archivo y se carga en PostgreSQL. Es simple, pero las tablas y los tipos hay que crearlos a mano. |
| Script propio | Un programa hecho por uno mismo, por ejemplo en Python | Lo que uno programe | Da control total y se puede revisar cada paso, pero toca programar la traducción de los tipos de datos. |

Pues, con casi todas las opciones queda algo de trabajo manual: el código de las vistas y funciones casi nunca se traduce solo, y siempre toca comprobar al final que los datos coincidan.

Además, sin importar la opción, hay diferencias entre los dos motores que hay que tener en cuenta:

- Algunos tipos de datos de SQL Server no existen en PostgreSQL, como tinyint, money o bit, y hay que cambiarlos por otros equivalentes.
- El esquema por defecto de SQL Server se llama dbo y el de PostgreSQL se llama public.
- En PostgreSQL lo más práctico es tener los nombres de tablas y columnas en minúsculas, porque si no hay que escribirlos entre comillas en cada consulta.
- Las columnas autonuméricas (IDENTITY) se crean de otra forma y, después de cargar los datos, hay que ajustar su contador.
- El SQL de las vistas y funciones cambia: las funciones de fechas, la forma de unir textos, las conversiones de tipos, etc.

## 3. Qué opción escogimos y por qué

Escogimos pgloader. Es gratuita, es de las herramientas más usadas para pasar bases de datos a PostgreSQL, se conecta directamente a SQL Server y, con un solo archivo de configuración, hace casi todo: crea las tablas, traduce los tipos de datos, copia los datos, crea los índices y las llaves, y ajusta los contadores de las columnas autonuméricas. Para una tarea como esta no tenía mucho sentido programar todo eso desde cero.

El destino fue PostgreSQL 16, instalado en el mismo computador, en una base nueva que llamamos adventureworks_dw.

## 4. Cómo hicimos la migración

El proceso tuvo cuatro pasos:

1. **Tener pgloader listo.** Usamos la imagen oficial de pgloader en Docker, así no hubo que instalar nada más en el computador. Como SQL Server ya lo teníamos corriendo en Docker, pues encajó bien.
2. **Preparar una copia de la bodega.** pgloader lee las columnas de tipo money con solo 2 decimales, y en la bodega esos valores tienen 4 (por ejemplo, un precio de 699,0982). Para no perder esos decimales, restauramos una copia de la bodega en SQL Server y en esa copia cambiamos las 25 columnas money por decimal(19,4), que guarda los mismos 4 decimales y que pgloader sí copia completos. La bodega original no se tocó.
3. **Escribir el archivo de configuración** que le dice a pgloader qué hacer.
4. **Ejecutar la migración** con un solo comando.

El archivo de configuración quedó así:

```
LOAD DATABASE
     FROM mssql://sa:contraseña@host.docker.internal:1433/AdventureWorksDW2025_pg
     INTO postgresql://cloudnonic@host.docker.internal:5432/adventureworks_dw

 WITH include drop, create tables, create indexes, foreign keys,
      reset sequences, downcase identifiers

 CAST type datetime to timestamp drop typemod

 EXCLUDING TABLE NAMES LIKE 'sysdiagrams' IN SCHEMA 'dbo'

 ALTER SCHEMA 'dbo' RENAME TO 'public';
```

Lo que dice cada parte:

- **FROM e INTO** indican de dónde salen los datos (la copia de la bodega en SQL Server) y a dónde llegan (la base adventureworks_dw en PostgreSQL). host.docker.internal es la forma de llegar al computador desde dentro de Docker.
- **WITH** son las tareas que queremos que haga: borrar y crear las tablas si ya existían, crear los índices y las llaves foráneas, ajustar los contadores de las columnas autonuméricas y pasar todos los nombres a minúsculas.
- **CAST** cambia una regla de traducción. Por defecto pgloader convierte datetime en timestamp con zona horaria, pero en SQL Server esas fechas no tienen zona horaria, así que le pedimos que use timestamp normal.
- **EXCLUDING** deja por fuera la tabla sysdiagrams, que es interna de SQL Server Management Studio y no tiene datos del negocio.
- **ALTER SCHEMA** hace que las tablas queden en el esquema public de PostgreSQL y no en uno llamado dbo.

Y el comando para ejecutarlo fue:

```
docker run --rm --platform linux/amd64 \
    -v "$PWD/sql:/sql" ghcr.io/dimitri/pgloader:latest \
    pgloader /sql/pgloader_adventureworks_dw.load
```

La traducción de los tipos de datos la hizo pgloader solo, salvo la de datetime, y quedó así:

| En SQL Server | En PostgreSQL | Columnas |
|---|---|---:|
| int | integer | 91 |
| tinyint y smallint | smallint, porque PostgreSQL no tiene tinyint | 38 |
| bit | boolean | 6 |
| money (convertido antes a decimal(19,4)) | numeric | 25 |
| float y real | double precision y real | 12 |
| nvarchar, varchar, nchar y char | text | 151 |
| datetime | timestamp | 18 |
| date | date | 9 |
| varbinary | bytea | 3 |
| xml | xml | 1 |

Algunos detalles más que vale la pena mencionar:

- Todos los textos quedaron como text, que en PostgreSQL no tiene largo máximo. Funciona igual de bien que varchar, así que lo dejamos así.
- Tres tablas no tienen llave primaria en SQL Server: FactFinance, NewFactCurrencyRate y AdventureWorksDWBuildVersion. En PostgreSQL quedaron igual.

## 5. Vistas y funciones

pgloader solo migra tablas y datos. Las 5 vistas y las 3 funciones de la bodega están escritas en el SQL de SQL Server (T-SQL), y creo que ninguna de las herramientas que vimos las traduce de forma confiable, así que las pasamos a mano. Algunos ejemplos de lo que cambió:

| En SQL Server | En PostgreSQL | Para qué |
|---|---|---|
| DateDiff(yy, BirthDate, GetDate()) con ajustes por mes y día | EXTRACT(YEAR FROM age(CURRENT_DATE, birthdate)) | Calcular la edad del cliente |
| Left(Model, 1) + Right(Model, 3) | left(model, 1) \|\| right(model, 3) | Unir textos |
| Convert(Integer, CalendarYear) | calendaryear::int | Convertir tipos |
| udfBuildISO8601Date, que arma la fecha como texto | make_timestamp(año, mes, día, 0, 0, 0) | Armar una fecha |
| udfTwoDigitZeroFill, con IF y ELSE | lpad(n::text, 2, \'0\') | Rellenar con ceros |
| udfMinimumDate, con IF y ELSE | LEAST(x, y) | La menor de dos fechas |
| FiscalYear = \'2013\' | fiscalyear = 2013 | Comparar el año, porque PostgreSQL no compara texto con número |

Al final comprobamos que cada vista devolviera exactamente lo mismo en los dos motores:

| Vista | Para qué sirve | Filas en SQL Server | Filas en PostgreSQL |
|---|---|---:|---:|
| vDMPrep | Base de las demás vistas de minería de datos | 60.398 | 60.398 |
| vTargetMail | Clientes que compran o no una bicicleta | 18.484 | 18.484 |
| vTimeSeries | Ventas por modelo, región y mes | 370 | 370 |
| vAssocSeqOrders | Pedidos del año fiscal 2013 | 13.006 | 13.006 |
| vAssocSeqLineItems | Líneas de esos mismos pedidos | 32.166 | 32.166 |

## 6. Resultados

Al terminar, pgloader muestra un resumen con lo que hizo. Este fue el de la migración final:

| Qué | Resultado |
|---|---|
| Tablas migradas | 30, todas menos sysdiagrams |
| Filas copiadas | 1.047.554 |
| Errores | 0 |
| Llaves primarias | 27 |
| Llaves foráneas | 44 |
| Índices | 37 |
| Contadores autonuméricos ajustados | 21 |
| Tiempo total | 8,5 segundos |
| Tamaño en PostgreSQL | 119 MB (en SQL Server ocupa 208 MB) |

Las 1.047.554 filas son todas las de la bodega menos las 9 de sysdiagrams, que dejamos por fuera. Y algo que nos sorprendió fue lo rápido que fue: la tabla más grande, FactProductInventory, con 776.286 filas, se copió en menos de 4 segundos. Creo que es porque pgloader carga los datos con COPY y copia varias tablas al mismo tiempo.

Además de ese resumen, lo comprobamos por nuestra cuenta con consultas en los dos motores. Contamos las filas de las 30 tablas y en todas dio lo mismo, y para las tablas principales sumamos también una columna numérica, para confirmar que los valores llegaron exactos, con todos sus decimales:

| Tabla | Filas en SQL Server | Filas en PostgreSQL | Columna sumada | Suma, igual en los dos |
|---|---:|---:|---|---:|
| DimCustomer | 18.484 | 18.484 | YearlyIncome | 1.059.240.000 |
| DimProduct | 606 | 606 | StandardCost | 171.535,0024 |
| DimDate | 3.652 | 3.652 | DateKey | 73.389.389.838 |
| FactInternetSales | 60.398 | 60.398 | SalesAmount | 29.358.677,2207 |
| FactResellerSales | 60.855 | 60.855 | SalesAmount | 80.450.596,9823 |
| FactFinance | 39.409 | 39.409 | Amount | 1.358.640.412,70 |
| FactProductInventory | 776.286 | 776.286 | UnitsBalance | 333.869.496 |

Por último, volvimos a sacar el diagrama de hechos y dimensiones, pero esta vez leyendo el catálogo de PostgreSQL. Sale igual al de la tarea 2, solo que con los nombres en minúsculas, y eso muestra que las 44 relaciones llegaron completas.

![Figura 1. Hechos y dimensiones de la bodega, leídos desde PostgreSQL después de la migración.](../diagrams/pg_00_bus_adventureworks_dw.png)

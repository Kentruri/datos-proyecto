---
title: "Tarea 5. Módulo de visualización de los datamarts Internet Sales y Reseller Sales"
subtitle: "Introducción a Ciencia de Datos – Universidad del Valle"
author: "Kevin"
date: "Diciembre de 2026"
lang: es
---

## 1. Objetivo

La tarea 5 pide un módulo de visualización de datos que permita sacar reportes de los datamarts de ventas por internet y ventas por revendedores. Se construyó una aplicación web interactiva (`dashboard/app.py`) con **Streamlit** y **Plotly** que consulta el datamart en PostgreSQL (`aw_datamart`) producido por la herramienta ETL de la tarea 4. La aplicación ofrece seis vistas: un resumen ejecutivo, una vista por cada datamart, un comparativo de canales, un explorador de reportes con consultas SQL y una vista informativa sobre el datamart.

## 2. Arquitectura

```
PostgreSQL (aw_datamart)  ──SQLAlchemy/psycopg──▶  app.py (Streamlit)  ──Plotly──▶  navegador (http://localhost:8501)
      esquema estrella          consultas SQL          filtros en pandas          gráficos interactivos + tablas + CSV
```

- **Acceso a datos.** Dos consultas SQL unen cada tabla de hechos con sus dimensiones (fecha, producto, cliente o revendedor y empleado, territorio, promoción y moneda) y traen las 60.398 y 60.919 líneas a memoria una sola vez; el resultado se guarda en la caché de Streamlit (`st.cache_data`, 10 minutos) y los filtros se aplican en pandas, por lo que cambiar un filtro es instantáneo. Una tercera consulta trae la tabla puente de motivos de compra. El botón "Refrescar datos" invalida la caché tras una nueva corrida del ETL.
- **Filtros.** Cada vista tiene **una sola fila de filtros** (año, región, país, categoría y, según la vista, ingreso y ocupación del cliente o tipo de revendedor y vendedor) que gobierna todos los gráficos y tablas de la vista.
- **Gráficos.** Las funciones `fig_*` son puras (reciben un DataFrame y devuelven la figura y la tabla de datos), lo que permite probarlas sin interfaz. Cada gráfico tiene un desplegable "Ver datos de este gráfico" con la tabla equivalente y un botón de descarga en CSV, de modo que ningún valor depende únicamente del color o del cursor.
- **Configuración.** `.streamlit/config.toml` fija el tema claro y el puerto; las conexiones se leen del archivo `.env` compartido con el ETL.

## 3. Principios de diseño visual aplicados

Se siguieron reglas de visualización de datos orientadas a legibilidad y accesibilidad:

- **La forma sigue a la pregunta.** Cifras clave en tarjetas (ventas, pedidos, unidades, ticket promedio, margen bruto); tendencias en líneas; comparaciones de magnitud en barras ordenadas; estacionalidad en un mapa de calor año × mes; distribución geográfica en un mapa coroplético; comparaciones de dos canales en barras agrupadas. No se usan gráficos de pastel ni ejes dobles.
- **El color sigue a la entidad, nunca a la posición.** Paleta categórica fija y validada para daltonismo: el canal Internet es siempre azul y Revendedores siempre naranja, en todas las vistas; las categorías de producto y los tipos de revendedor tienen colores fijos propios; los rangos de ingreso usan una rampa ordinal de un solo tono (más oscuro = mayor ingreso); las escalas de magnitud (mapa de calor y mapa) usan una rampa secuencial azul.
- **Marcas finas y cromo recesivo.** Líneas de 2 px, barras con separación, rejilla de un solo tono apenas visible, tipografía del sistema, leyenda presente siempre que hay dos o más series, etiquetas emergentes al pasar el cursor.
- **Equivalente accesible.** Tabla de datos y descarga CSV por gráfico, y vista de detalle de líneas de pedido descargable.

## 4. Vistas del módulo

### 4.1 Resumen ejecutivo

Cifras de ambos canales combinados con el desglose por canal, ventas mensuales por canal (líneas), ventas por año y canal (barras agrupadas), ventas por categoría y por región (barras agrupadas por canal) y mapa de ventas por país.

![Figura 1. Vista Resumen ejecutivo.](img/dashboard_01_resumen.png){height=82%}

### 4.2 Ventas por Internet

Reportes del datamart Internet Sales: indicadores (incluido el número de clientes), ventas mensuales, estacionalidad año × mes, ventas por categoría, subcategoría (top 10) y producto (top 10), mapa y barras por territorio, y un bloque de **perfil del cliente** que aprovecha la demografía extraída del XML del OLTP: ventas por rango de ingreso, ocupación, nivel educativo, número de hijos y distancia al trabajo, además de los **motivos de compra** declarados (tabla puente). Al final, el detalle de líneas de pedido filtradas con descarga completa en CSV.

![Figura 2. Vista Ventas por Internet.](img/dashboard_02_internet.png){height=82%}

### 4.3 Ventas por Revendedores

Reportes del datamart Reseller Sales: indicadores (incluidos revendedores activos y descuento medio), ventas mensuales y estacionalidad, ventas por tipo de revendedor, revendedores principales (top 15), ventas por vendedor, por categoría y subcategoría, **margen bruto por categoría**, mapa por país y ventas por promoción aplicada (descuentos por volumen), más el detalle de líneas.

![Figura 3. Vista Ventas por Revendedores.](img/dashboard_03_revendedores.png){height=82%}

### 4.4 Comparativo de canales

Tabla comparativa (ventas, pedidos, líneas, unidades, ticket promedio, líneas por pedido, descuento medio y margen bruto) y gráficos de ambos canales lado a lado: mensual, anual, por categoría, por territorio y margen bruto por categoría de cada canal. Esta vista es posible porque las dimensiones de fecha, producto, territorio, promoción y moneda son conformadas.

![Figura 4. Vista Comparativo de canales.](img/dashboard_04_comparativo.png){height=82%}

### 4.5 Explorador y consultas

Generador de reportes a la medida: el usuario elige el datamart, una o varias dimensiones para agrupar (año, año fiscal, trimestre, mes, categoría, subcategoría, producto, modelo, color, línea, región, país, territorio, promoción, moneda y, según el datamart, atributos del cliente o del revendedor y vendedor), las medidas (ventas, unidades, pedidos, líneas, descuento, costo, margen bruto, impuesto, flete, precio medio) y los filtros; obtiene la tabla agregada, su gráfico y la descarga en CSV. Además incluye un editor de **consultas SQL de solo lectura** sobre el esquema estrella, con un ejemplo precargado (ventas por año y categoría), para reportes que el generador no cubra.

![Figura 5. Vista Explorador y consultas.](img/dashboard_05_explorador.png){height=82%}

### 4.6 Acerca del datamart

Describe el origen de los datos, muestra el número de filas por tabla, la bitácora de corridas del ETL (`etl_run_log`) y los diagramas de estrella de ambos datamarts.

![Figura 6. Vista Acerca del datamart.](img/dashboard_06_acerca.png){height=82%}

## 5. Ejemplos de reportes y hallazgos

- Las ventas totales del período (mayo de 2022 a junio de 2025) suman 109,8 millones de dólares: 29,4 millones por internet (27.659 pedidos, ticket promedio de 1.061 dólares) y 80,5 millones por revendedores (3.806 pedidos, ticket promedio de 21.147 dólares).
- El canal de internet es mucho más rentable: margen bruto de 41,1 % frente a 0,6 % en revendedores, donde los descuentos por volumen y el precio a distribuidor dejan las ventas casi al costo estándar.
- Las bicicletas concentran la mayor parte de las ventas por internet; en revendedores pesan más los componentes, y son la categoría de menor margen.
- La estacionalidad es marcada en revendedores (picos semestrales) y creciente en internet a partir de 2024.
- Por geografía, Estados Unidos y Australia lideran las ventas por internet; en revendedores dominan Estados Unidos y Canadá.

## 6. Ejecución y pruebas

```
streamlit run dashboard/app.py          # abre http://localhost:8501
python dashboard/smoke_test.py          # construye todas las figuras con datos reales, sin interfaz
python dashboard/test_app.py            # recorre las seis vistas con el harness de pruebas de Streamlit
python dashboard/screenshots.py         # capturas de pantalla con Chromium headless (Playwright)
```

La prueba de integración (`test_app.py`) ejecuta la aplicación en modo headless, navega por las seis vistas, aplica un filtro de año y ejecuta la consulta SQL de ejemplo, verificando que no se produzcan excepciones ni mensajes de error; las capturas de este documento se generaron con `screenshots.py`.

## 7. Conclusiones

El módulo entrega reportes interactivos y descargables de los dos datamarts desde una sola aplicación, con filtros coherentes, gráficos accesibles y un generador de reportes que cubre cualquier combinación de dimensiones y medidas del esquema estrella. Al leer directamente el datamart de PostgreSQL, cualquier nueva corrida del ETL se refleja en los reportes sin cambios en el código.

## Referencias

- Streamlit documentation: https://docs.streamlit.io/
- Plotly Python documentation: https://plotly.com/python/
- Few, S. (2013). *Information Dashboard Design*, 2.ª ed. Analytics Press.
- Kimball, R. y Ross, M. (2013). *The Data Warehouse Toolkit*, 3.ª ed. Wiley.

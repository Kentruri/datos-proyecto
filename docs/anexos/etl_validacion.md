# Validación del ETL (corrida 20261209_143025)

Fecha: 2026-12-09 14:30 · Resultado global: **OK**

## 1. Filas cargadas por tabla

| Tabla | Filas |
|---|---:|
| dim_date | 1,462 |
| dim_sales_territory | 11 |
| dim_currency | 106 |
| dim_promotion | 17 |
| dim_sales_reason | 11 |
| dim_product | 607 |
| dim_customer | 18,485 |
| dim_reseller | 702 |
| dim_employee | 291 |
| fact_internet_sales | 60,398 |
| fact_reseller_sales | 60,919 |
| bridge_internet_sales_reason | 27,647 |

## 2. Conciliación con la base operacional (SQL Server)

| Grupo | Control | OLTP | Datamart | Estado |
|---|---|---:|---:|:-:|
| Internet Sales | líneas de pedido | 60,398 | 60,398 | OK |
| Internet Sales | pedidos distintos | 27,659 | 27,659 | OK |
| Internet Sales | cantidad total | 60,398.00 | 60,398.00 | OK |
| Internet Sales | ventas (SUM LineTotal vs SUM sales_amount) | 29,358,677.22 | 29,358,677.22 | OK |
| Internet Sales | ventas (SUM SubTotal vs SUM extended-discount) | 29,358,677.22 | 29,358,677.22 | OK |
| Internet Sales | impuesto (encabezados vs prorrateado) | 2,348,694.23 | 2,348,694.23 | OK |
| Internet Sales | flete (encabezados vs prorrateado) | 733,967.67 | 733,967.67 | OK |
| Reseller Sales | líneas de pedido | 60,919 | 60,919 | OK |
| Reseller Sales | pedidos distintos | 3,806 | 3,806 | OK |
| Reseller Sales | cantidad total | 214,516.00 | 214,516.00 | OK |
| Reseller Sales | ventas (SUM LineTotal vs SUM sales_amount) | 80,487,704.18 | 80,487,704.19 | OK |
| Reseller Sales | ventas (SUM SubTotal vs SUM extended-discount) | 80,487,704.18 | 80,487,704.19 | OK |
| Reseller Sales | impuesto (encabezados vs prorrateado) | 7,838,280.23 | 7,838,280.23 | OK |
| Reseller Sales | flete (encabezados vs prorrateado) | 2,449,462.58 | 2,449,462.58 | OK |
| fact_internet_sales | filas con product_key = -1 (desconocido) | 0 | 0 | OK |
| fact_internet_sales | filas con customer_key = -1 (desconocido) | 0 | 0 | OK |
| fact_internet_sales | filas con promotion_key = -1 (desconocido) | 0 | 0 | OK |
| fact_internet_sales | filas con currency_key = -1 (desconocido) | 0 | 0 | OK |
| fact_internet_sales | filas con sales_territory_key = -1 (desconocido) | 0 | 0 | OK |
| fact_reseller_sales | filas con product_key = -1 (desconocido) | 0 | 0 | OK |
| fact_reseller_sales | filas con reseller_key = -1 (desconocido) | 0 | 0 | OK |
| fact_reseller_sales | filas con employee_key = -1 (desconocido) | 0 | 0 | OK |
| fact_reseller_sales | filas con promotion_key = -1 (desconocido) | 0 | 0 | OK |
| fact_reseller_sales | filas con currency_key = -1 (desconocido) | 0 | 0 | OK |
| fact_reseller_sales | filas con sales_territory_key = -1 (desconocido) | 0 | 0 | OK |
| bridge_internet_sales_reason | motivos sin pedido en fact_internet_sales | 0 | 0 | OK |

## 3. Controles de calidad de la transformación

| Tabla | Control | Valor | Esperado |
|---|---|---:|---:|
| fact_internet_sales | líneas con product_key desconocido (-1) | 0 | 0 |
| fact_internet_sales | líneas con customer_key desconocido (-1) | 0 | 0 |
| fact_internet_sales | líneas con promotion_key desconocido (-1) | 0 | 0 |
| fact_internet_sales | líneas con currency_key desconocido (-1) | 0 | 0 |
| fact_internet_sales | líneas con sales_territory_key desconocido (-1) | 0 | 0 |
| fact_internet_sales | líneas con sales_amount ≠ extended_amount - discount_amount (tolerancia 0,01) | 0 | 0 |
| fact_internet_sales | líneas duplicadas (pedido, línea) | 0 | 0 |
| fact_internet_sales | líneas con cantidad <= 0 | 0 | 0 |
| fact_reseller_sales | líneas con product_key desconocido (-1) | 0 | 0 |
| fact_reseller_sales | líneas con reseller_key desconocido (-1) | 0 | 0 |
| fact_reseller_sales | líneas con employee_key desconocido (-1) | 0 | 0 |
| fact_reseller_sales | líneas con promotion_key desconocido (-1) | 0 | 0 |
| fact_reseller_sales | líneas con currency_key desconocido (-1) | 0 | 0 |
| fact_reseller_sales | líneas con sales_territory_key desconocido (-1) | 0 | 0 |
| fact_reseller_sales | líneas con sales_amount ≠ extended_amount - discount_amount (tolerancia 0,01) | 0 | 0 |
| fact_reseller_sales | líneas duplicadas (pedido, línea) | 0 | 0 |
| fact_reseller_sales | líneas con cantidad <= 0 | 0 | 0 |
| ambas | impuesto prorrateado - impuesto de encabezados (diferencia absoluta) | 0.0 | 0 |
| ambas | flete prorrateado - flete de encabezados (diferencia absoluta) | 0.0 | 0 |
| ambas | líneas que usaron versión de producto fuera de su vigencia (respaldo a la más cercana) | 64 | informativo |

## 4. Comparación informativa con la bodega oficial AdventureWorksDW2025 (migrada a PostgreSQL)

La bodega oficial se generó con otro proceso y otra versión de los datos, por lo que no se espera igualdad exacta.

| Tabla del datamart | Tabla de la DW oficial | Filas DW | Filas datamart | Ventas DW | Ventas datamart | Unidades DW | Unidades datamart |
|---|---|---:|---:|---:|---:|---:|---:|
| fact_internet_sales | factinternetsales | 60,398 | 60,398 | 29,358,677.22 | 29,358,677.22 | 60,398 | 60,398 |
| fact_reseller_sales | factresellersales | 60,855 | 60,919 | 80,450,596.98 | 80,487,704.19 | 214,378 | 214,516 |

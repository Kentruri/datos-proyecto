-- La bodega (aw_datamart) ya llena: filas por tabla y una consulta de negocio.
-- Uso: psql -h localhost -d aw_datamart -f sql/demo_bodega.sql

\echo ''
\echo 'Tablas de la bodega y sus filas'
SELECT tabla, filas FROM (
SELECT 1 AS n, 'dim_date' AS tabla, count(*) AS filas FROM dim_date
UNION ALL SELECT 2, 'dim_product', count(*) FROM dim_product
UNION ALL SELECT 3, 'dim_customer', count(*) FROM dim_customer
UNION ALL SELECT 4, 'dim_reseller', count(*) FROM dim_reseller
UNION ALL SELECT 5, 'dim_employee', count(*) FROM dim_employee
UNION ALL SELECT 6, 'dim_sales_territory', count(*) FROM dim_sales_territory
UNION ALL SELECT 7, 'dim_promotion', count(*) FROM dim_promotion
UNION ALL SELECT 8, 'dim_currency', count(*) FROM dim_currency
UNION ALL SELECT 9, 'dim_sales_reason', count(*) FROM dim_sales_reason
UNION ALL SELECT 10, 'fact_internet_sales', count(*) FROM fact_internet_sales
UNION ALL SELECT 11, 'fact_reseller_sales', count(*) FROM fact_reseller_sales
UNION ALL SELECT 12, 'bridge_internet_sales_reason', count(*) FROM bridge_internet_sales_reason
) t ORDER BY n;

\echo 'La bodega ya responde preguntas: ventas por año y canal (USD)'
SELECT d.calendar_year AS anio,
       to_char(sum(i.internet), 'FM999G999G999') AS internet,
       to_char(sum(i.revendedores), 'FM999G999G999') AS revendedores,
       to_char(sum(i.internet + i.revendedores), 'FM999G999G999') AS total
FROM (
    SELECT order_date_key, sales_amount AS internet, 0 AS revendedores FROM fact_internet_sales
    UNION ALL
    SELECT order_date_key, 0, sales_amount FROM fact_reseller_sales
) i
JOIN dim_date d ON d.date_key = i.order_date_key
GROUP BY d.calendar_year
ORDER BY d.calendar_year;

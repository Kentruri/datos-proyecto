-- Demo de las columnas de control del datamart.
-- Uso: psql -h /tmp -d aw_datamart -f sql/demo_control.sql

\echo '1) Cada fila sabe en que corrida del ETL entro y cuando'
SELECT sales_order_number, product_key, sales_amount, etl_run_id, etl_fecha_carga
FROM fact_internet_sales
WHERE sales_order_number = 'SO51176';

\echo '2) La bitacora de esa corrida (etl_run_log): que cargo, cuantas filas y si salio bien'
SELECT object_name AS tabla, rows_affected AS filas_cargadas, status, finished_at
FROM etl_run_log
WHERE step = 'load' AND run_id = (SELECT max(run_id) FROM etl_run_log)
ORDER BY log_id;

\echo '3) Cruce: filas que hay en la tabla vs filas que la bitacora dice que se cargaron'
SELECT f.etl_run_id, count(*) AS filas_en_tabla, l.rows_affected AS filas_segun_bitacora,
       CASE WHEN count(*) = l.rows_affected THEN 'OK' ELSE 'NO CUADRA' END AS estado
FROM fact_internet_sales f
JOIN etl_run_log l ON l.run_id = f.etl_run_id AND l.step = 'load' AND l.object_name = 'fact_internet_sales'
GROUP BY f.etl_run_id, l.rows_affected;

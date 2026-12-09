# Diccionario de datos: aw_datamart

Extraído el 2026-09-27T17:04:05 · 1 esquemas · 13 tablas · 232 columnas · 19 llaves foráneas · 170,670 filas

## Esquema public

| Tabla | Filas | Columnas | Descripción |
|---|---:|---:|---|
| bridge_internet_sales_reason | 27,647 | 2 | Tabla puente pedido-motivo de compra (relación muchos a muchos con fact_internet_sales por sales_order_number). |
| dim_currency | 106 | 3 | Moneda en la que se registró el pedido (USD si el pedido no tiene tasa de cambio). |
| dim_customer | 18,485 | 34 | Cliente individual (compra por internet). Demografía extraída del XML Person.Person.Demographics; dirección de tipo Home. |
| dim_date | 1,462 | 18 | Dimensión de tiempo (calendario y fiscal). Dimensión de rol: fecha de pedido, vencimiento y envío. |
| dim_employee | 291 | 28 | Empleado; los vendedores (is_sales_person) son quienes atienden las ventas por revendedor. Jerarquía de mando vía manager_employee_key. |
| dim_product | 607 | 34 | Producto con jerarquía categoría > subcategoría > modelo > producto. SCD tipo 2 por cambios de precio/costo (Production.ProductListPriceHistory y ProductCostHistory). |
| dim_promotion | 17 | 10 | Promoción u oferta especial aplicada a la línea de pedido. |
| dim_reseller | 702 | 25 | Revendedor (tienda). Datos del negocio extraídos del XML Sales.Store.Demographics; dirección de tipo Main Office. |
| dim_sales_reason | 11 | 4 | Motivo de compra declarado por el cliente (solo ventas por internet). |
| dim_sales_territory | 11 | 6 | Territorio de ventas (jerarquía grupo > país > territorio). Conformada entre ambos hechos. |
| etl_run_log | 14 | 9 |  |
| fact_internet_sales | 60,398 | 29 | Ventas por internet. Grano: una fila por línea de pedido de venta realizado en línea (OnlineOrderFlag = 1) por un cliente individual. |
| fact_reseller_sales | 60,919 | 30 | Ventas por revendedores. Grano: una fila por línea de pedido de venta tomado por un vendedor (OnlineOrderFlag = 0) a una tienda revendedora. |

### public.bridge_internet_sales_reason

Tabla puente pedido-motivo de compra (relación muchos a muchos con fact_internet_sales por sales_order_number).

*Filas: 27,647 · Columnas: 2 · Llave primaria: sales_reason_key, sales_order_number · FKs salientes: 1 · Referenciada por: 0*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| sales_order_number | character varying(25) | no | PK |  |
| sales_reason_key | integer | no | PK, FK → public.dim_sales_reason.sales_reason_key |  |

### public.dim_currency

Moneda en la que se registró el pedido (USD si el pedido no tiene tasa de cambio).

*Filas: 106 · Columnas: 3 · Llave primaria: currency_key · FKs salientes: 0 · Referenciada por: 2*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| currency_key | integer | no | PK |  |
| currency_code | character(3) | no |  |  |
| currency_name | character varying(50) | no |  |  |

Referenciada por: public.fact_internet_sales, public.fact_reseller_sales

### public.dim_customer

Cliente individual (compra por internet). Demografía extraída del XML Person.Person.Demographics; dirección de tipo Home.

*Filas: 18,485 · Columnas: 34 · Llave primaria: customer_key · FKs salientes: 0 · Referenciada por: 1*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| customer_key | integer | no | PK |  |
| customer_id | integer | no |  |  |
| person_id | integer | sí |  |  |
| account_number | character varying(10) | no |  |  |
| title | character varying(8) | sí |  |  |
| first_name | character varying(50) | no |  |  |
| middle_name | character varying(50) | sí |  |  |
| last_name | character varying(50) | no |  |  |
| suffix | character varying(10) | sí |  |  |
| full_name | character varying(160) | no |  |  |
| email_address | character varying(50) | sí |  |  |
| phone | character varying(25) | sí |  |  |
| birth_date | date | sí |  |  |
| marital_status | character(1) | sí |  |  |
| gender | character(1) | sí |  |  |
| yearly_income | character varying(25) | sí |  |  |
| total_children | smallint | sí |  |  |
| number_children_at_home | smallint | sí |  |  |
| education | character varying(40) | sí |  |  |
| occupation | character varying(100) | sí |  |  |
| house_owner_flag | boolean | sí |  |  |
| number_cars_owned | smallint | sí |  |  |
| commute_distance | character varying(15) | sí |  |  |
| date_first_purchase | date | sí |  |  |
| total_purchase_ytd | numeric(19,4) | sí |  |  |
| address_line1 | character varying(60) | sí |  |  |
| address_line2 | character varying(60) | sí |  |  |
| city | character varying(30) | sí |  |  |
| state_province_code | character varying(3) | sí |  |  |
| state_province_name | character varying(50) | sí |  |  |
| country_region_code | character varying(3) | sí |  |  |
| country_region_name | character varying(50) | sí |  |  |
| postal_code | character varying(15) | sí |  |  |
| territory_name | character varying(50) | sí |  |  |

Referenciada por: public.fact_internet_sales

### public.dim_date

Dimensión de tiempo (calendario y fiscal). Dimensión de rol: fecha de pedido, vencimiento y envío.

*Filas: 1,462 · Columnas: 18 · Llave primaria: date_key · FKs salientes: 0 · Referenciada por: 2*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| date_key | integer | no | PK |  |
| full_date | date | no |  |  |
| day_of_week | smallint | no |  |  |
| day_name | character varying(10) | no |  |  |
| day_name_es | character varying(15) | no |  |  |
| day_of_month | smallint | no |  |  |
| day_of_year | smallint | no |  |  |
| week_of_year | smallint | no |  |  |
| month_number | smallint | no |  |  |
| month_name | character varying(10) | no |  |  |
| month_name_es | character varying(15) | no |  |  |
| calendar_quarter | smallint | no |  |  |
| calendar_year | smallint | no |  |  |
| calendar_semester | smallint | no |  |  |
| fiscal_quarter | smallint | no |  |  |
| fiscal_year | smallint | no |  |  |
| fiscal_semester | smallint | no |  |  |
| is_weekend | boolean | no |  |  |

Referenciada por: public.fact_internet_sales, public.fact_reseller_sales

### public.dim_employee

Empleado; los vendedores (is_sales_person) son quienes atienden las ventas por revendedor. Jerarquía de mando vía manager_employee_key.

*Filas: 291 · Columnas: 28 · Llave primaria: employee_key · FKs salientes: 1 · Referenciada por: 2*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| employee_key | integer | no | PK |  |
| business_entity_id | integer | no |  |  |
| national_id_number | character varying(15) | sí |  |  |
| login_id | character varying(256) | sí |  |  |
| first_name | character varying(50) | no |  |  |
| middle_name | character varying(50) | sí |  |  |
| last_name | character varying(50) | no |  |  |
| full_name | character varying(160) | no |  |  |
| job_title | character varying(50) | sí |  |  |
| department_name | character varying(50) | sí |  |  |
| email_address | character varying(50) | sí |  |  |
| phone | character varying(25) | sí |  |  |
| birth_date | date | sí |  |  |
| marital_status | character(1) | sí |  |  |
| gender | character(1) | sí |  |  |
| hire_date | date | sí |  |  |
| salaried_flag | boolean | sí |  |  |
| vacation_hours | smallint | sí |  |  |
| sick_leave_hours | smallint | sí |  |  |
| current_flag | boolean | sí |  |  |
| is_sales_person | boolean | no |  |  |
| sales_territory_name | character varying(50) | sí |  |  |
| sales_quota | numeric(19,4) | sí |  |  |
| bonus | numeric(19,4) | sí |  |  |
| commission_pct | numeric(10,4) | sí |  |  |
| sales_ytd | numeric(19,4) | sí |  |  |
| sales_last_year | numeric(19,4) | sí |  |  |
| manager_employee_key | integer | sí | FK → public.dim_employee.employee_key |  |

Referenciada por: public.dim_employee, public.fact_reseller_sales

### public.dim_product

Producto con jerarquía categoría > subcategoría > modelo > producto. SCD tipo 2 por cambios de precio/costo (Production.ProductListPriceHistory y ProductCostHistory).

*Filas: 607 · Columnas: 34 · Llave primaria: product_key · FKs salientes: 0 · Referenciada por: 2*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| product_key | integer | no | PK |  |
| product_id | integer | no |  |  |
| product_number | character varying(25) | no |  |  |
| product_name | character varying(50) | no |  |  |
| color | character varying(15) | sí |  |  |
| size | character varying(5) | sí |  |  |
| size_unit | character(3) | sí |  |  |
| weight | numeric(8,2) | sí |  |  |
| weight_unit | character(3) | sí |  |  |
| product_line_code | character(2) | sí |  |  |
| product_line | character varying(20) | sí |  |  |
| class_code | character(2) | sí |  |  |
| class | character varying(10) | sí |  |  |
| style_code | character(2) | sí |  |  |
| style | character varying(10) | sí |  |  |
| model_name | character varying(50) | sí |  |  |
| subcategory_name | character varying(50) | sí |  |  |
| category_name | character varying(50) | sí |  |  |
| description | character varying(400) | sí |  |  |
| standard_cost | numeric(19,4) | no |  |  |
| list_price | numeric(19,4) | no |  |  |
| dealer_price | numeric(19,4) | no |  |  |
| days_to_manufacture | integer | no |  |  |
| safety_stock_level | smallint | no |  |  |
| reorder_point | smallint | no |  |  |
| make_flag | boolean | no |  |  |
| finished_goods_flag | boolean | no |  |  |
| sell_start_date | date | no |  |  |
| sell_end_date | date | sí |  |  |
| discontinued_date | date | sí |  |  |
| version | smallint | no |  |  |
| start_date | date | no |  |  |
| end_date | date | sí |  |  |
| is_current | boolean | no |  |  |

Referenciada por: public.fact_internet_sales, public.fact_reseller_sales

### public.dim_promotion

Promoción u oferta especial aplicada a la línea de pedido.

*Filas: 17 · Columnas: 10 · Llave primaria: promotion_key · FKs salientes: 0 · Referenciada por: 2*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| promotion_key | integer | no | PK |  |
| special_offer_id | integer | no |  |  |
| promotion_name | character varying(255) | no |  |  |
| discount_pct | numeric(10,4) | no |  |  |
| promotion_type | character varying(50) | no |  |  |
| promotion_category | character varying(50) | no |  |  |
| start_date | date | no |  |  |
| end_date | date | no |  |  |
| min_qty | integer | no |  |  |
| max_qty | integer | sí |  |  |

Referenciada por: public.fact_internet_sales, public.fact_reseller_sales

### public.dim_reseller

Revendedor (tienda). Datos del negocio extraídos del XML Sales.Store.Demographics; dirección de tipo Main Office.

*Filas: 702 · Columnas: 25 · Llave primaria: reseller_key · FKs salientes: 0 · Referenciada por: 1*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| reseller_key | integer | no | PK |  |
| store_id | integer | no |  |  |
| reseller_name | character varying(50) | no |  |  |
| business_type_code | character varying(2) | sí |  |  |
| business_type | character varying(30) | sí |  |  |
| annual_sales | numeric(19,4) | sí |  |  |
| annual_revenue | numeric(19,4) | sí |  |  |
| bank_name | character varying(50) | sí |  |  |
| year_opened | smallint | sí |  |  |
| specialty | character varying(50) | sí |  |  |
| square_feet | integer | sí |  |  |
| brands | character varying(10) | sí |  |  |
| internet | character varying(30) | sí |  |  |
| number_employees | integer | sí |  |  |
| sales_person_id | integer | sí |  |  |
| sales_person_name | character varying(110) | sí |  |  |
| address_line1 | character varying(60) | sí |  |  |
| address_line2 | character varying(60) | sí |  |  |
| city | character varying(30) | sí |  |  |
| state_province_code | character varying(3) | sí |  |  |
| state_province_name | character varying(50) | sí |  |  |
| country_region_code | character varying(3) | sí |  |  |
| country_region_name | character varying(50) | sí |  |  |
| postal_code | character varying(15) | sí |  |  |
| territory_name | character varying(50) | sí |  |  |

Referenciada por: public.fact_reseller_sales

### public.dim_sales_reason

Motivo de compra declarado por el cliente (solo ventas por internet).

*Filas: 11 · Columnas: 4 · Llave primaria: sales_reason_key · FKs salientes: 0 · Referenciada por: 1*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| sales_reason_key | integer | no | PK |  |
| sales_reason_id | integer | no |  |  |
| sales_reason_name | character varying(50) | no |  |  |
| reason_type | character varying(50) | no |  |  |

Referenciada por: public.bridge_internet_sales_reason

### public.dim_sales_territory

Territorio de ventas (jerarquía grupo > país > territorio). Conformada entre ambos hechos.

*Filas: 11 · Columnas: 6 · Llave primaria: sales_territory_key · FKs salientes: 0 · Referenciada por: 2*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| sales_territory_key | integer | no | PK |  |
| territory_id | integer | no |  |  |
| territory_name | character varying(50) | no |  |  |
| country_region_code | character varying(3) | no |  |  |
| country_region_name | character varying(50) | no |  |  |
| territory_group | character varying(50) | no |  |  |

Referenciada por: public.fact_internet_sales, public.fact_reseller_sales

### public.etl_run_log

*Filas: 14 · Columnas: 9 · Llave primaria: log_id · FKs salientes: 0 · Referenciada por: 0*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| log_id | integer | no | PK |  |
| run_id | character varying(40) | no |  |  |
| step | character varying(20) | no |  |  |
| object_name | character varying(60) | no |  |  |
| rows_affected | bigint | sí |  |  |
| started_at | timestamp without time zone | no |  |  |
| finished_at | timestamp without time zone | sí |  |  |
| status | character varying(10) | no |  |  |
| message | text | sí |  |  |

### public.fact_internet_sales

Ventas por internet. Grano: una fila por línea de pedido de venta realizado en línea (OnlineOrderFlag = 1) por un cliente individual.

*Filas: 60,398 · Columnas: 29 · Llave primaria: sales_order_line_number, sales_order_number · FKs salientes: 8 · Referenciada por: 0*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| sales_order_number | character varying(25) | no | PK |  |
| sales_order_line_number | smallint | no | PK |  |
| product_key | integer | no | FK → public.dim_product.product_key |  |
| order_date_key | integer | no | FK → public.dim_date.date_key |  |
| due_date_key | integer | no | FK → public.dim_date.date_key |  |
| ship_date_key | integer | sí | FK → public.dim_date.date_key |  |
| customer_key | integer | no | FK → public.dim_customer.customer_key |  |
| promotion_key | integer | no | FK → public.dim_promotion.promotion_key |  |
| currency_key | integer | no | FK → public.dim_currency.currency_key |  |
| sales_territory_key | integer | no | FK → public.dim_sales_territory.sales_territory_key |  |
| sales_order_id | integer | no |  |  |
| sales_order_detail_id | integer | no |  |  |
| revision_number | smallint | no |  |  |
| carrier_tracking_number | character varying(25) | sí |  |  |
| customer_po_number | character varying(25) | sí |  |  |
| order_quantity | smallint | no |  |  |
| unit_price | numeric(19,4) | no |  |  |
| extended_amount | numeric(19,4) | no |  |  |
| unit_price_discount_pct | numeric(10,4) | no |  |  |
| discount_amount | numeric(19,4) | no |  |  |
| product_standard_cost | numeric(19,4) | no |  |  |
| total_product_cost | numeric(19,4) | no |  |  |
| sales_amount | numeric(19,4) | no |  |  |
| tax_amount | numeric(19,4) | no |  |  |
| freight | numeric(19,4) | no |  |  |
| gross_margin | numeric(19,4) | no |  |  |
| order_date | date | no |  |  |
| due_date | date | no |  |  |
| ship_date | date | sí |  |  |

### public.fact_reseller_sales

Ventas por revendedores. Grano: una fila por línea de pedido de venta tomado por un vendedor (OnlineOrderFlag = 0) a una tienda revendedora.

*Filas: 60,919 · Columnas: 30 · Llave primaria: sales_order_line_number, sales_order_number · FKs salientes: 9 · Referenciada por: 0*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| sales_order_number | character varying(25) | no | PK |  |
| sales_order_line_number | smallint | no | PK |  |
| product_key | integer | no | FK → public.dim_product.product_key |  |
| order_date_key | integer | no | FK → public.dim_date.date_key |  |
| due_date_key | integer | no | FK → public.dim_date.date_key |  |
| ship_date_key | integer | sí | FK → public.dim_date.date_key |  |
| reseller_key | integer | no | FK → public.dim_reseller.reseller_key |  |
| employee_key | integer | no | FK → public.dim_employee.employee_key |  |
| promotion_key | integer | no | FK → public.dim_promotion.promotion_key |  |
| currency_key | integer | no | FK → public.dim_currency.currency_key |  |
| sales_territory_key | integer | no | FK → public.dim_sales_territory.sales_territory_key |  |
| sales_order_id | integer | no |  |  |
| sales_order_detail_id | integer | no |  |  |
| revision_number | smallint | no |  |  |
| carrier_tracking_number | character varying(25) | sí |  |  |
| customer_po_number | character varying(25) | sí |  |  |
| order_quantity | smallint | no |  |  |
| unit_price | numeric(19,4) | no |  |  |
| extended_amount | numeric(19,4) | no |  |  |
| unit_price_discount_pct | numeric(10,4) | no |  |  |
| discount_amount | numeric(19,4) | no |  |  |
| product_standard_cost | numeric(19,4) | no |  |  |
| total_product_cost | numeric(19,4) | no |  |  |
| sales_amount | numeric(19,4) | no |  |  |
| tax_amount | numeric(19,4) | no |  |  |
| freight | numeric(19,4) | no |  |  |
| gross_margin | numeric(19,4) | no |  |  |
| order_date | date | no |  |  |
| due_date | date | no |  |  |
| ship_date | date | sí |  |  |

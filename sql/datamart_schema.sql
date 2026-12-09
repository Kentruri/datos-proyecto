-- =============================================================================
-- Datamarts "Internet Sales" y "Reseller Sales" (esquema estrella, metodología Kimball)
-- Base de datos destino: PostgreSQL (aw_datamart). Generado/cargado por la herramienta ETL (paquete etl/).
-- Convenciones: nombres en snake_case; llaves subrogadas *_key (enteros); llave natural del OLTP
-- conservada en cada dimensión (*_id); fila "desconocido" con llave -1 en cada dimensión.
-- =============================================================================

DROP TABLE IF EXISTS bridge_internet_sales_reason, fact_internet_sales, fact_reseller_sales,
    dim_product, dim_customer, dim_reseller, dim_employee, dim_sales_territory, dim_promotion,
    dim_currency, dim_sales_reason, dim_date, etl_run_log CASCADE;

-- ----------------------------------------------------------------------------- DIMENSIONES
CREATE TABLE dim_date (
    date_key            integer      PRIMARY KEY,           -- formato AAAAMMDD
    full_date           date         NOT NULL UNIQUE,
    day_of_week         smallint     NOT NULL,              -- 1 = domingo ... 7 = sábado
    day_name            varchar(10)  NOT NULL,
    day_name_es         varchar(15)  NOT NULL,
    day_of_month        smallint     NOT NULL,
    day_of_year         smallint     NOT NULL,
    week_of_year        smallint     NOT NULL,
    month_number        smallint     NOT NULL,
    month_name          varchar(10)  NOT NULL,
    month_name_es       varchar(15)  NOT NULL,
    calendar_quarter    smallint     NOT NULL,
    calendar_year       smallint     NOT NULL,
    calendar_semester   smallint     NOT NULL,
    fiscal_quarter      smallint     NOT NULL,              -- año fiscal de Adventure Works: inicia el 1 de julio
    fiscal_year         smallint     NOT NULL,
    fiscal_semester     smallint     NOT NULL,
    is_weekend          boolean      NOT NULL
);
COMMENT ON TABLE dim_date IS 'Dimensión de tiempo (calendario y fiscal). Dimensión de rol: fecha de pedido, vencimiento y envío.';

CREATE TABLE dim_sales_territory (
    sales_territory_key integer      PRIMARY KEY,
    territory_id        integer      NOT NULL UNIQUE,       -- Sales.SalesTerritory.TerritoryID
    territory_name      varchar(50)  NOT NULL,
    country_region_code varchar(3)   NOT NULL,
    country_region_name varchar(50)  NOT NULL,
    territory_group     varchar(50)  NOT NULL               -- North America / Europe / Pacific
);
COMMENT ON TABLE dim_sales_territory IS 'Territorio de ventas (jerarquía grupo > país > territorio). Conformada entre ambos hechos.';

CREATE TABLE dim_currency (
    currency_key        integer      PRIMARY KEY,
    currency_code       char(3)      NOT NULL UNIQUE,       -- Sales.Currency.CurrencyCode (ISO 4217)
    currency_name       varchar(50)  NOT NULL
);
COMMENT ON TABLE dim_currency IS 'Moneda en la que se registró el pedido (USD si el pedido no tiene tasa de cambio).';

CREATE TABLE dim_promotion (
    promotion_key       integer      PRIMARY KEY,
    special_offer_id    integer      NOT NULL UNIQUE,       -- Sales.SpecialOffer.SpecialOfferID
    promotion_name      varchar(255) NOT NULL,
    discount_pct        numeric(10,4) NOT NULL,
    promotion_type      varchar(50)  NOT NULL,
    promotion_category  varchar(50)  NOT NULL,              -- No Discount / Reseller / Customer
    start_date          date         NOT NULL,
    end_date            date         NOT NULL,
    min_qty             integer      NOT NULL,
    max_qty             integer
);
COMMENT ON TABLE dim_promotion IS 'Promoción u oferta especial aplicada a la línea de pedido.';

CREATE TABLE dim_sales_reason (
    sales_reason_key    integer      PRIMARY KEY,
    sales_reason_id     integer      NOT NULL UNIQUE,       -- Sales.SalesReason.SalesReasonID
    sales_reason_name   varchar(50)  NOT NULL,
    reason_type         varchar(50)  NOT NULL               -- Marketing / Promotion / Other
);
COMMENT ON TABLE dim_sales_reason IS 'Motivo de compra declarado por el cliente (solo ventas por internet).';

CREATE TABLE dim_product (
    product_key         integer      PRIMARY KEY,           -- subrogada: una fila por versión de producto (SCD tipo 2)
    product_id          integer      NOT NULL,              -- Production.Product.ProductID (llave natural)
    product_number      varchar(25)  NOT NULL,
    product_name        varchar(50)  NOT NULL,
    color               varchar(15),
    size                varchar(5),
    size_unit           char(3),
    weight              numeric(8,2),
    weight_unit         char(3),
    product_line_code   char(2),
    product_line        varchar(20),                        -- Mountain / Road / Standard / Touring
    class_code          char(2),
    class               varchar(10),                        -- High / Medium / Low
    style_code          char(2),
    style               varchar(10),                        -- Womens / Mens / Universal
    model_name          varchar(50),
    subcategory_name    varchar(50),
    category_name       varchar(50),
    description         varchar(400),
    standard_cost       numeric(19,4) NOT NULL,             -- costo vigente en la versión
    list_price          numeric(19,4) NOT NULL,             -- precio de lista vigente en la versión
    dealer_price        numeric(19,4) NOT NULL,             -- precio a distribuidores (60 % del precio de lista)
    days_to_manufacture integer      NOT NULL,
    safety_stock_level  smallint     NOT NULL,
    reorder_point       smallint     NOT NULL,
    make_flag           boolean      NOT NULL,
    finished_goods_flag boolean      NOT NULL,
    sell_start_date     date         NOT NULL,
    sell_end_date       date,
    discontinued_date   date,
    version             smallint     NOT NULL,              -- número de versión SCD2 del producto
    start_date          date         NOT NULL,              -- vigencia de la versión (desde)
    end_date            date,                               -- vigencia de la versión (hasta); NULL = vigente
    is_current          boolean      NOT NULL,
    UNIQUE (product_id, start_date)
);
COMMENT ON TABLE dim_product IS 'Producto con jerarquía categoría > subcategoría > modelo > producto. SCD tipo 2 por cambios de precio/costo (Production.ProductListPriceHistory y ProductCostHistory).';

CREATE TABLE dim_customer (
    customer_key            integer      PRIMARY KEY,
    customer_id             integer      NOT NULL UNIQUE,   -- Sales.Customer.CustomerID
    person_id               integer,                        -- Person.Person.BusinessEntityID
    account_number          varchar(10)  NOT NULL,
    title                   varchar(8),
    first_name              varchar(50)  NOT NULL,
    middle_name             varchar(50),
    last_name               varchar(50)  NOT NULL,
    suffix                  varchar(10),
    full_name               varchar(160) NOT NULL,
    email_address           varchar(50),
    phone                   varchar(25),
    birth_date              date,
    marital_status          char(1),
    gender                  char(1),
    yearly_income           varchar(25),                    -- rango, p. ej. 25001-50000 o greater than 100000
    total_children          smallint,
    number_children_at_home smallint,
    education               varchar(40),
    occupation              varchar(100),
    house_owner_flag        boolean,
    number_cars_owned       smallint,
    commute_distance        varchar(15),
    date_first_purchase     date,
    total_purchase_ytd      numeric(19,4),
    address_line1           varchar(60),
    address_line2           varchar(60),
    city                    varchar(30),
    state_province_code     varchar(3),
    state_province_name     varchar(50),
    country_region_code     varchar(3),
    country_region_name     varchar(50),
    postal_code             varchar(15),
    territory_name          varchar(50)                     -- territorio de venta del domicilio
);
COMMENT ON TABLE dim_customer IS 'Cliente individual (compra por internet). Demografía extraída del XML Person.Person.Demographics; dirección de tipo Home.';

CREATE TABLE dim_reseller (
    reseller_key            integer      PRIMARY KEY,
    store_id                integer      NOT NULL UNIQUE,   -- Sales.Store.BusinessEntityID
    reseller_name           varchar(50)  NOT NULL,
    business_type_code      varchar(2),
    business_type           varchar(30),                    -- Value Added Reseller / Specialty Bike Shop / Warehouse
    annual_sales            numeric(19,4),
    annual_revenue          numeric(19,4),
    bank_name               varchar(50),
    year_opened             smallint,
    specialty               varchar(50),
    square_feet             integer,
    brands                  varchar(10),
    internet                varchar(30),
    number_employees        integer,
    sales_person_id         integer,                        -- vendedor asignado (Sales.Store.SalesPersonID)
    sales_person_name       varchar(110),
    address_line1           varchar(60),
    address_line2           varchar(60),
    city                    varchar(30),
    state_province_code     varchar(3),
    state_province_name     varchar(50),
    country_region_code     varchar(3),
    country_region_name     varchar(50),
    postal_code             varchar(15),
    territory_name          varchar(50)
);
COMMENT ON TABLE dim_reseller IS 'Revendedor (tienda). Datos del negocio extraídos del XML Sales.Store.Demographics; dirección de tipo Main Office.';

CREATE TABLE dim_employee (
    employee_key            integer      PRIMARY KEY,
    business_entity_id      integer      NOT NULL UNIQUE,   -- HumanResources.Employee.BusinessEntityID
    national_id_number      varchar(15),
    login_id                varchar(256),
    first_name              varchar(50)  NOT NULL,
    middle_name             varchar(50),
    last_name               varchar(50)  NOT NULL,
    full_name               varchar(160) NOT NULL,
    job_title               varchar(50),
    department_name         varchar(50),
    email_address           varchar(50),
    phone                   varchar(25),
    birth_date              date,
    marital_status          char(1),
    gender                  char(1),
    hire_date               date,
    salaried_flag           boolean,
    vacation_hours          smallint,
    sick_leave_hours        smallint,
    current_flag            boolean,
    is_sales_person         boolean      NOT NULL,
    sales_territory_name    varchar(50),
    sales_quota             numeric(19,4),
    bonus                   numeric(19,4),
    commission_pct          numeric(10,4),
    sales_ytd               numeric(19,4),
    sales_last_year         numeric(19,4),
    manager_employee_key    integer      REFERENCES dim_employee (employee_key)  -- jerarquía padre-hijo
);
COMMENT ON TABLE dim_employee IS 'Empleado; los vendedores (is_sales_person) son quienes atienden las ventas por revendedor. Jerarquía de mando vía manager_employee_key.';

-- ----------------------------------------------------------------------------- HECHOS
CREATE TABLE fact_internet_sales (
    sales_order_number      varchar(25)  NOT NULL,          -- dimensión degenerada
    sales_order_line_number smallint     NOT NULL,
    product_key             integer      NOT NULL REFERENCES dim_product,
    order_date_key          integer      NOT NULL REFERENCES dim_date,
    due_date_key            integer      NOT NULL REFERENCES dim_date,
    ship_date_key           integer               REFERENCES dim_date,
    customer_key            integer      NOT NULL REFERENCES dim_customer,
    promotion_key           integer      NOT NULL REFERENCES dim_promotion,
    currency_key            integer      NOT NULL REFERENCES dim_currency,
    sales_territory_key     integer      NOT NULL REFERENCES dim_sales_territory,
    sales_order_id          integer      NOT NULL,          -- trazabilidad al OLTP
    sales_order_detail_id   integer      NOT NULL,
    revision_number         smallint     NOT NULL,
    carrier_tracking_number varchar(25),
    customer_po_number      varchar(25),
    order_quantity          smallint     NOT NULL,
    unit_price              numeric(19,4) NOT NULL,
    extended_amount         numeric(19,4) NOT NULL,         -- cantidad x precio unitario
    unit_price_discount_pct numeric(10,4) NOT NULL,
    discount_amount         numeric(19,4) NOT NULL,         -- extended_amount x descuento
    product_standard_cost   numeric(19,4) NOT NULL,         -- costo estándar unitario vigente
    total_product_cost      numeric(19,4) NOT NULL,         -- cantidad x costo estándar
    sales_amount            numeric(19,4) NOT NULL,         -- extended_amount - discount_amount (= LineTotal)
    tax_amount              numeric(19,4) NOT NULL,         -- impuesto del pedido prorrateado a la línea
    freight                 numeric(19,4) NOT NULL,         -- flete del pedido prorrateado a la línea
    gross_margin            numeric(19,4) NOT NULL,         -- sales_amount - total_product_cost
    order_date              date         NOT NULL,
    due_date                date         NOT NULL,
    ship_date               date,
    PRIMARY KEY (sales_order_number, sales_order_line_number)
);
COMMENT ON TABLE fact_internet_sales IS 'Ventas por internet. Grano: una fila por línea de pedido de venta realizado en línea (OnlineOrderFlag = 1) por un cliente individual.';

CREATE TABLE fact_reseller_sales (
    sales_order_number      varchar(25)  NOT NULL,
    sales_order_line_number smallint     NOT NULL,
    product_key             integer      NOT NULL REFERENCES dim_product,
    order_date_key          integer      NOT NULL REFERENCES dim_date,
    due_date_key            integer      NOT NULL REFERENCES dim_date,
    ship_date_key           integer               REFERENCES dim_date,
    reseller_key            integer      NOT NULL REFERENCES dim_reseller,
    employee_key            integer      NOT NULL REFERENCES dim_employee,
    promotion_key           integer      NOT NULL REFERENCES dim_promotion,
    currency_key            integer      NOT NULL REFERENCES dim_currency,
    sales_territory_key     integer      NOT NULL REFERENCES dim_sales_territory,
    sales_order_id          integer      NOT NULL,
    sales_order_detail_id   integer      NOT NULL,
    revision_number         smallint     NOT NULL,
    carrier_tracking_number varchar(25),
    customer_po_number      varchar(25),
    order_quantity          smallint     NOT NULL,
    unit_price              numeric(19,4) NOT NULL,
    extended_amount         numeric(19,4) NOT NULL,
    unit_price_discount_pct numeric(10,4) NOT NULL,
    discount_amount         numeric(19,4) NOT NULL,
    product_standard_cost   numeric(19,4) NOT NULL,
    total_product_cost      numeric(19,4) NOT NULL,
    sales_amount            numeric(19,4) NOT NULL,
    tax_amount              numeric(19,4) NOT NULL,
    freight                 numeric(19,4) NOT NULL,
    gross_margin            numeric(19,4) NOT NULL,
    order_date              date         NOT NULL,
    due_date                date         NOT NULL,
    ship_date               date,
    PRIMARY KEY (sales_order_number, sales_order_line_number)
);
COMMENT ON TABLE fact_reseller_sales IS 'Ventas por revendedores. Grano: una fila por línea de pedido de venta tomado por un vendedor (OnlineOrderFlag = 0) a una tienda revendedora.';

CREATE TABLE bridge_internet_sales_reason (
    sales_order_number      varchar(25)  NOT NULL,
    sales_reason_key        integer      NOT NULL REFERENCES dim_sales_reason,
    PRIMARY KEY (sales_order_number, sales_reason_key)
);
COMMENT ON TABLE bridge_internet_sales_reason IS 'Tabla puente pedido-motivo de compra (relación muchos a muchos con fact_internet_sales por sales_order_number).';

-- ----------------------------------------------------------------------------- AUDITORÍA DEL ETL
CREATE TABLE etl_run_log (
    log_id        serial PRIMARY KEY,
    run_id        varchar(40)  NOT NULL,
    step          varchar(20)  NOT NULL,
    object_name   varchar(60)  NOT NULL,
    rows_affected bigint,
    started_at    timestamp    NOT NULL,
    finished_at   timestamp,
    status        varchar(10)  NOT NULL,
    message       text
);

-- ----------------------------------------------------------------------------- COLUMNAS DE CONTROL
-- Cada fila de cada tabla guarda qué ejecución del ETL la cargó (etl_run_id, enlaza con etl_run_log)
-- y cuándo se cargó (etl_fecha_carga). Sirven para auditar y rastrear cualquier dato hasta su carga.
ALTER TABLE dim_date                     ADD COLUMN etl_run_id varchar(40) NOT NULL, ADD COLUMN etl_fecha_carga timestamp NOT NULL DEFAULT now();
ALTER TABLE dim_sales_territory          ADD COLUMN etl_run_id varchar(40) NOT NULL, ADD COLUMN etl_fecha_carga timestamp NOT NULL DEFAULT now();
ALTER TABLE dim_currency                 ADD COLUMN etl_run_id varchar(40) NOT NULL, ADD COLUMN etl_fecha_carga timestamp NOT NULL DEFAULT now();
ALTER TABLE dim_promotion                ADD COLUMN etl_run_id varchar(40) NOT NULL, ADD COLUMN etl_fecha_carga timestamp NOT NULL DEFAULT now();
ALTER TABLE dim_sales_reason             ADD COLUMN etl_run_id varchar(40) NOT NULL, ADD COLUMN etl_fecha_carga timestamp NOT NULL DEFAULT now();
ALTER TABLE dim_product                  ADD COLUMN etl_run_id varchar(40) NOT NULL, ADD COLUMN etl_fecha_carga timestamp NOT NULL DEFAULT now();
ALTER TABLE dim_customer                 ADD COLUMN etl_run_id varchar(40) NOT NULL, ADD COLUMN etl_fecha_carga timestamp NOT NULL DEFAULT now();
ALTER TABLE dim_reseller                 ADD COLUMN etl_run_id varchar(40) NOT NULL, ADD COLUMN etl_fecha_carga timestamp NOT NULL DEFAULT now();
ALTER TABLE dim_employee                 ADD COLUMN etl_run_id varchar(40) NOT NULL, ADD COLUMN etl_fecha_carga timestamp NOT NULL DEFAULT now();
ALTER TABLE fact_internet_sales          ADD COLUMN etl_run_id varchar(40) NOT NULL, ADD COLUMN etl_fecha_carga timestamp NOT NULL DEFAULT now();
ALTER TABLE fact_reseller_sales          ADD COLUMN etl_run_id varchar(40) NOT NULL, ADD COLUMN etl_fecha_carga timestamp NOT NULL DEFAULT now();
ALTER TABLE bridge_internet_sales_reason ADD COLUMN etl_run_id varchar(40) NOT NULL, ADD COLUMN etl_fecha_carga timestamp NOT NULL DEFAULT now();

-- ----------------------------------------------------------------------------- ÍNDICES
CREATE INDEX ix_fis_product   ON fact_internet_sales (product_key);
CREATE INDEX ix_fis_orderdate ON fact_internet_sales (order_date_key);
CREATE INDEX ix_fis_customer  ON fact_internet_sales (customer_key);
CREATE INDEX ix_fis_territory ON fact_internet_sales (sales_territory_key);
CREATE INDEX ix_frs_product   ON fact_reseller_sales (product_key);
CREATE INDEX ix_frs_orderdate ON fact_reseller_sales (order_date_key);
CREATE INDEX ix_frs_reseller  ON fact_reseller_sales (reseller_key);
CREATE INDEX ix_frs_employee  ON fact_reseller_sales (employee_key);
CREATE INDEX ix_frs_territory ON fact_reseller_sales (sales_territory_key);

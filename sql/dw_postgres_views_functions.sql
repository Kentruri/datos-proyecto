-- Traducción manual a PostgreSQL de las 3 funciones y 5 vistas de AdventureWorksDW2025.
-- (Las definiciones T-SQL originales están en sql/dw_sqlserver_views_functions_original.sql).
-- Diferencias principales: identificadores en minúsculas, funciones de fecha
-- (GetDate/DateDiff/Month -> CURRENT_DATE/age/EXTRACT), concatenación con || en vez de +,
-- Convert() -> ::cast, y las UDF escalares reescritas en SQL puro.

-- ===== Funciones =====
CREATE OR REPLACE FUNCTION udftwodigitzerofill(n integer) RETURNS char(2)
LANGUAGE sql IMMUTABLE AS $$ SELECT lpad(n::text, 2, '0')::char(2) $$;

CREATE OR REPLACE FUNCTION udfbuildiso8601date(y integer, m integer, d integer) RETURNS timestamp
LANGUAGE sql IMMUTABLE AS $$ SELECT make_timestamp(y, m, d, 0, 0, 0) $$;

CREATE OR REPLACE FUNCTION udfminimumdate(x timestamp, y timestamp) RETURNS timestamp
LANGUAGE sql IMMUTABLE AS $$ SELECT LEAST(x, y) $$;

-- ===== Vistas =====
-- vDMPrep: fuente de las demás vistas de minería de datos
CREATE OR REPLACE VIEW vdmprep AS
SELECT pc.englishproductcategoryname,
       COALESCE(p.modelname, p.englishproductname)              AS model,
       c.customerkey,
       s.salesterritorygroup                                    AS region,
       EXTRACT(YEAR FROM age(CURRENT_DATE, c.birthdate))::int   AS age,
       CASE WHEN c.yearlyincome < 40000 THEN 'Low'
            WHEN c.yearlyincome > 60000 THEN 'High'
            ELSE 'Moderate' END                                 AS incomegroup,
       d.calendaryear,
       d.fiscalyear,
       d.monthnumberofyear                                      AS month,
       f.salesordernumber                                       AS ordernumber,
       f.salesorderlinenumber                                   AS linenumber,
       f.orderquantity                                          AS quantity,
       f.extendedamount                                         AS amount
FROM factinternetsales f
JOIN dimdate d                ON f.orderdatekey = d.datekey
JOIN dimproduct p             ON f.productkey = p.productkey
JOIN dimproductsubcategory psc ON p.productsubcategorykey = psc.productsubcategorykey
JOIN dimproductcategory pc    ON psc.productcategorykey = pc.productcategorykey
JOIN dimcustomer c            ON f.customerkey = c.customerkey
JOIN dimgeography g           ON c.geographykey = g.geographykey
JOIN dimsalesterritory s      ON g.salesterritorykey = s.salesterritorykey;

-- vTimeSeries: series de tiempo mensuales por modelo y región
CREATE OR REPLACE VIEW vtimeseries AS
SELECT CASE model WHEN 'Mountain-100' THEN 'M200' WHEN 'Road-150' THEN 'R250'
                  WHEN 'Road-650' THEN 'R750' WHEN 'Touring-1000' THEN 'T1000'
                  ELSE left(model, 1) || right(model, 3) END || ' ' || region AS modelregion,
       (calendaryear::int * 100) + month::int                                AS timeindex,
       SUM(quantity)                                                         AS quantity,
       SUM(amount)                                                           AS amount,
       calendaryear,
       month,
       udfbuildiso8601date(calendaryear::int, month::int, 25)                AS reportingdate
FROM vdmprep
WHERE model IN ('Mountain-100', 'Mountain-200', 'Road-150', 'Road-250', 'Road-650', 'Road-750', 'Touring-1000')
GROUP BY 1, 2, calendaryear, month;

-- vTargetMail: modelo de correo dirigido (¿el cliente compra bicicletas?)
CREATE OR REPLACE VIEW vtargetmail AS
SELECT c.customerkey, c.geographykey, c.customeralternatekey, c.title, c.firstname, c.middlename,
       c.lastname, c.namestyle, c.birthdate, c.maritalstatus, c.suffix, c.gender, c.emailaddress,
       c.yearlyincome, c.totalchildren, c.numberchildrenathome, c.englisheducation, c.spanisheducation,
       c.frencheducation, c.englishoccupation, c.spanishoccupation, c.frenchoccupation, c.houseownerflag,
       c.numbercarsowned, c.addressline1, c.addressline2, c.phone, c.datefirstpurchase, c.commutedistance,
       x.region, x.age,
       CASE x.bikes WHEN 0 THEN 0 ELSE 1 END AS bikebuyer
FROM dimcustomer c
JOIN (SELECT customerkey, region, age,
             SUM(CASE englishproductcategoryname WHEN 'Bikes' THEN 1 ELSE 0 END) AS bikes
      FROM vdmprep
      GROUP BY customerkey, region, age) x ON c.customerkey = x.customerkey;

-- vAssocSeqOrders / vAssocSeqLineItems: reglas de asociación y secuencias (año fiscal 2013)
CREATE OR REPLACE VIEW vassocseqorders AS
SELECT DISTINCT ordernumber, customerkey, region, incomegroup
FROM vdmprep
WHERE fiscalyear = 2013;

CREATE OR REPLACE VIEW vassocseqlineitems AS
SELECT ordernumber, linenumber, model
FROM vdmprep
WHERE fiscalyear = 2013;

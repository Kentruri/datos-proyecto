-- Consultas de ejemplo para explorar AdventureWorks2025 (OLTP) desde VS Code (extensión mssql).
-- Conéctate con el perfil "AdventureWorks2025 (OLTP) - Docker" y ejecuta cada bloque con Cmd+Shift+E.

-- 1. Tablas por esquema
SELECT s.name AS esquema, COUNT(*) AS tablas
FROM sys.tables t JOIN sys.schemas s ON s.schema_id = t.schema_id
GROUP BY s.name ORDER BY tablas DESC;

-- 2. Filas por tabla (las 15 más grandes)
SELECT TOP 15 s.name + '.' + t.name AS tabla, SUM(p.rows) AS filas
FROM sys.tables t
JOIN sys.schemas s ON s.schema_id = t.schema_id
JOIN sys.partitions p ON p.object_id = t.object_id AND p.index_id IN (0, 1)
GROUP BY s.name, t.name ORDER BY filas DESC;

-- 3. Columnas de una tabla con su descripción oficial
SELECT c.name AS columna, TYPE_NAME(c.user_type_id) AS tipo, c.is_nullable AS admite_nulos,
       CAST(ep.value AS nvarchar(300)) AS descripcion
FROM sys.columns c
LEFT JOIN sys.extended_properties ep ON ep.major_id = c.object_id AND ep.minor_id = c.column_id AND ep.name = 'MS_Description'
WHERE c.object_id = OBJECT_ID('Sales.SalesOrderHeader')
ORDER BY c.column_id;

-- 4. Los dos canales de venta: internet vs revendedores
SELECT CASE WHEN OnlineOrderFlag = 1 THEN 'Internet' ELSE 'Revendedores' END AS canal,
       COUNT(*) AS pedidos, SUM(SubTotal) AS ventas, MIN(OrderDate) AS primer_pedido, MAX(OrderDate) AS ultimo_pedido
FROM Sales.SalesOrderHeader
GROUP BY OnlineOrderFlag;

-- 5. Un pedido completo: encabezado, cliente, líneas y productos (así de larga es la ruta en una OLTP)
SELECT h.SalesOrderNumber, h.OrderDate, p.FirstName + ' ' + p.LastName AS cliente,
       a.City AS ciudad, cr.Name AS pais, pr.Name AS producto, d.OrderQty, d.UnitPrice, d.LineTotal
FROM Sales.SalesOrderHeader h
JOIN Sales.SalesOrderDetail d ON d.SalesOrderID = h.SalesOrderID
JOIN Sales.Customer c ON c.CustomerID = h.CustomerID
JOIN Person.Person p ON p.BusinessEntityID = c.PersonID
JOIN Person.BusinessEntityAddress bea ON bea.BusinessEntityID = p.BusinessEntityID AND bea.AddressTypeID = 2
JOIN Person.Address a ON a.AddressID = bea.AddressID
JOIN Person.StateProvince sp ON sp.StateProvinceID = a.StateProvinceID
JOIN Person.CountryRegion cr ON cr.CountryRegionCode = sp.CountryRegionCode
JOIN Production.Product pr ON pr.ProductID = d.ProductID
WHERE h.SalesOrderID = 43697;

-- 6. Jerarquía de productos
SELECT pc.Name AS categoria, psc.Name AS subcategoria, COUNT(p.ProductID) AS productos
FROM Production.ProductCategory pc
JOIN Production.ProductSubcategory psc ON psc.ProductCategoryID = pc.ProductCategoryID
LEFT JOIN Production.Product p ON p.ProductSubcategoryID = psc.ProductSubcategoryID
GROUP BY pc.Name, psc.Name ORDER BY pc.Name, productos DESC;

-- 7. De dónde salen las relaciones del diagrama: las llaves foráneas declaradas en la base
SELECT fk.name AS relacion,
       OBJECT_SCHEMA_NAME(fk.parent_object_id) + '.' + OBJECT_NAME(fk.parent_object_id) AS tabla_hija,
       COL_NAME(fkc.parent_object_id, fkc.parent_column_id) AS columna_fk,
       OBJECT_SCHEMA_NAME(fk.referenced_object_id) + '.' + OBJECT_NAME(fk.referenced_object_id) AS tabla_padre,
       COL_NAME(fkc.referenced_object_id, fkc.referenced_column_id) AS columna_pk
FROM sys.foreign_keys fk
JOIN sys.foreign_key_columns fkc ON fkc.constraint_object_id = fk.object_id
ORDER BY tabla_hija, relacion;

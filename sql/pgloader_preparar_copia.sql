-- Paso previo a pgloader (se ejecuta en SQL Server).
-- pgloader lee SQL Server con FreeTDS, que entrega las columnas money redondeadas a 2 decimales.
-- Para no perder precisión se migra desde una copia de la bodega en la que las columnas money
-- pasan a decimal(19,4), que guarda los mismos 4 decimales. La bodega original no se modifica.

RESTORE DATABASE [AdventureWorksDW2025_pg]
FROM DISK = N'/var/opt/mssql/backup/AdventureWorksDW2025.bak'
WITH MOVE N'AdventureWorksDW'     TO N'/var/opt/mssql/data/AdventureWorksDW2025_pg.mdf',
     MOVE N'AdventureWorksDW_log' TO N'/var/opt/mssql/data/AdventureWorksDW2025_pg_log.ldf',
     REPLACE;
GO

USE [AdventureWorksDW2025_pg];
GO

DECLARE @sql nvarchar(max) = N'';
SELECT @sql += N'ALTER TABLE ' + QUOTENAME(s.name) + N'.' + QUOTENAME(t.name)
             + N' ALTER COLUMN ' + QUOTENAME(c.name) + N' decimal(19,4) '
             + CASE WHEN c.is_nullable = 1 THEN N'NULL' ELSE N'NOT NULL' END + N';' + NCHAR(10)
FROM sys.columns c
JOIN sys.tables t ON t.object_id = c.object_id
JOIN sys.schemas s ON s.schema_id = t.schema_id
WHERE TYPE_NAME(c.user_type_id) = 'money';
EXEC sp_executesql @sql;
GO

SELECT COUNT(*) AS columnas_money_restantes FROM sys.columns WHERE TYPE_NAME(user_type_id) = 'money';
GO

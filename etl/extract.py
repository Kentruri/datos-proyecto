"""Fase de EXTRACCIÓN: lee de la base operacional AdventureWorks2025 (SQL Server)
los conjuntos de datos necesarios y los guarda como archivos Parquet en el área
de staging (data/staging/). Cada extracción es una consulta SQL declarativa que
solo selecciona y une tablas: la lógica de transformación vive en transform.py."""
from __future__ import annotations

import logging
from decimal import Decimal
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

from .config import ROOT, mssql_url, settings

log = logging.getLogger("etl.extract")
STAGING = ROOT / "data" / "staging"

# ----------------------------------------------------------------------------
# Consultas de extracción (una por fuente). Se usan nombres de columna del OLTP.
# ----------------------------------------------------------------------------
QUERIES: dict[str, str] = {
    # --- tablas maestras -----------------------------------------------------
    "sales_territory": """
        SELECT st.TerritoryID, st.Name AS TerritoryName, st.CountryRegionCode, cr.Name AS CountryRegionName,
               st.[Group] AS TerritoryGroup
        FROM Sales.SalesTerritory st
        JOIN Person.CountryRegion cr ON cr.CountryRegionCode = st.CountryRegionCode""",

    "currency": "SELECT CurrencyCode, Name AS CurrencyName FROM Sales.Currency",

    "special_offer": """
        SELECT SpecialOfferID, Description, DiscountPct, Type, Category, StartDate, EndDate, MinQty, MaxQty
        FROM Sales.SpecialOffer""",

    "sales_reason": "SELECT SalesReasonID, Name AS SalesReasonName, ReasonType FROM Sales.SalesReason",

    # --- producto y su historial de precios/costos (para SCD tipo 2) ---------
    "product": """
        SELECT p.ProductID, p.ProductNumber, p.Name AS ProductName, p.Color, p.Size, p.SizeUnitMeasureCode,
               p.Weight, p.WeightUnitMeasureCode, p.ProductLine, p.Class, p.Style, p.StandardCost, p.ListPrice,
               p.DaysToManufacture, p.SafetyStockLevel, p.ReorderPoint, p.MakeFlag, p.FinishedGoodsFlag,
               p.SellStartDate, p.SellEndDate, p.DiscontinuedDate,
               pm.Name AS ModelName, psc.Name AS SubcategoryName, pc.Name AS CategoryName,
               pd.Description
        FROM Production.Product p
        LEFT JOIN Production.ProductModel pm ON pm.ProductModelID = p.ProductModelID
        LEFT JOIN Production.ProductSubcategory psc ON psc.ProductSubcategoryID = p.ProductSubcategoryID
        LEFT JOIN Production.ProductCategory pc ON pc.ProductCategoryID = psc.ProductCategoryID
        LEFT JOIN Production.ProductModelProductDescriptionCulture pmx
               ON pmx.ProductModelID = p.ProductModelID AND pmx.CultureID = 'en'
        LEFT JOIN Production.ProductDescription pd ON pd.ProductDescriptionID = pmx.ProductDescriptionID""",

    "product_price_history": """
        SELECT lp.ProductID, lp.StartDate, lp.EndDate, lp.ListPrice, ch.StandardCost
        FROM Production.ProductListPriceHistory lp
        LEFT JOIN Production.ProductCostHistory ch ON ch.ProductID = lp.ProductID AND ch.StartDate = lp.StartDate""",

    # --- clientes individuales (compran por internet) ------------------------
    "customer": """
        SELECT c.CustomerID, c.PersonID, c.AccountNumber, c.TerritoryID,
               p.Title, p.FirstName, p.MiddleName, p.LastName, p.Suffix,
               CAST(p.Demographics AS nvarchar(max)) AS Demographics,
               e.EmailAddress, ph.PhoneNumber,
               a.AddressLine1, a.AddressLine2, a.City, a.PostalCode,
               sp.StateProvinceCode, sp.Name AS StateProvinceName, sp.CountryRegionCode, cr.Name AS CountryRegionName,
               st.Name AS TerritoryName
        FROM Sales.Customer c
        JOIN Person.Person p ON p.BusinessEntityID = c.PersonID
        OUTER APPLY (SELECT TOP 1 EmailAddress FROM Person.EmailAddress x WHERE x.BusinessEntityID = p.BusinessEntityID ORDER BY EmailAddressID) e
        OUTER APPLY (SELECT TOP 1 PhoneNumber FROM Person.PersonPhone x WHERE x.BusinessEntityID = p.BusinessEntityID ORDER BY PhoneNumberTypeID) ph
        OUTER APPLY (SELECT TOP 1 AddressID FROM Person.BusinessEntityAddress x
                     WHERE x.BusinessEntityID = p.BusinessEntityID ORDER BY CASE WHEN x.AddressTypeID = 2 THEN 0 ELSE 1 END, x.AddressID) bea
        LEFT JOIN Person.Address a ON a.AddressID = bea.AddressID
        LEFT JOIN Person.StateProvince sp ON sp.StateProvinceID = a.StateProvinceID
        LEFT JOIN Person.CountryRegion cr ON cr.CountryRegionCode = sp.CountryRegionCode
        LEFT JOIN Sales.SalesTerritory st ON st.TerritoryID = c.TerritoryID
        WHERE c.StoreID IS NULL""",

    # --- revendedores (tiendas) ----------------------------------------------
    "reseller": """
        SELECT s.BusinessEntityID AS StoreID, s.Name AS ResellerName, s.SalesPersonID,
               CAST(s.Demographics AS nvarchar(max)) AS Demographics,
               sp_p.FirstName AS SalesPersonFirstName, sp_p.LastName AS SalesPersonLastName,
               a.AddressLine1, a.AddressLine2, a.City, a.PostalCode,
               sp.StateProvinceCode, sp.Name AS StateProvinceName, sp.CountryRegionCode, cr.Name AS CountryRegionName,
               st.Name AS TerritoryName
        FROM Sales.Store s
        LEFT JOIN Person.Person sp_p ON sp_p.BusinessEntityID = s.SalesPersonID
        OUTER APPLY (SELECT TOP 1 AddressID FROM Person.BusinessEntityAddress x
                     WHERE x.BusinessEntityID = s.BusinessEntityID ORDER BY CASE WHEN x.AddressTypeID = 3 THEN 0 ELSE 1 END, x.AddressID) bea
        LEFT JOIN Person.Address a ON a.AddressID = bea.AddressID
        LEFT JOIN Person.StateProvince sp ON sp.StateProvinceID = a.StateProvinceID
        LEFT JOIN Person.CountryRegion cr ON cr.CountryRegionCode = sp.CountryRegionCode
        LEFT JOIN Sales.SalesTerritory st ON st.TerritoryID = sp.TerritoryID""",

    # --- empleados y vendedores ----------------------------------------------
    "employee": """
        SELECT e.BusinessEntityID, e.NationalIDNumber, e.LoginID, e.JobTitle, e.BirthDate, e.MaritalStatus,
               e.Gender, e.HireDate, e.SalariedFlag, e.VacationHours, e.SickLeaveHours, e.CurrentFlag,
               p.FirstName, p.MiddleName, p.LastName, em.EmailAddress, ph.PhoneNumber,
               d.Name AS DepartmentName,
               m.BusinessEntityID AS ManagerBusinessEntityID,
               CASE WHEN spn.BusinessEntityID IS NULL THEN 0 ELSE 1 END AS IsSalesPerson,
               st.Name AS SalesTerritoryName, spn.SalesQuota, spn.Bonus, spn.CommissionPct, spn.SalesYTD, spn.SalesLastYear
        FROM HumanResources.Employee e
        JOIN Person.Person p ON p.BusinessEntityID = e.BusinessEntityID
        OUTER APPLY (SELECT TOP 1 EmailAddress FROM Person.EmailAddress x WHERE x.BusinessEntityID = e.BusinessEntityID ORDER BY EmailAddressID) em
        OUTER APPLY (SELECT TOP 1 PhoneNumber FROM Person.PersonPhone x WHERE x.BusinessEntityID = e.BusinessEntityID ORDER BY PhoneNumberTypeID) ph
        OUTER APPLY (SELECT TOP 1 DepartmentID FROM HumanResources.EmployeeDepartmentHistory x
                     WHERE x.BusinessEntityID = e.BusinessEntityID ORDER BY CASE WHEN x.EndDate IS NULL THEN 0 ELSE 1 END, x.StartDate DESC) edh
        LEFT JOIN HumanResources.Department d ON d.DepartmentID = edh.DepartmentID
        LEFT JOIN HumanResources.Employee m ON m.OrganizationNode = e.OrganizationNode.GetAncestor(1)
        LEFT JOIN Sales.SalesPerson spn ON spn.BusinessEntityID = e.BusinessEntityID
        LEFT JOIN Sales.SalesTerritory st ON st.TerritoryID = spn.TerritoryID""",

    # --- pedidos de venta: encabezado + detalle (ambos canales) --------------
    "sales_order": """
        SELECT h.SalesOrderID, h.SalesOrderNumber, h.RevisionNumber, h.OrderDate, h.DueDate, h.ShipDate, h.Status,
               h.OnlineOrderFlag, h.PurchaseOrderNumber, h.CustomerID, c.StoreID, c.PersonID, h.SalesPersonID, h.TerritoryID,
               h.CurrencyRateID, cr.ToCurrencyCode, h.SubTotal, h.TaxAmt, h.Freight, h.TotalDue,
               d.SalesOrderDetailID, d.CarrierTrackingNumber, d.OrderQty, d.ProductID, d.SpecialOfferID,
               d.UnitPrice, d.UnitPriceDiscount, d.LineTotal
        FROM Sales.SalesOrderHeader h
        JOIN Sales.SalesOrderDetail d ON d.SalesOrderID = h.SalesOrderID
        JOIN Sales.Customer c ON c.CustomerID = h.CustomerID
        LEFT JOIN Sales.CurrencyRate cr ON cr.CurrencyRateID = h.CurrencyRateID""",

    "sales_order_reason": """
        SELECT h.SalesOrderNumber, r.SalesReasonID
        FROM Sales.SalesOrderHeaderSalesReason r
        JOIN Sales.SalesOrderHeader h ON h.SalesOrderID = r.SalesOrderID
        WHERE h.OnlineOrderFlag = 1""",
}


def _decimals_to_float(df: pd.DataFrame) -> pd.DataFrame:
    """pymssql devuelve money/decimal como Decimal; se convierten a float para el análisis."""
    for col in df.columns:
        if df[col].dtype == object:
            sample = df[col].dropna()
            if len(sample) and isinstance(sample.iloc[0], Decimal):
                df[col] = df[col].astype(float)
    return df


def extract_one(name: str, engine=None) -> pd.DataFrame:
    engine = engine or create_engine(mssql_url(settings.mssql_oltp_db))
    with engine.connect() as conn:
        df = pd.read_sql(text(QUERIES[name]), conn)
    return _decimals_to_float(df)


def run(names: list[str] | None = None, staging: Path = STAGING) -> dict[str, int]:
    """Ejecuta todas (o algunas) extracciones y las persiste en Parquet. Devuelve filas por fuente."""
    staging.mkdir(parents=True, exist_ok=True)
    engine = create_engine(mssql_url(settings.mssql_oltp_db))
    counts = {}
    for name in names or QUERIES:
        df = extract_one(name, engine)
        df.to_parquet(staging / f"{name}.parquet", index=False)
        counts[name] = len(df)
        log.info("extraído %-22s %9s filas x %2d columnas -> %s", name, f"{len(df):,}", df.shape[1],
                 (staging / f"{name}.parquet").relative_to(ROOT))
    engine.dispose()
    return counts


def load_staged(name: str, staging: Path = STAGING) -> pd.DataFrame:
    return pd.read_parquet(staging / f"{name}.parquet")

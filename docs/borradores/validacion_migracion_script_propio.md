# Validación de la migración AdventureWorksDW2025 (SQL Server) → adventureworks_dw (PostgreSQL)

Fecha: 2026-09-27 16:50 · Tiempo total: 5.6 s · Tablas: 30 · Filas: 1,047,554

| Tabla | Filas origen | Filas destino | Columnas de control | Suma origen | Suma destino | Tiempo copia (s) | Estado |
|---|---:|---:|---|---|---|---:|:-:|
| AdventureWorksDWBuildVersion | 1 | 1 | - | - | - | 0.0 | OK |
| DatabaseLog | 96 | 96 | - | - | - | 0.0 | OK |
| DimAccount | 99 | 99 | ParentAccountKey, AccountCodeAlternateKey, ParentAccountCodeAlternateKey | 4,235.00, 364,312.00, 132,814.00 | 4,235.00, 364,312.00, 132,814.00 | 0.0 | OK |
| DimCurrency | 105 | 105 | - | - | - | 0.0 | OK |
| DimCustomer | 18,484 | 18,484 | GeographyKey, YearlyIncome, TotalChildren, NumberChildrenAtHome | 4,768,064.00, 1,059,240,000.00, 34,091.00, 18,559.00 | 4,768,064.00, 1,059,240,000.00, 34,091.00, 18,559.00 | 0.2 | OK |
| DimDate | 3,652 | 3,652 | DateKey, DayNumberOfWeek, DayNumberOfMonth, DayNumberOfYear | 73,389,389,838.00, 14,605.00, 57,438.00, 668,682.00 | 73,389,389,838.00, 14,605.00, 57,438.00, 668,682.00 | 0.0 | OK |
| DimDepartmentGroup | 7 | 7 | ParentDepartmentGroupKey | 6.00 | 6.00 | 0.0 | OK |
| DimEmployee | 296 | 296 | ParentEmployeeKey, SalesTerritoryKey, PayFrequency, BaseRate | 32,202.00, 3,169.00, 428.00, 5,478.04 | 32,202.00, 3,169.00, 428.00, 5,478.04 | 0.1 | OK |
| DimGeography | 655 | 655 | SalesTerritoryKey | 3,350.00 | 3,350.00 | 0.0 | OK |
| DimOrganization | 14 | 14 | ParentOrganizationKey, CurrencyKey | 105.00, 939.00 | 105.00, 939.00 | 0.0 | OK |
| DimProduct | 606 | 606 | ProductSubcategoryKey, StandardCost, SafetyStockLevel, ReorderPoint | 4,815.00, 171,535.00, 300,092.00, 225,069.00 | 4,815.00, 171,535.00, 300,092.00, 225,069.00 | 0.1 | OK |
| DimProductCategory | 4 | 4 | ProductCategoryAlternateKey | 10.00 | 10.00 | 0.0 | OK |
| DimProductSubcategory | 37 | 37 | ProductSubcategoryAlternateKey, ProductCategoryKey | 703.00, 103.00 | 703.00, 103.00 | 0.0 | OK |
| DimPromotion | 16 | 16 | PromotionAlternateKey, DiscountPct, MinQty, MaxQty | 136.00, 3.52, 153.00, 138.00 | 136.00, 3.52, 153.00, 138.00 | 0.0 | OK |
| DimReseller | 701 | 701 | GeographyKey, NumberEmployees, OrderMonth, FirstOrderYear | 237,615.00, 28,397.00, 3,411.00, 1,277,502.00 | 237,615.00, 28,397.00, 3,411.00, 1,277,502.00 | 0.0 | OK |
| DimSalesReason | 10 | 10 | SalesReasonAlternateKey | 55.00 | 55.00 | 0.0 | OK |
| DimSalesTerritory | 11 | 11 | SalesTerritoryAlternateKey | 55.00 | 55.00 | 0.0 | OK |
| DimScenario | 3 | 3 | - | - | - | 0.0 | OK |
| FactAdditionalInternationalProductDescription | 1,911 | 1,911 | ProductKey | 428,889.00 | 428,889.00 | 0.0 | OK |
| FactCallCenter | 120 | 120 | DateKey, LevelOneOperators, LevelTwoOperators, TotalOperators | 2,416,861,860.00, 257.00, 976.00, 1,283.00 | 2,416,861,860.00, 257.00, 976.00, 1,283.00 | 0.0 | OK |
| FactCurrencyRate | 14,264 | 14,264 | CurrencyKey, DateKey, AverageRate, EndOfDayRate | 757,106.00, 287,010,464,048.00, 7,475.68, 7,475.74 | 757,106.00, 287,010,464,048.00, 7,475.68, 7,475.74 | 0.0 | OK |
| FactFinance | 39,409 | 39,409 | DateKey, OrganizationKey, DepartmentGroupKey, ScenarioKey | 792,905,806,874.00, 272,544.00, 173,874.00, 44,255.00 | 792,905,806,874.00, 272,544.00, 173,874.00, 44,255.00 | 0.1 | OK |
| FactInternetSales | 60,398 | 60,398 | ProductKey, OrderDateKey, DueDateKey, ShipDateKey | 26,427,624.00, 1,215,795,730,492.00, 1,215,818,031,423.00, 1,215,808,021,548.00 | 26,427,624.00, 1,215,795,730,492.00, 1,215,818,031,423.00, 1,215,808,021,548.00 | 0.6 | OK |
| FactInternetSalesReason | 64,515 | 64,515 | SalesOrderLineNumber, SalesReasonKey | 126,336.00, 134,852.00 | 126,336.00, 134,852.00 | 0.1 | OK |
| FactProductInventory | 776,286 | 776,286 | ProductKey, DateKey, UnitCost, UnitsIn | 235,602,801.00, 15,621,506,350,710.00, 128,657,992.06, 270,969.00 | 235,602,801.00, 15,621,506,350,710.00, 128,657,992.06, 270,969.00 | 1.7 | OK |
| FactResellerSales | 60,855 | 60,855 | ProductKey, OrderDateKey, DueDateKey, ShipDateKey | 25,090,847.00, 1,224,622,065,017.00, 1,224,664,320,608.00, 1,224,664,016,333.00 | 25,090,847.00, 1,224,622,065,017.00, 1,224,664,320,608.00, 1,224,664,016,333.00 | 0.7 | OK |
| FactSalesQuota | 163 | 163 | EmployeeKey, DateKey, CalendarYear, CalendarQuarter | 46,619.00, 3,279,567,298.00, 327,944.00, 416.00 | 46,619.00, 3,279,567,298.00, 327,944.00, 416.00 | 0.0 | OK |
| FactSurveyResponse | 2,727 | 2,727 | DateKey, CustomerKey, ProductCategoryKey, ProductSubcategoryKey | 54,868,216,305.00, 53,922,393.00, 9,720.00, 74,627.00 | 54,868,216,305.00, 53,922,393.00, 9,720.00, 74,627.00 | 0.0 | OK |
| NewFactCurrencyRate | 50 | 50 | AverageRate, EndOfDayRate, CurrencyKey, DateKey | 50.01, 50.02, 150.00, - | 50.01, 50.02, 150.00, - | 0.0 | OK |
| ProspectiveBuyer | 2,059 | 2,059 | YearlyIncome, TotalChildren, NumberChildrenAtHome, NumberCarsOwned | 109,740,000.00, 3,885.00, 2,159.00, 3,183.00 | 109,740,000.00, 3,885.00, 2,159.00, 3,183.00 | 0.0 | OK |

Resultado: todas las tablas coinciden.

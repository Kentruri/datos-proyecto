# Diccionario de datos: AdventureWorksDW2025

Extraído el 2026-09-27T16:42:13 · 1 esquemas · 31 tablas · 359 columnas · 44 llaves foráneas · 1,047,563 filas

## Esquema dbo

| Tabla | Filas | Columnas | Descripción |
|---|---:|---:|---|
| AdventureWorksDWBuildVersion | 1 | 2 |  |
| DatabaseLog | 96 | 8 |  |
| DimAccount | 99 | 10 |  |
| DimCurrency | 105 | 3 |  |
| DimCustomer | 18,484 | 29 |  |
| DimDate | 3,652 | 19 |  |
| DimDepartmentGroup | 7 | 3 |  |
| DimEmployee | 296 | 31 |  |
| DimGeography | 655 | 11 |  |
| DimOrganization | 14 | 5 |  |
| DimProduct | 606 | 36 |  |
| DimProductCategory | 4 | 5 |  |
| DimProductSubcategory | 37 | 6 |  |
| DimPromotion | 16 | 16 |  |
| DimReseller | 701 | 20 |  |
| DimSalesReason | 10 | 4 |  |
| DimSalesTerritory | 11 | 6 |  |
| DimScenario | 3 | 2 |  |
| FactAdditionalInternationalProductDescription | 1,911 | 3 |  |
| FactCallCenter | 120 | 14 |  |
| FactCurrencyRate | 14,264 | 5 |  |
| FactFinance | 39,409 | 8 |  |
| FactInternetSales | 60,398 | 26 |  |
| FactInternetSalesReason | 64,515 | 3 |  |
| FactProductInventory | 776,286 | 7 |  |
| FactResellerSales | 60,855 | 27 |  |
| FactSalesQuota | 163 | 7 |  |
| FactSurveyResponse | 2,727 | 8 |  |
| NewFactCurrencyRate | 50 | 6 |  |
| ProspectiveBuyer | 2,059 | 24 |  |
| sysdiagrams | 9 | 5 |  |

### dbo.AdventureWorksDWBuildVersion

*Filas: 1 · Columnas: 2 · Llave primaria: (ninguna) · FKs salientes: 0 · Referenciada por: 0*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| DBVersion | nvarchar(50) | sí |  |  |
| VersionDate | datetime | sí |  |  |

### dbo.DatabaseLog

*Filas: 96 · Columnas: 8 · Llave primaria: DatabaseLogID · FKs salientes: 0 · Referenciada por: 0*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| DatabaseLogID | int | no | PK | (identity) |
| PostTime | datetime | no |  |  |
| DatabaseUser | nvarchar(128) | no |  |  |
| Event | nvarchar(128) | no |  |  |
| Schema | nvarchar(128) | sí |  |  |
| Object | nvarchar(128) | sí |  |  |
| TSQL | nvarchar(max) | no |  |  |
| XmlEvent | xml | no |  |  |

### dbo.DimAccount

*Filas: 99 · Columnas: 10 · Llave primaria: AccountKey · FKs salientes: 1 · Referenciada por: 2*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| AccountKey | int | no | PK | (identity) |
| ParentAccountKey | int | sí | FK → dbo.DimAccount.AccountKey |  |
| AccountCodeAlternateKey | int | sí |  |  |
| ParentAccountCodeAlternateKey | int | sí |  |  |
| AccountDescription | nvarchar(50) | sí |  |  |
| AccountType | nvarchar(50) | sí |  |  |
| Operator | nvarchar(50) | sí |  |  |
| CustomMembers | nvarchar(300) | sí |  |  |
| ValueType | nvarchar(50) | sí |  |  |
| CustomMemberOptions | nvarchar(200) | sí |  |  |

Referenciada por: dbo.DimAccount, dbo.FactFinance

### dbo.DimCurrency

*Filas: 105 · Columnas: 3 · Llave primaria: CurrencyKey · FKs salientes: 0 · Referenciada por: 4*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| CurrencyKey | int | no | PK | (identity) |
| CurrencyAlternateKey | nchar(3) | no |  |  |
| CurrencyName | nvarchar(50) | no |  |  |

Referenciada por: dbo.DimOrganization, dbo.FactCurrencyRate, dbo.FactInternetSales, dbo.FactResellerSales

### dbo.DimCustomer

*Filas: 18,484 · Columnas: 29 · Llave primaria: CustomerKey · FKs salientes: 1 · Referenciada por: 2*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| CustomerKey | int | no | PK | (identity) |
| GeographyKey | int | sí | FK → dbo.DimGeography.GeographyKey |  |
| CustomerAlternateKey | nvarchar(15) | no |  |  |
| Title | nvarchar(8) | sí |  |  |
| FirstName | nvarchar(50) | sí |  |  |
| MiddleName | nvarchar(50) | sí |  |  |
| LastName | nvarchar(50) | sí |  |  |
| NameStyle | bit | sí |  |  |
| BirthDate | date | sí |  |  |
| MaritalStatus | nchar(1) | sí |  |  |
| Suffix | nvarchar(10) | sí |  |  |
| Gender | nvarchar(1) | sí |  |  |
| EmailAddress | nvarchar(50) | sí |  |  |
| YearlyIncome | money | sí |  |  |
| TotalChildren | tinyint | sí |  |  |
| NumberChildrenAtHome | tinyint | sí |  |  |
| EnglishEducation | nvarchar(40) | sí |  |  |
| SpanishEducation | nvarchar(40) | sí |  |  |
| FrenchEducation | nvarchar(40) | sí |  |  |
| EnglishOccupation | nvarchar(100) | sí |  |  |
| SpanishOccupation | nvarchar(100) | sí |  |  |
| FrenchOccupation | nvarchar(100) | sí |  |  |
| HouseOwnerFlag | nchar(1) | sí |  |  |
| NumberCarsOwned | tinyint | sí |  |  |
| AddressLine1 | nvarchar(120) | sí |  |  |
| AddressLine2 | nvarchar(120) | sí |  |  |
| Phone | nvarchar(20) | sí |  |  |
| DateFirstPurchase | date | sí |  |  |
| CommuteDistance | nvarchar(15) | sí |  |  |

Referenciada por: dbo.FactInternetSales, dbo.FactSurveyResponse

### dbo.DimDate

*Filas: 3,652 · Columnas: 19 · Llave primaria: DateKey · FKs salientes: 0 · Referenciada por: 8*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| DateKey | int | no | PK |  |
| FullDateAlternateKey | date | no |  |  |
| DayNumberOfWeek | tinyint | no |  |  |
| EnglishDayNameOfWeek | nvarchar(10) | no |  |  |
| SpanishDayNameOfWeek | nvarchar(10) | no |  |  |
| FrenchDayNameOfWeek | nvarchar(10) | no |  |  |
| DayNumberOfMonth | tinyint | no |  |  |
| DayNumberOfYear | smallint | no |  |  |
| WeekNumberOfYear | tinyint | no |  |  |
| EnglishMonthName | nvarchar(10) | no |  |  |
| SpanishMonthName | nvarchar(10) | no |  |  |
| FrenchMonthName | nvarchar(10) | no |  |  |
| MonthNumberOfYear | tinyint | no |  |  |
| CalendarQuarter | tinyint | no |  |  |
| CalendarYear | smallint | no |  |  |
| CalendarSemester | tinyint | no |  |  |
| FiscalQuarter | tinyint | no |  |  |
| FiscalYear | smallint | no |  |  |
| FiscalSemester | tinyint | no |  |  |

Referenciada por: dbo.FactCallCenter, dbo.FactCurrencyRate, dbo.FactFinance, dbo.FactInternetSales, dbo.FactProductInventory, dbo.FactResellerSales, dbo.FactSalesQuota, dbo.FactSurveyResponse

### dbo.DimDepartmentGroup

*Filas: 7 · Columnas: 3 · Llave primaria: DepartmentGroupKey · FKs salientes: 1 · Referenciada por: 2*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| DepartmentGroupKey | int | no | PK | (identity) |
| ParentDepartmentGroupKey | int | sí | FK → dbo.DimDepartmentGroup.DepartmentGroupKey |  |
| DepartmentGroupName | nvarchar(50) | sí |  |  |

Referenciada por: dbo.DimDepartmentGroup, dbo.FactFinance

### dbo.DimEmployee

*Filas: 296 · Columnas: 31 · Llave primaria: EmployeeKey · FKs salientes: 2 · Referenciada por: 3*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| EmployeeKey | int | no | PK | (identity) |
| ParentEmployeeKey | int | sí | FK → dbo.DimEmployee.EmployeeKey |  |
| EmployeeNationalIDAlternateKey | nvarchar(15) | sí |  |  |
| ParentEmployeeNationalIDAlternateKey | nvarchar(15) | sí |  |  |
| SalesTerritoryKey | int | sí | FK → dbo.DimSalesTerritory.SalesTerritoryKey |  |
| FirstName | nvarchar(50) | no |  |  |
| LastName | nvarchar(50) | no |  |  |
| MiddleName | nvarchar(50) | sí |  |  |
| NameStyle | bit | no |  |  |
| Title | nvarchar(50) | sí |  |  |
| HireDate | date | sí |  |  |
| BirthDate | date | sí |  |  |
| LoginID | nvarchar(256) | sí |  |  |
| EmailAddress | nvarchar(50) | sí |  |  |
| Phone | nvarchar(25) | sí |  |  |
| MaritalStatus | nchar(1) | sí |  |  |
| EmergencyContactName | nvarchar(50) | sí |  |  |
| EmergencyContactPhone | nvarchar(25) | sí |  |  |
| SalariedFlag | bit | sí |  |  |
| Gender | nchar(1) | sí |  |  |
| PayFrequency | tinyint | sí |  |  |
| BaseRate | money | sí |  |  |
| VacationHours | smallint | sí |  |  |
| SickLeaveHours | smallint | sí |  |  |
| CurrentFlag | bit | no |  |  |
| SalesPersonFlag | bit | no |  |  |
| DepartmentName | nvarchar(50) | sí |  |  |
| StartDate | date | sí |  |  |
| EndDate | date | sí |  |  |
| Status | nvarchar(50) | sí |  |  |
| EmployeePhoto | varbinary(max) | sí |  |  |

Referenciada por: dbo.DimEmployee, dbo.FactResellerSales, dbo.FactSalesQuota

### dbo.DimGeography

*Filas: 655 · Columnas: 11 · Llave primaria: GeographyKey · FKs salientes: 1 · Referenciada por: 2*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| GeographyKey | int | no | PK | (identity) |
| City | nvarchar(30) | sí |  |  |
| StateProvinceCode | nvarchar(3) | sí |  |  |
| StateProvinceName | nvarchar(50) | sí |  |  |
| CountryRegionCode | nvarchar(3) | sí |  |  |
| EnglishCountryRegionName | nvarchar(50) | sí |  |  |
| SpanishCountryRegionName | nvarchar(50) | sí |  |  |
| FrenchCountryRegionName | nvarchar(50) | sí |  |  |
| PostalCode | nvarchar(15) | sí |  |  |
| SalesTerritoryKey | int | sí | FK → dbo.DimSalesTerritory.SalesTerritoryKey |  |
| IpAddressLocator | nvarchar(15) | sí |  |  |

Referenciada por: dbo.DimCustomer, dbo.DimReseller

### dbo.DimOrganization

*Filas: 14 · Columnas: 5 · Llave primaria: OrganizationKey · FKs salientes: 2 · Referenciada por: 2*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| OrganizationKey | int | no | PK | (identity) |
| ParentOrganizationKey | int | sí | FK → dbo.DimOrganization.OrganizationKey |  |
| PercentageOfOwnership | nvarchar(16) | sí |  |  |
| OrganizationName | nvarchar(50) | sí |  |  |
| CurrencyKey | int | sí | FK → dbo.DimCurrency.CurrencyKey |  |

Referenciada por: dbo.DimOrganization, dbo.FactFinance

### dbo.DimProduct

*Filas: 606 · Columnas: 36 · Llave primaria: ProductKey · FKs salientes: 1 · Referenciada por: 3*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| ProductKey | int | no | PK | (identity) |
| ProductAlternateKey | nvarchar(25) | sí |  |  |
| ProductSubcategoryKey | int | sí | FK → dbo.DimProductSubcategory.ProductSubcategoryKey |  |
| WeightUnitMeasureCode | nchar(3) | sí |  |  |
| SizeUnitMeasureCode | nchar(3) | sí |  |  |
| EnglishProductName | nvarchar(50) | no |  |  |
| SpanishProductName | nvarchar(50) | no |  |  |
| FrenchProductName | nvarchar(50) | no |  |  |
| StandardCost | money | sí |  |  |
| FinishedGoodsFlag | bit | no |  |  |
| Color | nvarchar(15) | no |  |  |
| SafetyStockLevel | smallint | sí |  |  |
| ReorderPoint | smallint | sí |  |  |
| ListPrice | money | sí |  |  |
| Size | nvarchar(50) | sí |  |  |
| SizeRange | nvarchar(50) | sí |  |  |
| Weight | float | sí |  |  |
| DaysToManufacture | int | sí |  |  |
| ProductLine | nchar(2) | sí |  |  |
| DealerPrice | money | sí |  |  |
| Class | nchar(2) | sí |  |  |
| Style | nchar(2) | sí |  |  |
| ModelName | nvarchar(50) | sí |  |  |
| LargePhoto | varbinary(max) | sí |  |  |
| EnglishDescription | nvarchar(400) | sí |  |  |
| FrenchDescription | nvarchar(400) | sí |  |  |
| ChineseDescription | nvarchar(400) | sí |  |  |
| ArabicDescription | nvarchar(400) | sí |  |  |
| HebrewDescription | nvarchar(400) | sí |  |  |
| ThaiDescription | nvarchar(400) | sí |  |  |
| GermanDescription | nvarchar(400) | sí |  |  |
| JapaneseDescription | nvarchar(400) | sí |  |  |
| TurkishDescription | nvarchar(400) | sí |  |  |
| StartDate | datetime | sí |  |  |
| EndDate | datetime | sí |  |  |
| Status | nvarchar(7) | sí |  |  |

Referenciada por: dbo.FactInternetSales, dbo.FactProductInventory, dbo.FactResellerSales

### dbo.DimProductCategory

*Filas: 4 · Columnas: 5 · Llave primaria: ProductCategoryKey · FKs salientes: 0 · Referenciada por: 1*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| ProductCategoryKey | int | no | PK | (identity) |
| ProductCategoryAlternateKey | int | sí |  |  |
| EnglishProductCategoryName | nvarchar(50) | no |  |  |
| SpanishProductCategoryName | nvarchar(50) | no |  |  |
| FrenchProductCategoryName | nvarchar(50) | no |  |  |

Referenciada por: dbo.DimProductSubcategory

### dbo.DimProductSubcategory

*Filas: 37 · Columnas: 6 · Llave primaria: ProductSubcategoryKey · FKs salientes: 1 · Referenciada por: 1*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| ProductSubcategoryKey | int | no | PK | (identity) |
| ProductSubcategoryAlternateKey | int | sí |  |  |
| EnglishProductSubcategoryName | nvarchar(50) | no |  |  |
| SpanishProductSubcategoryName | nvarchar(50) | no |  |  |
| FrenchProductSubcategoryName | nvarchar(50) | no |  |  |
| ProductCategoryKey | int | sí | FK → dbo.DimProductCategory.ProductCategoryKey |  |

Referenciada por: dbo.DimProduct

### dbo.DimPromotion

*Filas: 16 · Columnas: 16 · Llave primaria: PromotionKey · FKs salientes: 0 · Referenciada por: 2*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| PromotionKey | int | no | PK | (identity) |
| PromotionAlternateKey | int | sí |  |  |
| EnglishPromotionName | nvarchar(255) | sí |  |  |
| SpanishPromotionName | nvarchar(255) | sí |  |  |
| FrenchPromotionName | nvarchar(255) | sí |  |  |
| DiscountPct | float | sí |  |  |
| EnglishPromotionType | nvarchar(50) | sí |  |  |
| SpanishPromotionType | nvarchar(50) | sí |  |  |
| FrenchPromotionType | nvarchar(50) | sí |  |  |
| EnglishPromotionCategory | nvarchar(50) | sí |  |  |
| SpanishPromotionCategory | nvarchar(50) | sí |  |  |
| FrenchPromotionCategory | nvarchar(50) | sí |  |  |
| StartDate | datetime | no |  |  |
| EndDate | datetime | sí |  |  |
| MinQty | int | sí |  |  |
| MaxQty | int | sí |  |  |

Referenciada por: dbo.FactInternetSales, dbo.FactResellerSales

### dbo.DimReseller

*Filas: 701 · Columnas: 20 · Llave primaria: ResellerKey · FKs salientes: 1 · Referenciada por: 1*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| ResellerKey | int | no | PK | (identity) |
| GeographyKey | int | sí | FK → dbo.DimGeography.GeographyKey |  |
| ResellerAlternateKey | nvarchar(15) | sí |  |  |
| Phone | nvarchar(25) | sí |  |  |
| BusinessType | varchar(20) | no |  |  |
| ResellerName | nvarchar(50) | no |  |  |
| NumberEmployees | int | sí |  |  |
| OrderFrequency | char(1) | sí |  |  |
| OrderMonth | tinyint | sí |  |  |
| FirstOrderYear | int | sí |  |  |
| LastOrderYear | int | sí |  |  |
| ProductLine | nvarchar(50) | sí |  |  |
| AddressLine1 | nvarchar(60) | sí |  |  |
| AddressLine2 | nvarchar(60) | sí |  |  |
| AnnualSales | money | sí |  |  |
| BankName | nvarchar(50) | sí |  |  |
| MinPaymentType | tinyint | sí |  |  |
| MinPaymentAmount | money | sí |  |  |
| AnnualRevenue | money | sí |  |  |
| YearOpened | int | sí |  |  |

Referenciada por: dbo.FactResellerSales

### dbo.DimSalesReason

*Filas: 10 · Columnas: 4 · Llave primaria: SalesReasonKey · FKs salientes: 0 · Referenciada por: 1*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| SalesReasonKey | int | no | PK | (identity) |
| SalesReasonAlternateKey | int | no |  |  |
| SalesReasonName | nvarchar(50) | no |  |  |
| SalesReasonReasonType | nvarchar(50) | no |  |  |

Referenciada por: dbo.FactInternetSalesReason

### dbo.DimSalesTerritory

*Filas: 11 · Columnas: 6 · Llave primaria: SalesTerritoryKey · FKs salientes: 0 · Referenciada por: 4*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| SalesTerritoryKey | int | no | PK | (identity) |
| SalesTerritoryAlternateKey | int | sí |  |  |
| SalesTerritoryRegion | nvarchar(50) | no |  |  |
| SalesTerritoryCountry | nvarchar(50) | no |  |  |
| SalesTerritoryGroup | nvarchar(50) | sí |  |  |
| SalesTerritoryImage | varbinary(max) | sí |  |  |

Referenciada por: dbo.DimEmployee, dbo.DimGeography, dbo.FactInternetSales, dbo.FactResellerSales

### dbo.DimScenario

*Filas: 3 · Columnas: 2 · Llave primaria: ScenarioKey · FKs salientes: 0 · Referenciada por: 1*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| ScenarioKey | int | no | PK | (identity) |
| ScenarioName | nvarchar(50) | sí |  |  |

Referenciada por: dbo.FactFinance

### dbo.FactAdditionalInternationalProductDescription

*Filas: 1,911 · Columnas: 3 · Llave primaria: ProductKey, CultureName · FKs salientes: 0 · Referenciada por: 0*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| ProductKey | int | no | PK |  |
| CultureName | nvarchar(50) | no | PK |  |
| ProductDescription | nvarchar(max) | no |  |  |

### dbo.FactCallCenter

*Filas: 120 · Columnas: 14 · Llave primaria: FactCallCenterID · FKs salientes: 1 · Referenciada por: 0*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| FactCallCenterID | int | no | PK | (identity) |
| DateKey | int | no | FK → dbo.DimDate.DateKey |  |
| WageType | nvarchar(15) | no |  |  |
| Shift | nvarchar(20) | no |  |  |
| LevelOneOperators | smallint | no |  |  |
| LevelTwoOperators | smallint | no |  |  |
| TotalOperators | smallint | no |  |  |
| Calls | int | no |  |  |
| AutomaticResponses | int | no |  |  |
| Orders | int | no |  |  |
| IssuesRaised | smallint | no |  |  |
| AverageTimePerIssue | smallint | no |  |  |
| ServiceGrade | float | no |  |  |
| Date | datetime | sí |  |  |

### dbo.FactCurrencyRate

*Filas: 14,264 · Columnas: 5 · Llave primaria: CurrencyKey, DateKey · FKs salientes: 2 · Referenciada por: 0*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| CurrencyKey | int | no | PK, FK → dbo.DimCurrency.CurrencyKey |  |
| DateKey | int | no | PK, FK → dbo.DimDate.DateKey |  |
| AverageRate | float | no |  |  |
| EndOfDayRate | float | no |  |  |
| Date | datetime | sí |  |  |

### dbo.FactFinance

*Filas: 39,409 · Columnas: 8 · Llave primaria: (ninguna) · FKs salientes: 5 · Referenciada por: 0*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| FinanceKey | int | no |  | (identity) |
| DateKey | int | no | FK → dbo.DimDate.DateKey |  |
| OrganizationKey | int | no | FK → dbo.DimOrganization.OrganizationKey |  |
| DepartmentGroupKey | int | no | FK → dbo.DimDepartmentGroup.DepartmentGroupKey |  |
| ScenarioKey | int | no | FK → dbo.DimScenario.ScenarioKey |  |
| AccountKey | int | no | FK → dbo.DimAccount.AccountKey |  |
| Amount | float | no |  |  |
| Date | datetime | sí |  |  |

### dbo.FactInternetSales

*Filas: 60,398 · Columnas: 26 · Llave primaria: SalesOrderLineNumber, SalesOrderNumber · FKs salientes: 8 · Referenciada por: 1*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| ProductKey | int | no | FK → dbo.DimProduct.ProductKey |  |
| OrderDateKey | int | no | FK → dbo.DimDate.DateKey |  |
| DueDateKey | int | no | FK → dbo.DimDate.DateKey |  |
| ShipDateKey | int | no | FK → dbo.DimDate.DateKey |  |
| CustomerKey | int | no | FK → dbo.DimCustomer.CustomerKey |  |
| PromotionKey | int | no | FK → dbo.DimPromotion.PromotionKey |  |
| CurrencyKey | int | no | FK → dbo.DimCurrency.CurrencyKey |  |
| SalesTerritoryKey | int | no | FK → dbo.DimSalesTerritory.SalesTerritoryKey |  |
| SalesOrderNumber | nvarchar(20) | no | PK |  |
| SalesOrderLineNumber | tinyint | no | PK |  |
| RevisionNumber | tinyint | no |  |  |
| OrderQuantity | smallint | no |  |  |
| UnitPrice | money | no |  |  |
| ExtendedAmount | money | no |  |  |
| UnitPriceDiscountPct | float | no |  |  |
| DiscountAmount | float | no |  |  |
| ProductStandardCost | money | no |  |  |
| TotalProductCost | money | no |  |  |
| SalesAmount | money | no |  |  |
| TaxAmt | money | no |  |  |
| Freight | money | no |  |  |
| CarrierTrackingNumber | nvarchar(25) | sí |  |  |
| CustomerPONumber | nvarchar(25) | sí |  |  |
| OrderDate | datetime | sí |  |  |
| DueDate | datetime | sí |  |  |
| ShipDate | datetime | sí |  |  |

Referenciada por: dbo.FactInternetSalesReason

### dbo.FactInternetSalesReason

*Filas: 64,515 · Columnas: 3 · Llave primaria: SalesReasonKey, SalesOrderLineNumber, SalesOrderNumber · FKs salientes: 2 · Referenciada por: 0*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| SalesOrderNumber | nvarchar(20) | no | PK, FK → dbo.FactInternetSales.SalesOrderNumber |  |
| SalesOrderLineNumber | tinyint | no | PK, FK → dbo.FactInternetSales.SalesOrderLineNumber |  |
| SalesReasonKey | int | no | PK, FK → dbo.DimSalesReason.SalesReasonKey |  |

### dbo.FactProductInventory

*Filas: 776,286 · Columnas: 7 · Llave primaria: ProductKey, DateKey · FKs salientes: 2 · Referenciada por: 0*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| ProductKey | int | no | PK, FK → dbo.DimProduct.ProductKey |  |
| DateKey | int | no | PK, FK → dbo.DimDate.DateKey |  |
| MovementDate | date | no |  |  |
| UnitCost | money | no |  |  |
| UnitsIn | int | no |  |  |
| UnitsOut | int | no |  |  |
| UnitsBalance | int | no |  |  |

### dbo.FactResellerSales

*Filas: 60,855 · Columnas: 27 · Llave primaria: SalesOrderLineNumber, SalesOrderNumber · FKs salientes: 9 · Referenciada por: 0*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| ProductKey | int | no | FK → dbo.DimProduct.ProductKey |  |
| OrderDateKey | int | no | FK → dbo.DimDate.DateKey |  |
| DueDateKey | int | no | FK → dbo.DimDate.DateKey |  |
| ShipDateKey | int | no | FK → dbo.DimDate.DateKey |  |
| ResellerKey | int | no | FK → dbo.DimReseller.ResellerKey |  |
| EmployeeKey | int | no | FK → dbo.DimEmployee.EmployeeKey |  |
| PromotionKey | int | no | FK → dbo.DimPromotion.PromotionKey |  |
| CurrencyKey | int | no | FK → dbo.DimCurrency.CurrencyKey |  |
| SalesTerritoryKey | int | no | FK → dbo.DimSalesTerritory.SalesTerritoryKey |  |
| SalesOrderNumber | nvarchar(20) | no | PK |  |
| SalesOrderLineNumber | tinyint | no | PK |  |
| RevisionNumber | tinyint | sí |  |  |
| OrderQuantity | smallint | sí |  |  |
| UnitPrice | money | sí |  |  |
| ExtendedAmount | money | sí |  |  |
| UnitPriceDiscountPct | float | sí |  |  |
| DiscountAmount | float | sí |  |  |
| ProductStandardCost | money | sí |  |  |
| TotalProductCost | money | sí |  |  |
| SalesAmount | money | sí |  |  |
| TaxAmt | money | sí |  |  |
| Freight | money | sí |  |  |
| CarrierTrackingNumber | nvarchar(25) | sí |  |  |
| CustomerPONumber | nvarchar(25) | sí |  |  |
| OrderDate | datetime | sí |  |  |
| DueDate | datetime | sí |  |  |
| ShipDate | datetime | sí |  |  |

### dbo.FactSalesQuota

*Filas: 163 · Columnas: 7 · Llave primaria: SalesQuotaKey · FKs salientes: 2 · Referenciada por: 0*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| SalesQuotaKey | int | no | PK | (identity) |
| EmployeeKey | int | no | FK → dbo.DimEmployee.EmployeeKey |  |
| DateKey | int | no | FK → dbo.DimDate.DateKey |  |
| CalendarYear | smallint | no |  |  |
| CalendarQuarter | tinyint | no |  |  |
| SalesAmountQuota | money | no |  |  |
| Date | datetime | sí |  |  |

### dbo.FactSurveyResponse

*Filas: 2,727 · Columnas: 8 · Llave primaria: SurveyResponseKey · FKs salientes: 2 · Referenciada por: 0*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| SurveyResponseKey | int | no | PK | (identity) |
| DateKey | int | no | FK → dbo.DimDate.DateKey |  |
| CustomerKey | int | no | FK → dbo.DimCustomer.CustomerKey |  |
| ProductCategoryKey | int | no |  |  |
| EnglishProductCategoryName | nvarchar(50) | no |  |  |
| ProductSubcategoryKey | int | no |  |  |
| EnglishProductSubcategoryName | nvarchar(50) | no |  |  |
| Date | datetime | sí |  |  |

### dbo.NewFactCurrencyRate

*Filas: 50 · Columnas: 6 · Llave primaria: (ninguna) · FKs salientes: 0 · Referenciada por: 0*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| AverageRate | real | sí |  |  |
| CurrencyID | nvarchar(3) | sí |  |  |
| CurrencyDate | date | sí |  |  |
| EndOfDayRate | real | sí |  |  |
| CurrencyKey | int | sí |  |  |
| DateKey | int | sí |  |  |

### dbo.ProspectiveBuyer

*Filas: 2,059 · Columnas: 24 · Llave primaria: ProspectiveBuyerKey · FKs salientes: 0 · Referenciada por: 0*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| ProspectiveBuyerKey | int | no | PK | (identity) |
| ProspectAlternateKey | nvarchar(15) | sí |  |  |
| FirstName | nvarchar(50) | sí |  |  |
| MiddleName | nvarchar(50) | sí |  |  |
| LastName | nvarchar(50) | sí |  |  |
| BirthDate | datetime | sí |  |  |
| MaritalStatus | nchar(1) | sí |  |  |
| Gender | nvarchar(1) | sí |  |  |
| EmailAddress | nvarchar(50) | sí |  |  |
| YearlyIncome | money | sí |  |  |
| TotalChildren | tinyint | sí |  |  |
| NumberChildrenAtHome | tinyint | sí |  |  |
| Education | nvarchar(40) | sí |  |  |
| Occupation | nvarchar(100) | sí |  |  |
| HouseOwnerFlag | nchar(1) | sí |  |  |
| NumberCarsOwned | tinyint | sí |  |  |
| AddressLine1 | nvarchar(120) | sí |  |  |
| AddressLine2 | nvarchar(120) | sí |  |  |
| City | nvarchar(30) | sí |  |  |
| StateProvinceCode | nvarchar(3) | sí |  |  |
| PostalCode | nvarchar(15) | sí |  |  |
| Phone | nvarchar(20) | sí |  |  |
| Salutation | nvarchar(8) | sí |  |  |
| Unknown | int | sí |  |  |

### dbo.sysdiagrams

*Filas: 9 · Columnas: 5 · Llave primaria: diagram_id · FKs salientes: 0 · Referenciada por: 0*

| Columna | Tipo | Nulo | Llave | Descripción |
|---|---|:-:|---|---|
| name | nvarchar(128) | no |  |  |
| principal_id | int | no |  |  |
| diagram_id | int | no | PK | (identity) |
| version | int | sí |  |  |
| definition | varbinary(max) | sí |  |  |

## Otros objetos (vistas, procedimientos, funciones, triggers)

| Tipo | Objeto | Descripción |
|---|---|---|
| SQL_SCALAR_FUNCTION | dbo.udfBuildISO8601Date |  |
| SQL_SCALAR_FUNCTION | dbo.udfMinimumDate |  |
| SQL_SCALAR_FUNCTION | dbo.udfTwoDigitZeroFill |  |
| VIEW | dbo.vAssocSeqLineItems |  |
| VIEW | dbo.vAssocSeqOrders |  |
| VIEW | dbo.vDMPrep |  |
| VIEW | dbo.vTargetMail |  |
| VIEW | dbo.vTimeSeries |  |

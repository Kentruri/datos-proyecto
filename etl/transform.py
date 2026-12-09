"""Fase de TRANSFORMACIÓN: convierte los datos crudos del área de staging en las
dimensiones y tablas de hechos del datamart (esquema estrella).

Reglas principales
  * Llaves subrogadas enteras generadas por el ETL; fila "desconocido" (-1) en cada dimensión.
  * dim_product es una dimensión lentamente cambiante tipo 2: una fila por período de
    precio/costo (ProductListPriceHistory + ProductCostHistory); cada línea de venta se
    asocia a la versión vigente en la fecha del pedido.
  * Demografía de clientes y revendedores extraída de columnas XML del OLTP.
  * Impuesto y flete del encabezado prorrateados a la línea en proporción a su importe,
    con ajuste de redondeo en la última línea para conservar el total del pedido.
  * Ventas por internet = pedidos con OnlineOrderFlag = 1 (cliente individual);
    ventas por revendedor = pedidos con OnlineOrderFlag = 0 (cliente tienda + vendedor).
"""
from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from .config import ROOT
from .extract import load_staged

log = logging.getLogger("etl.transform")
UNKNOWN = -1
TRANSFORMED = ROOT / "data" / "transformed"

NS_INDIVIDUAL = "{http://schemas.microsoft.com/sqlserver/2004/07/adventure-works/IndividualSurvey}"
NS_STORE = "{http://schemas.microsoft.com/sqlserver/2004/07/adventure-works/StoreSurvey}"

BUSINESS_TYPES = {"BM": "Value Added Reseller", "BS": "Specialty Bike Shop", "OS": "Warehouse"}
PRODUCT_LINES = {"M": "Mountain", "R": "Road", "S": "Standard", "T": "Touring"}
CLASSES = {"H": "High", "M": "Medium", "L": "Low"}
STYLES = {"W": "Womens", "M": "Mens", "U": "Universal"}
DAYS_ES = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
MONTHS_ES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto",
             "Septiembre", "Octubre", "Noviembre", "Diciembre"]


# ----------------------------------------------------------------------------
# utilidades
# ----------------------------------------------------------------------------
def parse_survey(xml_text: str | None, ns: str, fields: list[str]) -> dict:
    """Extrae elementos simples de un documento XML (Demographics) a un diccionario."""
    out = {f: None for f in fields}
    if not xml_text:
        return out
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return out
    for f in fields:
        el = root.find(f"{ns}{f}")
        if el is not None and el.text is not None:
            out[f] = el.text.strip()
    return out


def to_date(s: pd.Series) -> pd.Series:
    """Serie de fechas (date) tolerante a nulos y a sufijo 'Z' de los XML."""
    return pd.to_datetime(s.astype("string").str.rstrip("Z"), errors="coerce").dt.date


def date_key(s: pd.Series) -> pd.Series:
    d = pd.to_datetime(s, errors="coerce")
    return (d.dt.year * 10000 + d.dt.month * 100 + d.dt.day).astype("Int64")


def full_name(df: pd.DataFrame, first="FirstName", middle="MiddleName", last="LastName") -> pd.Series:
    parts = [df[first].fillna(""), df[middle].fillna(""), df[last].fillna("")]
    return (parts[0] + " " + parts[1] + " " + parts[2]).str.replace(r"\s+", " ", regex=True).str.strip()


def strip_code(s: pd.Series) -> pd.Series:
    return s.astype("string").str.strip().replace("", pd.NA)


def with_unknown(df: pd.DataFrame, key: str, values: dict) -> pd.DataFrame:
    """Antepone la fila 'desconocido' (llave -1) a una dimensión."""
    row = {c: None for c in df.columns}
    row.update({key: UNKNOWN, **values})
    return pd.concat([pd.DataFrame([row]), df], ignore_index=True)


# ----------------------------------------------------------------------------
# dimensiones
# ----------------------------------------------------------------------------
def build_dim_date(start: date, end: date) -> pd.DataFrame:
    dt = pd.date_range(start, end, freq="D")
    df = pd.DataFrame({
        "date_key": (dt.year * 10000 + dt.month * 100 + dt.day),
        "full_date": dt.date,
        "day_of_week": ((dt.dayofweek + 1) % 7) + 1,          # 1 = domingo ... 7 = sábado
        "day_name": dt.day_name(),
        "day_name_es": [DAYS_ES[i] for i in dt.dayofweek],
        "day_of_month": dt.day,
        "day_of_year": dt.dayofyear,
        "week_of_year": dt.isocalendar().week.values,
        "month_number": dt.month,
        "month_name": dt.month_name(),
        "month_name_es": [MONTHS_ES[m - 1] for m in dt.month],
        "calendar_quarter": dt.quarter,
        "calendar_year": dt.year,
        "calendar_semester": np.where(dt.month <= 6, 1, 2),
        "fiscal_quarter": ((dt.month - 7) % 12) // 3 + 1,      # año fiscal inicia el 1 de julio
        "fiscal_year": np.where(dt.month >= 7, dt.year + 1, dt.year),
        "fiscal_semester": np.where(dt.month >= 7, 1, 2),
        "is_weekend": dt.dayofweek >= 5,
    })
    return with_unknown(df, "date_key", {
        "full_date": date(1900, 1, 1), "day_of_week": 0, "day_name": "Unknown", "day_name_es": "Desconocido",
        "day_of_month": 0, "day_of_year": 0, "week_of_year": 0, "month_number": 0, "month_name": "Unknown",
        "month_name_es": "Desconocido", "calendar_quarter": 0, "calendar_year": 0, "calendar_semester": 0,
        "fiscal_quarter": 0, "fiscal_year": 0, "fiscal_semester": 0, "is_weekend": False})


def build_dim_sales_territory(src: pd.DataFrame) -> pd.DataFrame:
    df = src.sort_values("TerritoryID").reset_index(drop=True)
    out = pd.DataFrame({
        "sales_territory_key": np.arange(1, len(df) + 1), "territory_id": df.TerritoryID,
        "territory_name": df.TerritoryName, "country_region_code": df.CountryRegionCode,
        "country_region_name": df.CountryRegionName, "territory_group": df.TerritoryGroup})
    return with_unknown(out, "sales_territory_key", {"territory_id": UNKNOWN, "territory_name": "Desconocido",
                        "country_region_code": "N/A", "country_region_name": "Desconocido", "territory_group": "Desconocido"})


def build_dim_currency(src: pd.DataFrame) -> pd.DataFrame:
    df = src.sort_values("CurrencyCode").reset_index(drop=True)
    out = pd.DataFrame({"currency_key": np.arange(1, len(df) + 1), "currency_code": df.CurrencyCode.str.strip(),
                        "currency_name": df.CurrencyName})
    return with_unknown(out, "currency_key", {"currency_code": "N/A", "currency_name": "Desconocida"})


def build_dim_promotion(src: pd.DataFrame) -> pd.DataFrame:
    df = src.sort_values("SpecialOfferID").reset_index(drop=True)
    out = pd.DataFrame({
        "promotion_key": np.arange(1, len(df) + 1), "special_offer_id": df.SpecialOfferID,
        "promotion_name": df.Description, "discount_pct": df.DiscountPct.round(4), "promotion_type": df.Type,
        "promotion_category": df.Category, "start_date": to_date(df.StartDate), "end_date": to_date(df.EndDate),
        "min_qty": df.MinQty, "max_qty": df.MaxQty.astype("Int64")})
    return with_unknown(out, "promotion_key", {"special_offer_id": UNKNOWN, "promotion_name": "Desconocida", "discount_pct": 0,
                        "promotion_type": "Desconocido", "promotion_category": "Desconocido",
                        "start_date": date(1900, 1, 1), "end_date": date(1900, 1, 1), "min_qty": 0})


def build_dim_sales_reason(src: pd.DataFrame) -> pd.DataFrame:
    df = src.sort_values("SalesReasonID").reset_index(drop=True)
    out = pd.DataFrame({"sales_reason_key": np.arange(1, len(df) + 1), "sales_reason_id": df.SalesReasonID,
                        "sales_reason_name": df.SalesReasonName, "reason_type": df.ReasonType})
    return with_unknown(out, "sales_reason_key", {"sales_reason_id": UNKNOWN, "sales_reason_name": "Desconocido", "reason_type": "Desconocido"})


def build_dim_product(product: pd.DataFrame, history: pd.DataFrame) -> pd.DataFrame:
    """SCD tipo 2: una versión por período de precio de lista; productos sin historial = 1 versión."""
    prod = product.copy()
    hist = history.copy()
    hist["StartDate"] = pd.to_datetime(hist.StartDate)
    hist["EndDate"] = pd.to_datetime(hist.EndDate)
    no_hist = prod[~prod.ProductID.isin(hist.ProductID)]
    single = pd.DataFrame({"ProductID": no_hist.ProductID, "StartDate": pd.to_datetime(no_hist.SellStartDate),
                           "EndDate": pd.NaT, "ListPrice": no_hist.ListPrice, "StandardCost": no_hist.StandardCost})
    ver = pd.concat([hist, single], ignore_index=True).sort_values(["ProductID", "StartDate"]).reset_index(drop=True)
    ver["StandardCost"] = ver.StandardCost.fillna(ver.ProductID.map(prod.set_index("ProductID").StandardCost))
    ver["version"] = ver.groupby("ProductID").cumcount() + 1
    ver["is_current"] = ver.version == ver.groupby("ProductID").version.transform("max")
    ver["product_key"] = np.arange(1, len(ver) + 1)
    d = ver.merge(prod.drop(columns=["ListPrice", "StandardCost"]), on="ProductID", how="left")

    out = pd.DataFrame({
        "product_key": d.product_key, "product_id": d.ProductID, "product_number": d.ProductNumber,
        "product_name": d.ProductName, "color": d.Color, "size": d.Size, "size_unit": strip_code(d.SizeUnitMeasureCode),
        "weight": d.Weight.round(2), "weight_unit": strip_code(d.WeightUnitMeasureCode),
        "product_line_code": strip_code(d.ProductLine), "product_line": strip_code(d.ProductLine).map(PRODUCT_LINES),
        "class_code": strip_code(d.Class), "class": strip_code(d.Class).map(CLASSES),
        "style_code": strip_code(d.Style), "style": strip_code(d.Style).map(STYLES),
        "model_name": d.ModelName, "subcategory_name": d.SubcategoryName, "category_name": d.CategoryName,
        "description": d.Description,
        "standard_cost": d.StandardCost.round(4), "list_price": d.ListPrice.round(4),
        "dealer_price": (d.ListPrice * 0.6).round(4),
        "days_to_manufacture": d.DaysToManufacture, "safety_stock_level": d.SafetyStockLevel,
        "reorder_point": d.ReorderPoint, "make_flag": d.MakeFlag.astype(bool), "finished_goods_flag": d.FinishedGoodsFlag.astype(bool),
        "sell_start_date": to_date(d.SellStartDate), "sell_end_date": to_date(d.SellEndDate),
        "discontinued_date": to_date(d.DiscontinuedDate),
        "version": d.version, "start_date": d.StartDate.dt.date, "end_date": d.EndDate.dt.date, "is_current": d.is_current,
    })
    return with_unknown(out, "product_key", {
        "product_id": UNKNOWN, "product_number": "N/A", "product_name": "Desconocido", "standard_cost": 0, "list_price": 0,
        "dealer_price": 0, "days_to_manufacture": 0, "safety_stock_level": 0, "reorder_point": 0, "make_flag": False,
        "finished_goods_flag": False, "sell_start_date": date(1900, 1, 1), "version": 1, "start_date": date(1900, 1, 1),
        "is_current": True})


def build_dim_customer(src: pd.DataFrame) -> pd.DataFrame:
    df = src.sort_values("CustomerID").reset_index(drop=True)
    fields = ["TotalPurchaseYTD", "DateFirstPurchase", "BirthDate", "MaritalStatus", "YearlyIncome", "Gender",
              "TotalChildren", "NumberChildrenAtHome", "Education", "Occupation", "HomeOwnerFlag",
              "NumberCarsOwned", "CommuteDistance"]
    demo = pd.DataFrame([parse_survey(x, NS_INDIVIDUAL, fields) for x in df.Demographics])
    out = pd.DataFrame({
        "customer_key": np.arange(1, len(df) + 1), "customer_id": df.CustomerID, "person_id": df.PersonID,
        "account_number": df.AccountNumber, "title": df.Title, "first_name": df.FirstName, "middle_name": df.MiddleName,
        "last_name": df.LastName, "suffix": df.Suffix, "full_name": full_name(df),
        "email_address": df.EmailAddress, "phone": df.PhoneNumber,
        "birth_date": to_date(demo.BirthDate), "marital_status": demo.MaritalStatus, "gender": demo.Gender,
        "yearly_income": demo.YearlyIncome,
        "total_children": pd.to_numeric(demo.TotalChildren).astype("Int64"),
        "number_children_at_home": pd.to_numeric(demo.NumberChildrenAtHome).astype("Int64"),
        "education": demo.Education, "occupation": demo.Occupation,
        "house_owner_flag": demo.HomeOwnerFlag.map({"1": True, "0": False}).astype("boolean"),
        "number_cars_owned": pd.to_numeric(demo.NumberCarsOwned).astype("Int64"),
        "commute_distance": demo.CommuteDistance, "date_first_purchase": to_date(demo.DateFirstPurchase),
        "total_purchase_ytd": pd.to_numeric(demo.TotalPurchaseYTD).round(4),
        "address_line1": df.AddressLine1, "address_line2": df.AddressLine2, "city": df.City,
        "state_province_code": strip_code(df.StateProvinceCode), "state_province_name": df.StateProvinceName,
        "country_region_code": df.CountryRegionCode, "country_region_name": df.CountryRegionName,
        "postal_code": df.PostalCode, "territory_name": df.TerritoryName,
    })
    return with_unknown(out, "customer_key", {"customer_id": UNKNOWN, "account_number": "N/A", "first_name": "Desconocido",
                        "last_name": "N/A", "full_name": "Desconocido"})


def build_dim_reseller(src: pd.DataFrame) -> pd.DataFrame:
    df = src.sort_values("StoreID").reset_index(drop=True)
    fields = ["AnnualSales", "AnnualRevenue", "BankName", "BusinessType", "YearOpened", "Specialty", "SquareFeet",
              "Brands", "Internet", "NumberEmployees"]
    demo = pd.DataFrame([parse_survey(x, NS_STORE, fields) for x in df.Demographics])
    out = pd.DataFrame({
        "reseller_key": np.arange(1, len(df) + 1), "store_id": df.StoreID, "reseller_name": df.ResellerName,
        "business_type_code": demo.BusinessType, "business_type": demo.BusinessType.map(BUSINESS_TYPES),
        "annual_sales": pd.to_numeric(demo.AnnualSales), "annual_revenue": pd.to_numeric(demo.AnnualRevenue),
        "bank_name": demo.BankName, "year_opened": pd.to_numeric(demo.YearOpened).astype("Int64"),
        "specialty": demo.Specialty, "square_feet": pd.to_numeric(demo.SquareFeet).astype("Int64"),
        "brands": demo.Brands, "internet": demo.Internet,
        "number_employees": pd.to_numeric(demo.NumberEmployees).astype("Int64"),
        "sales_person_id": df.SalesPersonID.astype("Int64"),
        "sales_person_name": (df.SalesPersonFirstName.fillna("") + " " + df.SalesPersonLastName.fillna("")).str.strip(),
        "address_line1": df.AddressLine1, "address_line2": df.AddressLine2, "city": df.City,
        "state_province_code": strip_code(df.StateProvinceCode), "state_province_name": df.StateProvinceName,
        "country_region_code": df.CountryRegionCode, "country_region_name": df.CountryRegionName,
        "postal_code": df.PostalCode, "territory_name": df.TerritoryName,
    })
    return with_unknown(out, "reseller_key", {"store_id": UNKNOWN, "reseller_name": "Desconocido"})


def build_dim_employee(src: pd.DataFrame) -> pd.DataFrame:
    df = src.sort_values("BusinessEntityID").reset_index(drop=True)
    key_of = dict(zip(df.BusinessEntityID, np.arange(1, len(df) + 1)))
    out = pd.DataFrame({
        "employee_key": np.arange(1, len(df) + 1), "business_entity_id": df.BusinessEntityID,
        "national_id_number": df.NationalIDNumber, "login_id": df.LoginID,
        "first_name": df.FirstName, "middle_name": df.MiddleName, "last_name": df.LastName, "full_name": full_name(df),
        "job_title": df.JobTitle, "department_name": df.DepartmentName, "email_address": df.EmailAddress,
        "phone": df.PhoneNumber, "birth_date": to_date(df.BirthDate), "marital_status": df.MaritalStatus,
        "gender": df.Gender, "hire_date": to_date(df.HireDate), "salaried_flag": df.SalariedFlag.astype(bool),
        "vacation_hours": df.VacationHours, "sick_leave_hours": df.SickLeaveHours, "current_flag": df.CurrentFlag.astype(bool),
        "is_sales_person": df.IsSalesPerson.astype(bool), "sales_territory_name": df.SalesTerritoryName,
        "sales_quota": df.SalesQuota, "bonus": df.Bonus, "commission_pct": df.CommissionPct,
        "sales_ytd": df.SalesYTD, "sales_last_year": df.SalesLastYear,
        "manager_employee_key": df.ManagerBusinessEntityID.map(key_of).astype("Int64"),
    })
    return with_unknown(out, "employee_key", {"business_entity_id": UNKNOWN, "first_name": "Desconocido", "last_name": "N/A",
                        "full_name": "Desconocido", "is_sales_person": False})


# ----------------------------------------------------------------------------
# hechos
# ----------------------------------------------------------------------------
def lookup_product_version(lines: pd.DataFrame, dim_product: pd.DataFrame) -> pd.Series:
    """Versión SCD2 del producto vigente en la fecha del pedido (con respaldo a la más cercana)."""
    ver = dim_product.loc[dim_product.product_key != UNKNOWN,
                          ["product_key", "product_id", "version", "start_date", "end_date"]].copy()
    ver["start"] = pd.to_datetime(ver.start_date)
    ver["end"] = pd.to_datetime(ver.end_date).fillna(pd.Timestamp("2262-01-01"))
    c = lines[["line_id", "ProductID", "OrderDate"]].merge(ver, left_on="ProductID", right_on="product_id", how="left")
    c["rank"] = np.select([(c.OrderDate >= c.start) & (c.OrderDate <= c.end), c.OrderDate >= c.start], [0, 1], default=2)
    c["ver_sort"] = np.where(c["rank"] == 2, c.version, -c.version)   # en rango > última iniciada > primera
    best = c.sort_values(["line_id", "rank", "ver_sort"]).drop_duplicates("line_id").set_index("line_id")
    return lines.line_id.map(best.product_key).fillna(UNKNOWN).astype(int)


def build_facts(so: pd.DataFrame, dims: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, pd.DataFrame, list[dict]]:
    so = so.sort_values(["SalesOrderID", "SalesOrderDetailID"]).reset_index(drop=True)
    so["line_id"] = np.arange(len(so))
    so["OrderDate"] = pd.to_datetime(so.OrderDate)
    so["line_number"] = so.groupby("SalesOrderID").cumcount() + 1

    # medidas de la línea
    so["extended_amount"] = (so.OrderQty * so.UnitPrice).round(4)
    so["discount_amount"] = (so.extended_amount * so.UnitPriceDiscount).round(4)
    so["sales_amount"] = so.LineTotal.round(4)

    # prorrateo de impuesto y flete del encabezado en proporción al importe de cada línea
    order_total = so.groupby("SalesOrderID").LineTotal.transform("sum")
    share = (so.LineTotal / order_total).fillna(0)
    so["tax_amount"] = (so.TaxAmt * share).round(4)
    so["freight_line"] = (so.Freight * share).round(4)
    is_last = so.SalesOrderDetailID == so.groupby("SalesOrderID").SalesOrderDetailID.transform("max")
    for col, header in (("tax_amount", "TaxAmt"), ("freight_line", "Freight")):
        diff = so[header] - so.groupby("SalesOrderID")[col].transform("sum")
        so.loc[is_last, col] = (so.loc[is_last, col] + diff[is_last]).round(4)

    # llaves subrogadas
    dp = dims["dim_product"].set_index("product_key")
    so["product_key"] = lookup_product_version(so, dims["dim_product"])
    so["product_standard_cost"] = so.product_key.map(dp.standard_cost).fillna(0).round(4)
    so["total_product_cost"] = (so.OrderQty * so.product_standard_cost).round(4)
    so["gross_margin"] = (so.sales_amount - so.total_product_cost).round(4)
    so["order_date_key"] = date_key(so.OrderDate)
    so["due_date_key"] = date_key(so.DueDate)
    so["ship_date_key"] = date_key(so.ShipDate)
    so["promotion_key"] = so.SpecialOfferID.map(dims["dim_promotion"].set_index("special_offer_id").promotion_key).fillna(UNKNOWN).astype(int)
    so["currency_key"] = so.ToCurrencyCode.fillna("USD").str.strip().map(dims["dim_currency"].set_index("currency_code").currency_key).fillna(UNKNOWN).astype(int)
    so["sales_territory_key"] = so.TerritoryID.map(dims["dim_sales_territory"].set_index("territory_id").sales_territory_key).fillna(UNKNOWN).astype(int)
    so["customer_key"] = so.CustomerID.map(dims["dim_customer"].set_index("customer_id").customer_key).fillna(UNKNOWN).astype(int)
    so["reseller_key"] = so.StoreID.map(dims["dim_reseller"].set_index("store_id").reseller_key).fillna(UNKNOWN).astype(int)
    so["employee_key"] = so.SalesPersonID.map(dims["dim_employee"].set_index("business_entity_id").employee_key).fillna(UNKNOWN).astype(int)

    common = {
        "sales_order_number": so.SalesOrderNumber, "sales_order_line_number": so.line_number,
        "product_key": so.product_key, "order_date_key": so.order_date_key, "due_date_key": so.due_date_key,
        "ship_date_key": so.ship_date_key,
    }
    measures = {
        "sales_order_id": so.SalesOrderID, "sales_order_detail_id": so.SalesOrderDetailID,
        "revision_number": so.RevisionNumber, "carrier_tracking_number": so.CarrierTrackingNumber,
        "customer_po_number": so.PurchaseOrderNumber, "order_quantity": so.OrderQty,
        "unit_price": so.UnitPrice.round(4), "extended_amount": so.extended_amount,
        "unit_price_discount_pct": so.UnitPriceDiscount.round(4), "discount_amount": so.discount_amount,
        "product_standard_cost": so.product_standard_cost, "total_product_cost": so.total_product_cost,
        "sales_amount": so.sales_amount, "tax_amount": so.tax_amount, "freight": so.freight_line,
        "gross_margin": so.gross_margin, "order_date": so.OrderDate.dt.date, "due_date": to_date(so.DueDate),
        "ship_date": to_date(so.ShipDate),
    }
    online = so.OnlineOrderFlag.astype(bool)
    internet = pd.DataFrame({**common, "customer_key": so.customer_key, "promotion_key": so.promotion_key,
                             "currency_key": so.currency_key, "sales_territory_key": so.sales_territory_key, **measures})[online]
    reseller = pd.DataFrame({**common, "reseller_key": so.reseller_key, "employee_key": so.employee_key,
                             "promotion_key": so.promotion_key, "currency_key": so.currency_key,
                             "sales_territory_key": so.sales_territory_key, **measures})[~online]

    # controles de calidad
    checks = []
    for name, f, keys in (("fact_internet_sales", internet, ["product_key", "customer_key", "promotion_key", "currency_key", "sales_territory_key"]),
                          ("fact_reseller_sales", reseller, ["product_key", "reseller_key", "employee_key", "promotion_key", "currency_key", "sales_territory_key"])):
        for k in keys:
            checks.append({"tabla": name, "control": f"líneas con {k} desconocido (-1)", "valor": int((f[k] == UNKNOWN).sum()), "esperado": 0})
        checks.append({"tabla": name, "control": "líneas con sales_amount ≠ extended_amount - discount_amount (tolerancia 0,01)",
                       "valor": int(((f.sales_amount - (f.extended_amount - f.discount_amount)).abs() > 0.01).sum()), "esperado": 0})
        checks.append({"tabla": name, "control": "líneas duplicadas (pedido, línea)",
                       "valor": int(f.duplicated(["sales_order_number", "sales_order_line_number"]).sum()), "esperado": 0})
        checks.append({"tabla": name, "control": "líneas con cantidad <= 0", "valor": int((f.order_quantity <= 0).sum()), "esperado": 0})
    hdr = so.drop_duplicates("SalesOrderID")
    checks.append({"tabla": "ambas", "control": "impuesto prorrateado - impuesto de encabezados (diferencia absoluta)",
                   "valor": round(abs(float(so.tax_amount.sum() - hdr.TaxAmt.sum())), 4), "esperado": 0})
    checks.append({"tabla": "ambas", "control": "flete prorrateado - flete de encabezados (diferencia absoluta)",
                   "valor": round(abs(float(so.freight_line.sum() - hdr.Freight.sum())), 4), "esperado": 0})
    checks.append({"tabla": "ambas", "control": "líneas que usaron versión de producto fuera de su vigencia (respaldo a la más cercana)",
                   "valor": int(_out_of_range(so, dims["dim_product"])), "esperado": "informativo"})
    return internet, reseller, checks


def _out_of_range(so: pd.DataFrame, dim_product: pd.DataFrame) -> int:
    dp = dim_product.set_index("product_key")
    start = pd.to_datetime(so.product_key.map(dp.start_date))
    end = pd.to_datetime(so.product_key.map(dp.end_date)).fillna(pd.Timestamp("2262-01-01"))
    return int(((so.OrderDate < start) | (so.OrderDate > end)).sum())


def build_bridge(reasons: pd.DataFrame, dim_sales_reason: pd.DataFrame) -> pd.DataFrame:
    key = dim_sales_reason.set_index("sales_reason_id").sales_reason_key
    out = pd.DataFrame({"sales_order_number": reasons.SalesOrderNumber,
                        "sales_reason_key": reasons.SalesReasonID.map(key).fillna(UNKNOWN).astype(int)})
    return out.drop_duplicates().sort_values(["sales_order_number", "sales_reason_key"]).reset_index(drop=True)


# ----------------------------------------------------------------------------
def run(out_dir: Path = TRANSFORMED) -> tuple[dict[str, pd.DataFrame], list[dict]]:
    """Construye todas las tablas del datamart y las persiste en data/transformed/*.parquet."""
    so = load_staged("sales_order")
    dates = pd.concat([pd.to_datetime(so.OrderDate), pd.to_datetime(so.DueDate), pd.to_datetime(so.ShipDate)]).dropna()
    frames = {
        "dim_date": build_dim_date(date(dates.min().year, 1, 1), date(dates.max().year, 12, 31)),
        "dim_sales_territory": build_dim_sales_territory(load_staged("sales_territory")),
        "dim_currency": build_dim_currency(load_staged("currency")),
        "dim_promotion": build_dim_promotion(load_staged("special_offer")),
        "dim_sales_reason": build_dim_sales_reason(load_staged("sales_reason")),
        "dim_product": build_dim_product(load_staged("product"), load_staged("product_price_history")),
        "dim_customer": build_dim_customer(load_staged("customer")),
        "dim_reseller": build_dim_reseller(load_staged("reseller")),
        "dim_employee": build_dim_employee(load_staged("employee")),
    }
    for name, df in frames.items():
        log.info("dimensión %-22s %7s filas x %2d columnas", name, f"{len(df):,}", df.shape[1])
    internet, reseller, checks = build_facts(so, frames)
    frames["fact_internet_sales"] = internet
    frames["fact_reseller_sales"] = reseller
    frames["bridge_internet_sales_reason"] = build_bridge(load_staged("sales_order_reason"), frames["dim_sales_reason"])
    for name in ("fact_internet_sales", "fact_reseller_sales", "bridge_internet_sales_reason"):
        log.info("hechos    %-22s %7s filas x %2d columnas", name, f"{len(frames[name]):,}", frames[name].shape[1])
    for c in checks:
        log.info("control   %-20s %-85s = %s (esperado %s)", c["tabla"], c["control"], c["valor"], c["esperado"])

    out_dir.mkdir(parents=True, exist_ok=True)
    for name, df in frames.items():
        df.to_parquet(out_dir / f"{name}.parquet", index=False)
    pd.DataFrame([{k: str(v) for k, v in c.items()} for c in checks]).to_parquet(out_dir / "_quality_checks.parquet", index=False)
    return frames, checks


def load_transformed(out_dir: Path = TRANSFORMED) -> tuple[dict[str, pd.DataFrame], list[dict]]:
    names = ["dim_date", "dim_sales_territory", "dim_currency", "dim_promotion", "dim_sales_reason", "dim_product",
             "dim_customer", "dim_reseller", "dim_employee", "fact_internet_sales", "fact_reseller_sales",
             "bridge_internet_sales_reason"]
    frames = {n: pd.read_parquet(out_dir / f"{n}.parquet", dtype_backend="numpy_nullable") for n in names}
    checks = pd.read_parquet(out_dir / "_quality_checks.parquet").to_dict("records")
    return frames, checks

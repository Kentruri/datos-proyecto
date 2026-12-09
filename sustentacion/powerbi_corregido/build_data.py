"""Datos para la réplica del Resumen de Power BI: versión de Juan (venta x AverageRate) y corregida (USD)."""
import json, os, sys
from pathlib import Path
import pandas as pd, psycopg, pymssql
from dotenv import dotenv_values

env = dotenv_values("/Users/cloudnonic/Documents/analisis de datos/.env")
ms = pymssql.connect(server=env["MSSQL_HOST"], port=int(env["MSSQL_PORT"]), user=env["MSSQL_USER"],
                     password=env["MSSQL_PASSWORD"], database=env["MSSQL_OLTP_DB"])
rates = pd.read_sql("""select d.SalesOrderDetailID sales_order_detail_id, cast(coalesce(cr.AverageRate,1) as float) rate,
                       coalesce(cr.ToCurrencyCode,'USD') moneda
                       from Sales.SalesOrderDetail d join Sales.SalesOrderHeader h on h.SalesOrderID=d.SalesOrderID
                       left join Sales.CurrencyRate cr on cr.CurrencyRateID=h.CurrencyRateID""", ms)
pg = psycopg.connect(host="/tmp", dbname=env["PG_DM_DB"])
q = """select '{c}' canal, to_char(f.order_date,'YYYY-MM') ym, t.territory_name terr, p.category_name cat, p.product_name prod,
       f.sales_order_number so, f.sales_order_detail_id, f.sales_amount::float usd, f.total_product_cost::float cost
       from {t} f join dim_sales_territory t using(sales_territory_key) join dim_product p using(product_key)"""
df = pd.concat([pd.read_sql(q.format(c="Internet", t="fact_internet_sales"), pg),
                pd.read_sql(q.format(c="Reseller", t="fact_reseller_sales"), pg)])
df = df.merge(rates, on="sales_order_detail_id", how="left")
assert df.rate.notna().all()
df["juan"] = df.usd * df.rate

for col in ("usd", "juan", "cost"):
    print(col, df.groupby("canal")[col].sum().round(0).to_dict(), round(df[col].sum()))
print("pedidos", df.so.nunique())
print("Juan por territorio:", (df.groupby("terr").juan.sum() / 1e6).round(2).sort_values(ascending=False).head(6).to_dict())
print("USD  por territorio:", (df.groupby("terr").usd.sum() / 1e6).round(2).sort_values(ascending=False).head(6).to_dict())
print("monedas (ventas USD por moneda del pedido):", (df.groupby("moneda").usd.sum() / 1e6).round(2).to_dict())
print("tasa promedio por moneda:", df.groupby("moneda").rate.mean().round(3).to_dict())

ch = {"Internet": 0, "Reseller": 1}
terrs = sorted(df.terr.unique()); cats = sorted(df.cat.unique()); prods = sorted(df["prod"].unique()); yms = sorted(df.ym.unique())
ix = lambda lst: {v: i for i, v in enumerate(lst)}
ti, ci, pi, yi = ix(terrs), ix(cats), ix(prods), ix(yms)
# celdas aditivas: canal, mes, territorio, categoría, producto -> usd, juan, costo
g = df.groupby(["canal", "ym", "terr", "cat", "prod"], as_index=False)[["usd", "juan", "cost"]].sum()
cells = [[ch[r.canal], yi[r.ym], ti[r.terr], ci[r.cat], pi[r.prod], round(r.usd, 2), round(r.juan, 2), round(r.cost, 2)] for r in g.itertuples()]
# pedidos distintos: sin filtro de categoría (canal, mes, territorio) y con categoría (canal, mes, territorio, categoría)
o1 = df.groupby(["canal", "ym", "terr"]).so.nunique().reset_index()
o2 = df.groupby(["canal", "ym", "terr", "cat"]).so.nunique().reset_index()
orders = [[ch[r.canal], yi[r.ym], ti[r.terr], int(r.so)] for r in o1.itertuples()]
orders_cat = [[ch[r.canal], yi[r.ym], ti[r.terr], ci[r.cat], int(r.so)] for r in o2.itertuples()]
out = {"yms": yms, "terrs": terrs, "cats": cats, "prods": prods, "cells": cells, "orders": orders, "ordersCat": orders_cat}
Path(sys.argv[1]).write_text("window.DATA=" + json.dumps(out, separators=(",", ":")) + ";")
print("celdas", len(cells), "bytes", Path(sys.argv[1]).stat().st_size)

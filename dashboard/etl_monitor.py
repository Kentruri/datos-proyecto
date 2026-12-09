"""Monitor del ETL: corre el ETL en vivo y muestra, de forma visual, que lo cargado
en el datamart (PostgreSQL) cuadra con la base operacional (SQL Server).

    streamlit run dashboard/etl_monitor.py --server.port 8502
"""
from __future__ import annotations

import re
import subprocess
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import pyarrow.parquet as pq
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from etl.config import mssql_connect, pg_connect, settings  # noqa: E402
from etl.load import LOAD_ORDER  # noqa: E402

ORIGEN, DESTINO, INK2, GRID = "#2a78d6", "#1baf7a", "#52514e", "#e1e0d9"

st.set_page_config(page_title="Monitor del ETL · AdventureWorks", layout="wide")
st.markdown("""
<style>
.block-container {padding-top: 2rem; max-width: 1400px;}
.flow {display: flex; align-items: stretch; gap: 0; margin: .4rem 0 1.2rem 0;}
.card {flex: 1; border: 1px solid #d9d8d0; border-radius: 10px; padding: .8rem 1rem; background: #fbfbf9;}
.card.db {background: #0d366b; border-color: #0d366b; color: #fff;}
.card.ok {background: #e8f6ef; border-color: #1baf7a;}
.card .k {font-size: .78rem; letter-spacing: .06em; text-transform: uppercase; opacity: .75;}
.card .v {font-size: 1.55rem; font-weight: 700; line-height: 1.25; margin-top: .15rem;}
.card .s {font-size: .85rem; opacity: .8;}
.arrow {display: flex; align-items: center; padding: 0 .45rem; color: #e34948; font-size: 1.6rem; font-weight: 700;}
</style>""", unsafe_allow_html=True)


def n_es(x) -> str:
    return f"{int(x):,}".replace(",", ".")


def m_es(x) -> str:
    return f"{float(x):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def one(cur, sql):
    cur.execute(sql)
    return cur.fetchone()[0]


def short(line: str) -> str:
    m = re.match(r"^\S+ (\d\d:\d\d:\d\d),\d+ \S+\s+\w+\s+(.*)$", line.rstrip())
    return f"{m.group(1)}  {m.group(2)}" if m else line.rstrip()


# ----------------------------------------------------------------------------- encabezado y botón
st.title("Monitor del ETL")
st.caption("AdventureWorks2025 en SQL Server (OLTP)  →  ETL en Python  →  aw_datamart en PostgreSQL (estrella)")

if st.button("▶  Correr el ETL ahora", type="primary"):
    lines: list[str] = []
    with st.status("Corriendo el ETL: extraer → transformar → cargar → validar…", expanded=True) as status:
        box = st.empty()
        proc = subprocess.Popen([sys.executable, "-u", "-m", "etl.run_etl", "all"], cwd=ROOT,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        for line in proc.stdout:
            lines.append(short(line))
            box.code("\n".join(lines[-20:]), language=None)
        proc.wait()
        last = next((l for l in reversed(lines) if "finalizada en" in l), "")
        status.update(label=f"ETL terminado · {last.split('  ', 1)[-1]}" if proc.returncode == 0 else "El ETL falló",
                      state="complete" if proc.returncode == 0 else "error", expanded=False)

# ----------------------------------------------------------------------------- datos
try:
    pg = pg_connect(settings.pg_dm_db, autocommit=True); pc = pg.cursor()
    ms = mssql_connect(settings.mssql_oltp_db); mc = ms.cursor()
except Exception as exc:  # noqa: BLE001
    st.error(f"No se pudo conectar a las bases: {exc}")
    st.stop()

run_id = one(pc, "SELECT max(run_id) FROM etl_run_log")
pc.execute("SELECT object_name, rows_affected, status, finished_at FROM etl_run_log "
           "WHERE run_id = %s AND step = 'load' ORDER BY log_id", (run_id,))
bitacora = pd.DataFrame(pc.fetchall(), columns=["tabla", "filas_bitacora", "estado", "fin"])
pc.execute("SELECT status FROM etl_run_log WHERE run_id = %s AND step = 'validate'", (run_id,))
val = pc.fetchone()
validacion = val[0] if val else "—"
oltp_tables = one(mc, "SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE = 'BASE TABLE'")
staging = sorted((ROOT / "data" / "staging").glob("*.parquet"))
staging_rows = sum(pq.read_metadata(p).num_rows for p in staging)
transformed = [p for p in (ROOT / "data" / "transformed").glob("*.parquet") if not p.name.startswith("_")]
total_rows = int(bitacora.filas_bitacora.sum())

# ----------------------------------------------------------------------------- flujo
ok_cls = "ok" if validacion == "OK" else ""
st.markdown(f"""
<div class="flow">
  <div class="card db"><div class="k">Origen · SQL Server</div><div class="v">AdventureWorks2025</div><div class="s">{oltp_tables} tablas operacionales</div></div>
  <div class="arrow">→</div>
  <div class="card"><div class="k">1 · Extraer</div><div class="v">{len(staging)} consultas</div><div class="s">{n_es(staging_rows)} filas crudas a Parquet</div></div>
  <div class="arrow">→</div>
  <div class="card"><div class="k">2 · Transformar</div><div class="v">{len(transformed)} tablas</div><div class="s">2 hechos · 9 dimensiones · 1 puente</div></div>
  <div class="arrow">→</div>
  <div class="card"><div class="k">3 · Cargar</div><div class="v">{n_es(total_rows)} filas</div><div class="s">COPY en una sola transacción</div></div>
  <div class="arrow">→</div>
  <div class="card db"><div class="k">Destino · PostgreSQL</div><div class="v">aw_datamart</div><div class="s">esquema estrella</div></div>
  <div class="arrow">→</div>
  <div class="card {ok_cls}"><div class="k">4 · Validar</div><div class="v">{'✅ OK' if validacion == 'OK' else validacion}</div><div class="s">origen vs destino</div></div>
</div>""", unsafe_allow_html=True)
st.caption(f"Última corrida: **{run_id}** · cargada el {bitacora.fin.max():%Y-%m-%d a las %H:%M:%S}")

# ----------------------------------------------------------------------------- 1. ¿cuadran las filas?
st.subheader("1 · ¿Cuadran las filas? SQL Server vs datamart")

ONLINE = "FROM Sales.SalesOrderDetail d JOIN Sales.SalesOrderHeader h ON h.SalesOrderID = d.SalesOrderID WHERE h.OnlineOrderFlag = {}"
mc.execute("SELECT YEAR(MIN(OrderDate)), YEAR(MAX(DueDate)) FROM Sales.SalesOrderHeader")
y0, y1 = mc.fetchone()
days = (date(y1, 12, 31) - date(y0, 1, 1)).days + 1
versions = one(pc, "SELECT count(*) - count(DISTINCT product_id) FROM dim_product WHERE product_key <> -1")

# (qué, tipo, valor SQL Server, valor datamart, filas extra esperadas, por qué)
facts = [
    ("Ventas por internet (líneas)", one(mc, "SELECT COUNT(*) " + ONLINE.format(1)), one(pc, "SELECT COUNT(*) FROM fact_internet_sales")),
    ("Ventas a revendedores (líneas)", one(mc, "SELECT COUNT(*) " + ONLINE.format(0)), one(pc, "SELECT COUNT(*) FROM fact_reseller_sales")),
    ("Motivos de compra (puente)", one(mc, "SELECT COUNT(*) FROM Sales.SalesOrderHeaderSalesReason"), one(pc, "SELECT COUNT(*) FROM bridge_internet_sales_reason")),
]
rows = [(q, "Hecho", n_es(a), n_es(b), b - a, 0, "misma cantidad de líneas") for q, a, b in facts]
for q, flag, table in (("Ventas por internet ($)", 1, "fact_internet_sales"), ("Ventas a revendedores ($)", 0, "fact_reseller_sales")):
    a = float(one(mc, "SELECT SUM(d.LineTotal) " + ONLINE.format(flag)))
    b = float(one(pc, f"SELECT SUM(sales_amount) FROM {table}"))
    rows.append((q, "Hecho", m_es(a), m_es(b), round(b - a, 2), None, "mismo total (redondeo < 0,50)"))
DIMS = [
    ("Clientes", "SELECT COUNT(*) FROM Sales.Customer WHERE PersonID IS NOT NULL AND StoreID IS NULL", "dim_customer"),
    ("Tiendas revendedoras", "SELECT COUNT(*) FROM Sales.Store", "dim_reseller"),
    ("Empleados", "SELECT COUNT(*) FROM HumanResources.Employee", "dim_employee"),
    ("Territorios", "SELECT COUNT(*) FROM Sales.SalesTerritory", "dim_sales_territory"),
    ("Monedas", "SELECT COUNT(*) FROM Sales.Currency", "dim_currency"),
    ("Promociones", "SELECT COUNT(*) FROM Sales.SpecialOffer", "dim_promotion"),
    ("Motivos de compra", "SELECT COUNT(*) FROM Sales.SalesReason", "dim_sales_reason"),
]
for q, src, table in DIMS:
    a, b = one(mc, src), one(pc, f"SELECT COUNT(*) FROM {table}")
    rows.append((q, "Dimensión", n_es(a), n_es(b), b - a, 1, "+1 fila «desconocido» (llave -1)"))
a, b = one(mc, "SELECT COUNT(*) FROM Production.Product"), one(pc, "SELECT COUNT(*) FROM dim_product")
rows.append(("Productos", "Dimensión", n_es(a), n_es(b), b - a, 1 + versions, f"+1 desconocido +{versions} versiones de precio"))
b = one(pc, "SELECT COUNT(*) FROM dim_date")
rows.append(("Fechas", "Dimensión", f"{n_es(days)} días", n_es(b), b - days, 1, f"calendario {y0}–{y1} +1 desconocido"))

tabla = pd.DataFrame(rows, columns=["Qué se compara", "Tipo", "SQL Server", "Datamart", "Diferencia", "esperada", "Por qué"])
tabla["¿Cuadra?"] = [("✅" if abs(d) < 0.5 else "❌") if pd.isna(e) else ("✅" if int(d) == int(e) else "❌")
                     for d, e in zip(tabla.Diferencia, tabla.esperada)]
tabla["Diferencia"] = [("0" if abs(d) < 0.005 else m_es(d)) if pd.isna(e) else (f"+{int(d)}" if d > 0 else str(int(d)))
                       for d, e in zip(tabla.Diferencia, tabla.esperada)]
n_ok = (tabla["¿Cuadra?"] == "✅").sum()

left, right = st.columns([1, 1.9], gap="large")
with left:
    st.metric("Controles que cuadran", f"{n_ok} de {len(tabla)}", "todo cuadra" if n_ok == len(tabla) else "revisar", delta_color="normal" if n_ok == len(tabla) else "inverse")
    labels = [f[0] for f in facts][::-1]
    fig = go.Figure()
    for name, vals, color in (("Datamart (destino)", [f[2] for f in facts][::-1], DESTINO),
                              ("SQL Server (origen)", [f[1] for f in facts][::-1], ORIGEN)):
        fig.add_bar(name=name, y=labels, x=vals, orientation="h", marker_color=color,
                    text=[n_es(v) for v in vals], textposition="outside", cliponaxis=False,
                    hovertemplate="%{y}<br>" + name + ": %{text}<extra></extra>")
    fig.update_layout(barmode="group", height=330, margin=dict(l=0, r=60, t=10, b=0), bargap=0.3, bargroupgap=0.08,
                      legend=dict(orientation="h", y=1.12, x=0, traceorder="reversed"), plot_bgcolor="white",
                      xaxis=dict(showgrid=True, gridcolor=GRID, tickformat=",d", title=None), yaxis=dict(title=None),
                      font=dict(size=13, color=INK2), separators=",.")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.caption("Las tablas de hechos tienen exactamente las mismas líneas que SQL Server.")
with right:
    st.dataframe(tabla[["Qué se compara", "SQL Server", "Datamart", "Diferencia", "¿Cuadra?", "Por qué"]],
                 hide_index=True, width="stretch", height=560,
                 column_config={"¿Cuadra?": st.column_config.TextColumn(width="small"),
                                "Diferencia": st.column_config.TextColumn(width="small"),
                                "Por qué": st.column_config.TextColumn(width="large")})

# ----------------------------------------------------------------------------- 2. columnas de control
st.subheader("2 · Columnas de control")
st.markdown("Cada fila del datamart guarda **en qué corrida del ETL entró** (`etl_run_id`) y **cuándo** (`etl_fecha_carga`). "
            "El `etl_run_id` se cruza con la bitácora `etl_run_log`, que anota cuántas filas cargó cada tabla.")
c1, c2 = st.columns([1, 1.2], gap="large")
with c1:
    st.markdown("**Una venta (SO51176) con sus columnas de control**")
    pc.execute("SELECT sales_order_number AS pedido, product_key, sales_amount AS venta, etl_run_id, "
               "to_char(etl_fecha_carga, 'YYYY-MM-DD HH24:MI:SS') AS etl_fecha_carga "
               "FROM fact_internet_sales WHERE sales_order_number = 'SO51176' ORDER BY sales_order_line_number")
    st.dataframe(pd.DataFrame(pc.fetchall(), columns=[d.name for d in pc.description]), hide_index=True, width="stretch")
with c2:
    st.markdown("**Cruce: filas en cada tabla vs lo que dice la bitácora**")
    cruce = []
    for t in LOAD_ORDER:
        pc.execute(f"SELECT COUNT(*), COUNT(DISTINCT etl_run_id), MAX(etl_run_id) FROM {t}")
        n, runs, rid = pc.fetchone()
        b = bitacora.loc[bitacora.tabla == t, "filas_bitacora"]
        nb = int(b.iloc[0]) if len(b) else None
        cruce.append((t, n_es(n), n_es(nb) if nb is not None else "—", rid, "✅" if nb == n and runs == 1 else "❌"))
    st.dataframe(pd.DataFrame(cruce, columns=["Tabla", "Filas en la tabla", "Filas según bitácora", "etl_run_id", "¿Cuadra?"]),
                 hide_index=True, width="stretch", height=458)

with st.expander("Ver el log de la última corrida"):
    log_file = ROOT / "docs" / "anexos" / "etl_log.txt"
    text = log_file.read_text(encoding="utf-8").splitlines() if log_file.exists() else []
    start = max((i for i, l in enumerate(text) if f"corrida {run_id}" in l), default=0)
    st.code("\n".join(short(l) for l in text[start:]), language=None)

pg.close(); ms.close()

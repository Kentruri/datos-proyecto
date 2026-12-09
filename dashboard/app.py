"""Módulo de visualización de los datamarts Internet Sales y Reseller Sales.

    streamlit run dashboard/app.py

Lee el datamart en PostgreSQL (aw_datamart) construido por la herramienta ETL.
Las funciones que construyen gráficos son puras (DataFrame -> figura) para poder
probarlas sin interfaz (ver dashboard/smoke_test.py).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from etl.config import pg_url, settings  # noqa: E402

# ----------------------------------------------------------------------------- paleta (validada, orden fijo)
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#e34948"]
BLUE_RAMP = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
ORDINAL_RAMP = ["#86b6ef", "#5598e7", "#2a78d6", "#1c5cab", "#104281", "#0d366b"]
SURFACE, PLANE, INK, INK2, MUTED, GRID, AXIS = "#fcfcfb", "#f9f9f7", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
# el color sigue a la entidad: mismo color en todas las vistas
COLOR_CHANNEL = {"Internet": SERIES[0], "Revendedores": SERIES[1]}
COLOR_CATEGORY = {"Bikes": SERIES[2], "Components": SERIES[6], "Clothing": SERIES[4], "Accessories": SERIES[5]}
COLOR_GROUP = {"North America": SERIES[2], "Europe": SERIES[6], "Pacific": SERIES[4]}
COLOR_BUSINESS = {"Value Added Reseller": SERIES[2], "Specialty Bike Shop": SERIES[6], "Warehouse": SERIES[4]}
ISO3 = {"US": "USA", "CA": "CAN", "FR": "FRA", "DE": "DEU", "AU": "AUS", "GB": "GBR"}
INCOME_ORDER = ["0-25000", "25001-50000", "50001-75000", "75001-100000", "greater than 100000"]
MONTHS = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]


# ----------------------------------------------------------------------------- acceso a datos
@st.cache_resource(show_spinner=False)
def get_engine():
    return create_engine(pg_url(settings.pg_dm_db), pool_pre_ping=True)


@st.cache_data(ttl=600, show_spinner="Consultando el datamart...")
def query(sql: str) -> pd.DataFrame:
    with get_engine().connect() as conn:
        return pd.read_sql(text(sql), conn)


BASE_COLS = """
    f.sales_order_number, f.sales_order_line_number, d.full_date AS order_date, d.calendar_year, d.month_number,
    d.calendar_quarter, d.fiscal_year,
    p.product_name, p.subcategory_name, p.category_name, p.model_name, p.color, p.product_line,
    t.territory_name, t.country_region_code, t.country_region_name AS country, t.territory_group,
    pr.promotion_name, pr.promotion_type, pr.promotion_category, cu.currency_code,
    f.order_quantity, f.unit_price, f.unit_price_discount_pct, f.discount_amount, f.sales_amount,
    f.total_product_cost, f.gross_margin, f.tax_amount, f.freight"""

INTERNET_SQL = f"""
    SELECT {BASE_COLS},
           c.customer_key, c.full_name AS customer, c.city AS customer_city, c.country_region_name AS customer_country,
           c.gender, c.marital_status, c.yearly_income, c.education, c.occupation, c.total_children,
           c.number_cars_owned, c.commute_distance, c.house_owner_flag, c.birth_date
    FROM fact_internet_sales f
    JOIN dim_date d ON d.date_key = f.order_date_key
    JOIN dim_product p ON p.product_key = f.product_key
    JOIN dim_customer c ON c.customer_key = f.customer_key
    JOIN dim_sales_territory t ON t.sales_territory_key = f.sales_territory_key
    JOIN dim_promotion pr ON pr.promotion_key = f.promotion_key
    JOIN dim_currency cu ON cu.currency_key = f.currency_key"""

RESELLER_SQL = f"""
    SELECT {BASE_COLS},
           r.reseller_key, r.reseller_name, r.business_type, r.city AS reseller_city, r.country_region_name AS reseller_country,
           r.year_opened, r.number_employees, r.annual_sales,
           e.employee_key, e.full_name AS sales_person, e.job_title, e.sales_territory_name
    FROM fact_reseller_sales f
    JOIN dim_date d ON d.date_key = f.order_date_key
    JOIN dim_product p ON p.product_key = f.product_key
    JOIN dim_reseller r ON r.reseller_key = f.reseller_key
    JOIN dim_employee e ON e.employee_key = f.employee_key
    JOIN dim_sales_territory t ON t.sales_territory_key = f.sales_territory_key
    JOIN dim_promotion pr ON pr.promotion_key = f.promotion_key
    JOIN dim_currency cu ON cu.currency_key = f.currency_key"""

REASONS_SQL = """
    SELECT b.sales_order_number, s.sales_reason_name, s.reason_type
    FROM bridge_internet_sales_reason b JOIN dim_sales_reason s ON s.sales_reason_key = b.sales_reason_key"""


@st.cache_data(ttl=600, show_spinner="Cargando ventas por internet...")
def load_internet() -> pd.DataFrame:
    df = query(INTERNET_SQL)
    df["order_date"] = pd.to_datetime(df.order_date)
    df["month"] = df.order_date.dt.to_period("M").dt.to_timestamp()
    return df


@st.cache_data(ttl=600, show_spinner="Cargando ventas por revendedores...")
def load_reseller() -> pd.DataFrame:
    df = query(RESELLER_SQL)
    df["order_date"] = pd.to_datetime(df.order_date)
    df["month"] = df.order_date.dt.to_period("M").dt.to_timestamp()
    return df


# ----------------------------------------------------------------------------- utilidades
def money(v: float) -> str:
    v = float(v or 0)
    if abs(v) >= 1e6:
        return f"${v / 1e6:,.1f}M"
    if abs(v) >= 1e3:
        return f"${v / 1e3:,.1f}k"
    return f"${v:,.0f}"


def number(v: float) -> str:
    return f"{int(v or 0):,}".replace(",", ".")


def style(fig: go.Figure, height: int = 360, legend: bool = True) -> go.Figure:
    """Cromo recesivo: superficie clara, rejilla hairline, tipografía del sistema, leyenda arriba."""
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=36, b=8), paper_bgcolor=SURFACE, plot_bgcolor=SURFACE,
        font=dict(family='system-ui, -apple-system, "Segoe UI", sans-serif', color=INK, size=12),
        hovermode="x unified" if legend else "closest", hoverlabel=dict(bgcolor=SURFACE, font_color=INK),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title=None) if legend else None,
        showlegend=legend, bargap=0.3, bargroupgap=0.08, title=None,
    )
    fig.update_xaxes(showgrid=False, linecolor=AXIS, tickfont=dict(color=MUTED), title_font=dict(color=INK2), zeroline=False)
    fig.update_yaxes(gridcolor=GRID, gridwidth=1, linecolor=SURFACE, tickfont=dict(color=MUTED), title_font=dict(color=INK2),
                     zeroline=True, zerolinecolor=AXIS, zerolinewidth=1)
    fig.update_traces(selector=dict(type="bar"), marker_line_color=SURFACE, marker_line_width=1)
    fig.update_traces(selector=dict(type="scatter"), line=dict(width=2))
    return fig


def show(fig: go.Figure, data: pd.DataFrame, key: str, caption: str | None = None):
    """Gráfico + vista de tabla (equivalente accesible) + descarga CSV."""
    st.plotly_chart(fig, key=key)
    if caption:
        st.caption(caption)
    with st.expander("Ver datos de este gráfico"):
        st.dataframe(data, hide_index=True)
        st.download_button("Descargar CSV", data.to_csv(index=False).encode("utf-8"), f"{key}.csv", "text/csv", key=f"dl_{key}")


# ----------------------------------------------------------------------------- constructores de gráficos (puros)
def fig_monthly(df: pd.DataFrame, color: str, name: str) -> tuple[go.Figure, pd.DataFrame]:
    m = df.groupby("month", as_index=False).agg(ventas=("sales_amount", "sum"), pedidos=("sales_order_number", "nunique"))
    fig = go.Figure(go.Scatter(x=m.month, y=m.ventas, mode="lines", name=name, line=dict(color=color, width=2),
                               hovertemplate="%{x|%b %Y}<br>Ventas: $%{y:,.0f}<extra></extra>"))
    fig.update_yaxes(title="Ventas (USD)", tickprefix="$", tickformat="~s")
    return style(fig, legend=False), m


def fig_monthly_channels(a: pd.DataFrame, b: pd.DataFrame) -> tuple[go.Figure, pd.DataFrame]:
    ma = a.groupby("month", as_index=False).sales_amount.sum().assign(canal="Internet")
    mb = b.groupby("month", as_index=False).sales_amount.sum().assign(canal="Revendedores")
    m = pd.concat([ma, mb])
    fig = px.line(m, x="month", y="sales_amount", color="canal", color_discrete_map=COLOR_CHANNEL)
    fig.update_traces(hovertemplate="%{y:$,.0f}")
    fig.update_yaxes(title="Ventas (USD)", tickprefix="$", tickformat="~s")
    fig.update_xaxes(title=None)
    return style(fig), m.pivot(index="month", columns="canal", values="sales_amount").reset_index()


def fig_bar(df: pd.DataFrame, dim: str, color: str | dict, title_axis: str, top: int | None = None,
            measure: str = "sales_amount", horizontal: bool = True, order: list | None = None) -> tuple[go.Figure, pd.DataFrame]:
    g = df.groupby(dim, as_index=False).agg(ventas=(measure, "sum"), pedidos=("sales_order_number", "nunique"),
                                            unidades=("order_quantity", "sum"))
    if order:
        g[dim] = pd.Categorical(g[dim], order, ordered=True)
        g = g.sort_values(dim)
    else:
        g = g.sort_values("ventas", ascending=False)
    if top:
        g = g.head(top)
    if horizontal:
        g = g.iloc[::-1]
        fig = go.Figure(go.Bar(x=g.ventas, y=g[dim].astype(str), orientation="h",
                               marker_color=[color[v] for v in g[dim]] if isinstance(color, dict) else color,
                               hovertemplate="%{y}<br>Ventas: $%{x:,.0f}<extra></extra>"))
        fig.update_xaxes(title="Ventas (USD)", tickprefix="$", tickformat="~s", showgrid=True, gridcolor=GRID)
        fig.update_yaxes(title=None, showgrid=False)
        h = max(260, 28 * len(g) + 80)
    else:
        fig = go.Figure(go.Bar(x=g[dim].astype(str), y=g.ventas,
                               marker_color=[color[v] for v in g[dim]] if isinstance(color, dict) else color,
                               hovertemplate="%{x}<br>Ventas: $%{y:,.0f}<extra></extra>"))
        fig.update_yaxes(title="Ventas (USD)", tickprefix="$", tickformat="~s")
        fig.update_xaxes(title=title_axis)
        h = 340
    return style(fig, height=h, legend=False), g.iloc[::-1] if horizontal else g


def fig_heatmap(df: pd.DataFrame) -> tuple[go.Figure, pd.DataFrame]:
    g = df.groupby(["calendar_year", "month_number"]).sales_amount.sum().unstack("month_number").reindex(columns=range(1, 13))
    g.columns = MONTHS
    fig = go.Figure(go.Heatmap(z=g.values, x=g.columns, y=g.index.astype(str), colorscale=BLUE_RAMP, xgap=2, ygap=2,
                               hovertemplate="%{y} %{x}<br>Ventas: $%{z:,.0f}<extra></extra>",
                               colorbar=dict(title="USD", tickprefix="$", tickformat="~s", thickness=10)))
    fig.update_yaxes(autorange="reversed", showgrid=False, title="Año")
    fig.update_xaxes(title=None)
    return style(fig, height=80 + 42 * len(g), legend=False), g.reset_index()


def fig_map(df: pd.DataFrame) -> tuple[go.Figure, pd.DataFrame]:
    g = df.groupby(["country_region_code", "country"], as_index=False).agg(ventas=("sales_amount", "sum"), pedidos=("sales_order_number", "nunique"))
    g["iso3"] = g.country_region_code.map(ISO3)
    fig = go.Figure(go.Choropleth(locations=g.iso3, z=g.ventas, text=g.country, colorscale=BLUE_RAMP,
                                  marker_line_color=SURFACE, marker_line_width=1,
                                  hovertemplate="%{text}<br>Ventas: $%{z:,.0f}<extra></extra>",
                                  colorbar=dict(title="USD", tickprefix="$", tickformat="~s", thickness=10)))
    fig.update_geos(showframe=False, showcoastlines=False, bgcolor=SURFACE, landcolor="#f0efec", showcountries=True, countrycolor=GRID,
                    projection_type="natural earth")
    return style(fig, height=380, legend=False), g.drop(columns="iso3")


def fig_stacked_channel(a: pd.DataFrame, b: pd.DataFrame, dim: str, title_axis: str) -> tuple[go.Figure, pd.DataFrame]:
    g = pd.concat([a.groupby(dim, as_index=False).sales_amount.sum().assign(canal="Internet"),
                   b.groupby(dim, as_index=False).sales_amount.sum().assign(canal="Revendedores")])
    order = g.groupby(dim).sales_amount.sum().sort_values(ascending=False).index.tolist()
    fig = px.bar(g, x=dim, y="sales_amount", color="canal", color_discrete_map=COLOR_CHANNEL, barmode="group",
                 category_orders={dim: order})
    fig.update_traces(hovertemplate="%{y:$,.0f}")
    fig.update_yaxes(title="Ventas (USD)", tickprefix="$", tickformat="~s")
    fig.update_xaxes(title=title_axis)
    return style(fig), g.pivot(index=dim, columns="canal", values="sales_amount").reset_index()


def fig_margin(df: pd.DataFrame, dim: str, color: str | dict) -> tuple[go.Figure, pd.DataFrame]:
    g = df.groupby(dim, as_index=False).agg(ventas=("sales_amount", "sum"), costo=("total_product_cost", "sum"), margen=("gross_margin", "sum"))
    g["margen_pct"] = (g.margen / g.ventas * 100).round(1)
    g = g.sort_values("margen_pct", ascending=True)
    fig = go.Figure(go.Bar(x=g.margen_pct, y=g[dim].astype(str), orientation="h",
                           marker_color=[color[v] for v in g[dim]] if isinstance(color, dict) else color,
                           hovertemplate="%{y}<br>Margen bruto: %{x:.1f} %<extra></extra>"))
    fig.update_xaxes(title="Margen bruto (%)", ticksuffix=" %", showgrid=True, gridcolor=GRID)
    fig.update_yaxes(title=None, showgrid=False)
    return style(fig, height=max(240, 28 * len(g) + 80), legend=False), g.iloc[::-1]


def fig_yearly_channels(a: pd.DataFrame, b: pd.DataFrame) -> tuple[go.Figure, pd.DataFrame]:
    g = pd.concat([a.groupby("calendar_year", as_index=False).sales_amount.sum().assign(canal="Internet"),
                   b.groupby("calendar_year", as_index=False).sales_amount.sum().assign(canal="Revendedores")])
    fig = px.bar(g, x="calendar_year", y="sales_amount", color="canal", color_discrete_map=COLOR_CHANNEL, barmode="group")
    fig.update_traces(hovertemplate="%{y:$,.0f}")
    fig.update_yaxes(title="Ventas (USD)", tickprefix="$", tickformat="~s")
    fig.update_xaxes(title="Año", type="category")
    return style(fig), g.pivot(index="calendar_year", columns="canal", values="sales_amount").reset_index()


# ----------------------------------------------------------------------------- componentes de interfaz
def kpis(df: pd.DataFrame, extra: dict | None = None):
    ventas, pedidos, unidades = df.sales_amount.sum(), df.sales_order_number.nunique(), df.order_quantity.sum()
    margen = df.gross_margin.sum() / ventas * 100 if ventas else 0
    cols = st.columns(5)
    cols[0].metric("Ventas", money(ventas))
    cols[1].metric("Pedidos", number(pedidos))
    cols[2].metric("Unidades", number(unidades))
    cols[3].metric("Ticket promedio", money(ventas / pedidos) if pedidos else "$0")
    cols[4].metric("Margen bruto", f"{margen:.1f} %")
    if extra:
        cols = st.columns(5)
        for i, (k, v) in enumerate(extra.items()):
            cols[i].metric(k, v)


def filter_row(df: pd.DataFrame, key: str, extra_dims: list[tuple[str, str]] | None = None) -> pd.DataFrame:
    """Una sola fila de filtros que gobierna todos los gráficos de la vista."""
    dims = [("calendar_year", "Año"), ("territory_group", "Región"), ("country", "País"), ("category_name", "Categoría")] + (extra_dims or [])
    cols = st.columns(len(dims))
    out = df
    for (col, label), c in zip(dims, cols):
        options = sorted(df[col].dropna().unique().tolist())
        chosen = c.multiselect(label, options, default=[], key=f"{key}_{col}", placeholder="Todos")
        if chosen:
            out = out[out[col].isin(chosen)]
    return out


def page_summary(inet: pd.DataFrame, res: pd.DataFrame):
    st.subheader("Resumen ejecutivo de ventas")
    st.caption("Ambos canales combinados. Datamarts construidos por el ETL a partir de AdventureWorks2025 (OLTP).")
    both = pd.concat([inet.assign(canal="Internet"), res.assign(canal="Revendedores")])
    both = filter_row(both, "sum")
    a, b = both[both.canal == "Internet"], both[both.canal == "Revendedores"]
    kpis(both, {"Internet": money(a.sales_amount.sum()), "Revendedores": money(b.sales_amount.sum())})
    c1, c2 = st.columns([3, 2])
    with c1:
        st.markdown("**Ventas mensuales por canal**")
        f, d = fig_monthly_channels(a, b); show(f, d, "sum_monthly")
    with c2:
        st.markdown("**Ventas por año y canal**")
        f, d = fig_yearly_channels(a, b); show(f, d, "sum_yearly")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Ventas por categoría de producto y canal**")
        f, d = fig_stacked_channel(a, b, "category_name", "Categoría"); show(f, d, "sum_category")
    with c2:
        st.markdown("**Ventas por región y canal**")
        f, d = fig_stacked_channel(a, b, "territory_group", "Región"); show(f, d, "sum_group")
    st.markdown("**Ventas por país (ambos canales)**")
    f, d = fig_map(both); show(f, d, "sum_map")


def page_internet(inet: pd.DataFrame, reasons: pd.DataFrame):
    st.subheader("Datamart Ventas por Internet")
    st.caption("Grano: una fila por línea de pedido en línea de un cliente individual. Color del canal: azul.")
    df = filter_row(inet, "inet", [("yearly_income", "Ingreso anual"), ("occupation", "Ocupación")])
    kpis(df, {"Clientes": number(df.customer_key.nunique())})
    blue = COLOR_CHANNEL["Internet"]
    c1, c2 = st.columns([3, 2])
    with c1:
        st.markdown("**Ventas mensuales**")
        f, d = fig_monthly(df, blue, "Internet"); show(f, d, "inet_monthly")
    with c2:
        st.markdown("**Estacionalidad: ventas por año y mes**")
        f, d = fig_heatmap(df); show(f, d, "inet_heat")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("**Ventas por categoría**")
        f, d = fig_bar(df, "category_name", COLOR_CATEGORY, "Categoría"); show(f, d, "inet_cat")
    with c2:
        st.markdown("**Ventas por subcategoría (top 10)**")
        f, d = fig_bar(df, "subcategory_name", blue, "Subcategoría", top=10); show(f, d, "inet_subcat")
    with c3:
        st.markdown("**Productos más vendidos (top 10)**")
        f, d = fig_bar(df, "product_name", blue, "Producto", top=10); show(f, d, "inet_prod")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Ventas por país**")
        f, d = fig_map(df); show(f, d, "inet_map")
    with c2:
        st.markdown("**Ventas por territorio**")
        f, d = fig_bar(df, "territory_name", COLOR_GROUP if False else blue, "Territorio"); show(f, d, "inet_terr")
    st.markdown("#### Perfil del cliente")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("**Ventas por rango de ingreso anual**")
        f, d = fig_bar(df, "yearly_income", dict(zip(INCOME_ORDER, ORDINAL_RAMP)), "Ingreso", order=INCOME_ORDER, horizontal=False)
        show(f, d, "inet_income", "Escala ordinal: más oscuro = mayor ingreso.")
    with c2:
        st.markdown("**Ventas por ocupación**")
        f, d = fig_bar(df, "occupation", blue, "Ocupación"); show(f, d, "inet_occ")
    with c3:
        st.markdown("**Ventas por nivel educativo**")
        f, d = fig_bar(df, "education", blue, "Educación"); show(f, d, "inet_edu")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("**Ventas por número de hijos**")
        f, d = fig_bar(df.assign(total_children=df.total_children.astype("Int64").astype(str)), "total_children", blue, "Hijos",
                       horizontal=False, order=[str(i) for i in range(0, 6)]); show(f, d, "inet_children")
    with c2:
        st.markdown("**Ventas por distancia al trabajo**")
        f, d = fig_bar(df, "commute_distance", blue, "Distancia", horizontal=False,
                       order=["0-1 Miles", "1-2 Miles", "2-5 Miles", "5-10 Miles", "10+ Miles"]); show(f, d, "inet_commute")
    with c3:
        st.markdown("**Motivos de compra declarados**")
        r = reasons[reasons.sales_order_number.isin(df.sales_order_number.unique())]
        g = r.groupby(["sales_reason_name", "reason_type"], as_index=False).size().rename(columns={"size": "pedidos"}).sort_values("pedidos")
        fig = go.Figure(go.Bar(x=g.pedidos, y=g.sales_reason_name, orientation="h", marker_color=blue,
                               hovertemplate="%{y}<br>Pedidos: %{x:,}<extra></extra>"))
        fig.update_xaxes(title="Pedidos", showgrid=True, gridcolor=GRID); fig.update_yaxes(title=None)
        show(style(fig, height=max(240, 28 * len(g) + 80), legend=False), g.iloc[::-1], "inet_reasons")
    st.markdown("#### Detalle de líneas de pedido")
    st.dataframe(df.sort_values("order_date", ascending=False).head(1000)[
        ["sales_order_number", "sales_order_line_number", "order_date", "customer", "customer_country", "product_name",
         "category_name", "order_quantity", "unit_price", "discount_amount", "sales_amount", "gross_margin", "currency_code"]],
        hide_index=True)
    st.caption(f"Se muestran hasta 1.000 de {len(df):,} líneas filtradas.")
    st.download_button("Descargar todas las líneas filtradas (CSV)", df.to_csv(index=False).encode("utf-8"), "internet_sales.csv", "text/csv")


def page_reseller(res: pd.DataFrame):
    st.subheader("Datamart Ventas por Revendedores")
    st.caption("Grano: una fila por línea de pedido tomado por un vendedor a una tienda revendedora. Color del canal: naranja.")
    df = filter_row(res, "res", [("business_type", "Tipo de revendedor"), ("sales_person", "Vendedor")])
    kpis(df, {"Revendedores": number(df.reseller_key.nunique()), "Descuento medio": f"{df.unit_price_discount_pct.mean() * 100:.2f} %"})
    orange = COLOR_CHANNEL["Revendedores"]
    c1, c2 = st.columns([3, 2])
    with c1:
        st.markdown("**Ventas mensuales**")
        f, d = fig_monthly(df, orange, "Revendedores"); show(f, d, "res_monthly")
    with c2:
        st.markdown("**Estacionalidad: ventas por año y mes**")
        f, d = fig_heatmap(df); show(f, d, "res_heat")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("**Ventas por tipo de revendedor**")
        f, d = fig_bar(df, "business_type", COLOR_BUSINESS, "Tipo"); show(f, d, "res_type")
    with c2:
        st.markdown("**Revendedores principales (top 15)**")
        f, d = fig_bar(df, "reseller_name", orange, "Revendedor", top=15); show(f, d, "res_top")
    with c3:
        st.markdown("**Ventas por vendedor**")
        f, d = fig_bar(df, "sales_person", orange, "Vendedor"); show(f, d, "res_sp")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("**Ventas por categoría**")
        f, d = fig_bar(df, "category_name", COLOR_CATEGORY, "Categoría"); show(f, d, "res_cat")
    with c2:
        st.markdown("**Ventas por subcategoría (top 10)**")
        f, d = fig_bar(df, "subcategory_name", orange, "Subcategoría", top=10); show(f, d, "res_subcat")
    with c3:
        st.markdown("**Margen bruto por categoría**")
        f, d = fig_margin(df, "category_name", COLOR_CATEGORY); show(f, d, "res_margin")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Ventas por país**")
        f, d = fig_map(df); show(f, d, "res_map")
    with c2:
        st.markdown("**Ventas por promoción aplicada**")
        f, d = fig_bar(df, "promotion_name", orange, "Promoción"); show(f, d, "res_promo")
    st.markdown("#### Detalle de líneas de pedido")
    st.dataframe(df.sort_values("order_date", ascending=False).head(1000)[
        ["sales_order_number", "sales_order_line_number", "order_date", "reseller_name", "business_type", "sales_person",
         "product_name", "category_name", "order_quantity", "unit_price", "unit_price_discount_pct", "sales_amount",
         "gross_margin", "currency_code"]], hide_index=True)
    st.caption(f"Se muestran hasta 1.000 de {len(df):,} líneas filtradas.")
    st.download_button("Descargar todas las líneas filtradas (CSV)", df.to_csv(index=False).encode("utf-8"), "reseller_sales.csv", "text/csv")


def page_compare(inet: pd.DataFrame, res: pd.DataFrame):
    st.subheader("Comparativo de canales")
    both = filter_row(pd.concat([inet.assign(canal="Internet"), res.assign(canal="Revendedores")]), "cmp")
    a, b = both[both.canal == "Internet"], both[both.canal == "Revendedores"]
    rows = []
    for name, d in (("Internet", a), ("Revendedores", b)):
        v = d.sales_amount.sum(); p = d.sales_order_number.nunique()
        rows.append({"Canal": name, "Ventas": v, "Pedidos": p, "Líneas": len(d), "Unidades": int(d.order_quantity.sum()),
                     "Ticket promedio": v / p if p else 0, "Líneas por pedido": len(d) / p if p else 0,
                     "Descuento medio (%)": d.unit_price_discount_pct.mean() * 100,
                     "Margen bruto (%)": d.gross_margin.sum() / v * 100 if v else 0})
    t = pd.DataFrame(rows).set_index("Canal")
    st.dataframe(t.style.format({"Ventas": "${:,.0f}", "Pedidos": "{:,}", "Líneas": "{:,}", "Unidades": "{:,}",
                                 "Ticket promedio": "${:,.0f}", "Líneas por pedido": "{:.2f}", "Descuento medio (%)": "{:.2f}",
                                 "Margen bruto (%)": "{:.1f}"}))
    c1, c2 = st.columns([3, 2])
    with c1:
        st.markdown("**Ventas mensuales por canal**")
        f, d = fig_monthly_channels(a, b); show(f, d, "cmp_monthly")
    with c2:
        st.markdown("**Ventas anuales por canal**")
        f, d = fig_yearly_channels(a, b); show(f, d, "cmp_yearly")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Categoría de producto por canal**")
        f, d = fig_stacked_channel(a, b, "category_name", "Categoría"); show(f, d, "cmp_cat")
    with c2:
        st.markdown("**Territorio por canal**")
        f, d = fig_stacked_channel(a, b, "territory_name", "Territorio"); show(f, d, "cmp_terr")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Margen bruto por categoría: Internet**")
        f, d = fig_margin(a, "category_name", COLOR_CATEGORY); show(f, d, "cmp_margin_a")
    with c2:
        st.markdown("**Margen bruto por categoría: Revendedores**")
        f, d = fig_margin(b, "category_name", COLOR_CATEGORY); show(f, d, "cmp_margin_b")


DIMS_EXPLORER = {
    "Año": "calendar_year", "Año fiscal": "fiscal_year", "Trimestre": "calendar_quarter", "Mes": "month",
    "Categoría": "category_name", "Subcategoría": "subcategory_name", "Producto": "product_name", "Modelo": "model_name",
    "Color": "color", "Línea de producto": "product_line", "Región": "territory_group", "País": "country",
    "Territorio": "territory_name", "Promoción": "promotion_name", "Tipo de promoción": "promotion_type", "Moneda": "currency_code",
}
DIMS_INTERNET = {"Cliente": "customer", "País del cliente": "customer_country", "Género": "gender", "Estado civil": "marital_status",
                 "Ingreso anual": "yearly_income", "Educación": "education", "Ocupación": "occupation", "Hijos": "total_children",
                 "Distancia al trabajo": "commute_distance", "Propietario de vivienda": "house_owner_flag"}
DIMS_RESELLER = {"Revendedor": "reseller_name", "Tipo de revendedor": "business_type", "País del revendedor": "reseller_country",
                 "Vendedor": "sales_person", "Territorio del vendedor": "sales_territory_name"}
MEASURES = {"Ventas": ("sales_amount", "sum"), "Unidades": ("order_quantity", "sum"), "Pedidos": ("sales_order_number", "nunique"),
            "Líneas": ("sales_order_number", "size"), "Descuento": ("discount_amount", "sum"), "Costo": ("total_product_cost", "sum"),
            "Margen bruto": ("gross_margin", "sum"), "Impuesto": ("tax_amount", "sum"), "Flete": ("freight", "sum"),
            "Precio unitario medio": ("unit_price", "mean")}


def page_explorer(inet: pd.DataFrame, res: pd.DataFrame):
    st.subheader("Explorador de reportes")
    st.caption("Construya reportes agregados eligiendo el datamart, las dimensiones y las medidas. Los resultados pueden descargarse en CSV.")
    which = st.radio("Datamart", ["Internet Sales", "Reseller Sales"], horizontal=True, key="exp_which")
    df = inet if which == "Internet Sales" else res
    dims = {**DIMS_EXPLORER, **(DIMS_INTERNET if which == "Internet Sales" else DIMS_RESELLER)}
    c1, c2, c3 = st.columns([2, 2, 1])
    chosen_dims = c1.multiselect("Dimensiones (agrupar por)", list(dims), default=["Año", "Categoría"], key="exp_dims")
    chosen_measures = c2.multiselect("Medidas", list(MEASURES), default=["Ventas", "Unidades", "Pedidos"], key="exp_meas")
    top = c3.number_input("Máximo de filas", 10, 5000, 200, step=10, key="exp_top")
    df = filter_row(df, "exp")
    if not chosen_dims or not chosen_measures:
        st.info("Seleccione al menos una dimensión y una medida.")
        return
    cols = [dims[d] for d in chosen_dims]
    agg = df.groupby(cols).agg(**{m: MEASURES[m] for m in chosen_measures}).reset_index()
    agg = agg.sort_values(chosen_measures[0], ascending=False).head(int(top))
    agg.columns = chosen_dims + chosen_measures
    st.dataframe(agg, hide_index=True)
    st.download_button("Descargar reporte (CSV)", agg.to_csv(index=False).encode("utf-8"), "reporte.csv", "text/csv", key="exp_dl")
    if len(chosen_dims) >= 1:
        first = chosen_dims[0]
        g = agg.groupby(first, as_index=False)[chosen_measures[0]].sum().sort_values(chosen_measures[0], ascending=False).head(25)
        color = COLOR_CHANNEL["Internet" if which == "Internet Sales" else "Revendedores"]
        fig = go.Figure(go.Bar(x=g[first].astype(str), y=g[chosen_measures[0]], marker_color=color,
                               hovertemplate="%{x}<br>" + chosen_measures[0] + ": %{y:,.2f}<extra></extra>"))
        fig.update_xaxes(title=first, type="category"); fig.update_yaxes(title=chosen_measures[0], tickformat="~s")
        st.plotly_chart(style(fig, legend=False), key="exp_chart")

    st.markdown("#### Consulta SQL (solo lectura)")
    st.caption("Ejecute consultas SELECT directamente sobre el datamart (esquema estrella en PostgreSQL).")
    default_sql = ("SELECT d.calendar_year, p.category_name, SUM(f.sales_amount) AS ventas\n"
                   "FROM fact_internet_sales f\nJOIN dim_date d ON d.date_key = f.order_date_key\n"
                   "JOIN dim_product p ON p.product_key = f.product_key\n"
                   "GROUP BY 1, 2 ORDER BY 1, 3 DESC;")
    sql = st.text_area("SQL", default_sql, height=160, key="exp_sql")
    if st.button("Ejecutar consulta", key="exp_run"):
        q = sql.strip().rstrip(";")
        if not q.lower().startswith(("select", "with")):
            st.error("Solo se permiten consultas SELECT.")
        else:
            try:
                with get_engine().connect() as conn:
                    conn.execute(text("SET TRANSACTION READ ONLY"))
                    out = pd.read_sql(text(q), conn)
                st.dataframe(out, hide_index=True)
                st.download_button("Descargar resultado (CSV)", out.to_csv(index=False).encode("utf-8"), "consulta.csv", "text/csv", key="exp_sql_dl")
            except Exception as exc:  # noqa: BLE001
                st.error(f"Error en la consulta: {exc}")


def page_about():
    st.subheader("Acerca del datamart")
    st.markdown("""
Los datamarts **Internet Sales** y **Reseller Sales** se construyen con la herramienta ETL del proyecto
(`python -m etl.run_etl all`) a partir de la base operacional **AdventureWorks2025** (SQL Server) y se cargan en
PostgreSQL (`aw_datamart`) como un esquema estrella: dos tablas de hechos con grano de línea de pedido, nueve
dimensiones (fecha, producto, cliente, revendedor, empleado, territorio, promoción, moneda y motivo de venta)
y una tabla puente para los motivos de compra.
""")
    counts = query("""SELECT relname AS tabla, n_live_tup AS filas FROM pg_stat_user_tables ORDER BY relname""")
    runs = query("""SELECT run_id, step, object_name, rows_affected, started_at, finished_at, status
                    FROM etl_run_log ORDER BY log_id DESC LIMIT 40""")
    c1, c2 = st.columns([1, 2])
    with c1:
        st.markdown("**Tablas del datamart**")
        st.dataframe(counts, hide_index=True)
    with c2:
        st.markdown("**Bitácora de corridas del ETL (etl_run_log)**")
        st.dataframe(runs, hide_index=True)
    for name, cap in (("dm_00_bus_hechos_dimensiones.png", "Hechos y dimensiones del datamart"),
                      ("dm_01_estrella_fact_internet_sales.png", "Estrella Internet Sales"),
                      ("dm_02_estrella_fact_reseller_sales.png", "Estrella Reseller Sales")):
        p = ROOT / "diagrams" / name
        if p.exists():
            st.image(str(p), caption=cap)


# ----------------------------------------------------------------------------- aplicación
def main():
    st.set_page_config(page_title="Adventure Works · Datamarts de ventas", page_icon="📊", layout="wide")
    st.title("Adventure Works Cycles · Reportes de ventas")
    page = st.sidebar.radio("Módulo", ["Resumen ejecutivo", "Ventas por Internet", "Ventas por Revendedores",
                                       "Comparativo de canales", "Explorador y consultas", "Acerca del datamart"])
    st.sidebar.markdown("---")
    st.sidebar.caption(f"Fuente: PostgreSQL · {settings.pg_host}:{settings.pg_port}/{settings.pg_dm_db}")
    if st.sidebar.button("Refrescar datos"):
        st.cache_data.clear()
    inet, res = load_internet(), load_reseller()
    if page == "Resumen ejecutivo":
        page_summary(inet, res)
    elif page == "Ventas por Internet":
        page_internet(inet, query(REASONS_SQL))
    elif page == "Ventas por Revendedores":
        page_reseller(res)
    elif page == "Comparativo de canales":
        page_compare(inet, res)
    elif page == "Explorador y consultas":
        page_explorer(inet, res)
    else:
        page_about()


if __name__ == "__main__":
    main()

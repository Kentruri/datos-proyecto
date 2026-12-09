"""Prueba de humo del dashboard sin interfaz: carga los datos y construye todas las figuras.
    python dashboard/smoke_test.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dashboard import app  # noqa: E402

inet, res, reasons = app.load_internet(), app.load_reseller(), app.query(app.REASONS_SQL)
print(f"internet {len(inet):,} filas, reseller {len(res):,} filas, motivos {len(reasons):,} filas")
figs = {
    "monthly": app.fig_monthly(inet, app.SERIES[0], "Internet"), "monthly_channels": app.fig_monthly_channels(inet, res),
    "bar_cat": app.fig_bar(inet, "category_name", app.COLOR_CATEGORY, "Categoría"),
    "bar_top": app.fig_bar(res, "reseller_name", app.SERIES[1], "Revendedor", top=15),
    "bar_income": app.fig_bar(inet, "yearly_income", dict(zip(app.INCOME_ORDER, app.ORDINAL_RAMP)), "Ingreso", order=app.INCOME_ORDER, horizontal=False),
    "heat": app.fig_heatmap(res), "map": app.fig_map(inet), "stacked": app.fig_stacked_channel(inet, res, "category_name", "Categoría"),
    "margin": app.fig_margin(res, "category_name", app.COLOR_CATEGORY), "yearly": app.fig_yearly_channels(inet, res),
}
for name, (fig, data) in figs.items():
    assert len(fig.data) > 0 and len(data) > 0, name
    print(f"  {name:18s} trazas={len(fig.data)} filas_tabla={len(data)}")
print("OK: todas las figuras se construyen")

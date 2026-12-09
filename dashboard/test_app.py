"""Prueba de integración del dashboard con el harness headless de Streamlit (AppTest).
    python dashboard/test_app.py
Recorre las seis vistas, aplica un filtro y verifica que no se produzcan excepciones."""
import time

from streamlit.testing.v1 import AppTest

PAGES = ["Resumen ejecutivo", "Ventas por Internet", "Ventas por Revendedores", "Comparativo de canales",
         "Explorador y consultas", "Acerca del datamart"]

at = AppTest.from_file("app.py", default_timeout=300)
at.run()
assert not at.exception, at.exception
for page in PAGES:
    t = time.time()
    at.sidebar.radio[0].set_value(page).run()
    assert not at.exception, f"{page}: {at.exception}"
    n_charts = len([e for e in at.main if getattr(e, "type", "") == "plotly_chart"]) if hasattr(at, "main") else "?"
    print(f"  {page:26s} OK  ({time.time() - t:4.1f} s, métricas={len(at.metric)}, tablas={len(at.dataframe)}, errores={len(at.error)})")
    if page == "Ventas por Internet":      # aplicar un filtro de año y verificar que la vista se recalcula
        at.multiselect(key="inet_calendar_year").set_value([2024]).run()
        assert not at.exception, at.exception
        print(f"  {'  filtro año=2024':26s} OK  (métricas={len(at.metric)})")
    if page == "Explorador y consultas":   # ejecutar la consulta SQL de ejemplo
        at.button(key="exp_run").click().run()
        assert not at.exception, at.exception
        assert len(at.error) == 0, [e.value for e in at.error]
        print(f"  {'  consulta SQL':26s} OK  (tablas={len(at.dataframe)})")
print("OK: todas las vistas del dashboard funcionan")

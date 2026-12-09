"""Captura pantallas de cada vista del dashboard con Chromium headless (Playwright).
    (con el servidor corriendo: streamlit run dashboard/app.py)
    python dashboard/screenshots.py
"""
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parents[1] / "docs" / "img"
PAGES = [("Resumen ejecutivo", "dashboard_01_resumen"), ("Ventas por Internet", "dashboard_02_internet"),
         ("Ventas por Revendedores", "dashboard_03_revendedores"), ("Comparativo de canales", "dashboard_04_comparativo"),
         ("Explorador y consultas", "dashboard_05_explorador"), ("Acerca del datamart", "dashboard_06_acerca")]

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1440, "height": 2600}, device_scale_factor=1)
    page.goto("http://localhost:8501", wait_until="networkidle", timeout=120000)
    time.sleep(6)
    for label, stem in PAGES:
        page.get_by_text(label, exact=True).first.click()
        time.sleep(3)
        page.wait_for_selector(".js-plotly-plot, [data-testid='stDataFrame']", timeout=120000)
        time.sleep(6)
        page.screenshot(path=str(OUT / f"{stem}.png"), full_page=True)
        print("captura", stem)
    browser.close()

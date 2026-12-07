"""Leaflet rendering shared by the network explorer and route planner."""
import json
from pathlib import Path
import streamlit.components.v1 as components


def peta_leaflet(jaringan, selected="Semua lintas", focus=None, labels=False, basemap="Terang", route=None, height=500):
    payload = {"stations": jaringan["stasiun"], "lines": jaringan["lin"], "selected": selected,
               "focus": focus, "labels": labels, "basemap": basemap, "route": route}
    template = (Path(__file__).resolve().parent.parent / "app" / "leaflet.html").read_text()
    html = template.replace("__MAP_DATA__", json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c"))
    components.html(html, height=height, scrolling=False)

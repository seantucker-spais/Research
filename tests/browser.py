"""Responsive smoke tests for static site and sample map."""
import json
import pathlib
import threading
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright

root = pathlib.Path(__file__).resolve().parents[1]
docs = root / "docs"
catalog = json.loads((docs / "research.json").read_text())
fixture = json.loads((docs / "samples/dcge-nyc.geojson").read_text())
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(docs)))
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/"
try:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width, height in [(1440, 900), (390, 844), (320, 700)]:
            page = browser.new_page(viewport={"width": width, "height": height})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url)
            page.locator(".area").first.wait_for()
            assert page.locator(".area").count() == len(catalog["groups"])
            assert page.locator(".artifact").count() == len(catalog["artifacts"])
            assert page.locator(".paper").count() == len(catalog["publications"])
            assert page.locator(".event").count() == len(catalog["timeline"])
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.locator("#filter").select_option("Map")
            assert page.locator(".artifact").count() == sum(a["type"] == "Map" for a in catalog["artifacts"])
            page.locator("#search").fill("no match 9bfee8a4")
            assert page.locator(".artifact").count() == 0
            page.locator("#search").fill("NYC spatial reasoning")
            page.locator('.artifact a[href="map.html"]').click()
            page.locator(".map-feature").first.wait_for()
            assert page.locator(".map-feature").count() == len(fixture["features"])
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.locator(".map-feature").first.focus()
            page.keyboard.press("Enter")
            assert "Polygon" in page.locator("#selection").inner_text()
            page.locator("#zoom-in").click()
            assert page.locator("#map").get_attribute("viewBox") != "0 0 640 460"
            page.locator('input[data-layer=Point]').uncheck()
            assert page.locator(".map-feature[data-layer=Point]:visible").count() == 0
            page.locator("#reset").click()
            assert page.locator(".map-feature[data-layer=Point]:visible").count() == sum(f["geometry"]["type"] == "Point" for f in fixture["features"])
            assert not errors, errors
            print(f"PASS {width}x{height}: catalog, layout, filters/search, map, keyboard selection, zoom, layers and reset.")
            page.close()
        browser.close()
finally:
    server.shutdown()

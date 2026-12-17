import json
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "https://www.albionroads.com/"
KEY = "albion_roads_maps_v4"
OUT = Path(__file__).parent / "maps.json"


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(URL, wait_until="networkidle")
        page.wait_for_function(f"() => (JSON.parse(localStorage.getItem('{KEY}') || '[]')).length > 50", timeout=30000)
        raw = page.evaluate(f"() => localStorage.getItem('{KEY}')")
        browser.close()
    maps = [
        [m["name"], m["tier"], ",".join(f"{i['alt']}:{i.get('badge') or 1}" for i in m.get("icons", []))]
        for m in json.loads(raw)
        if m.get("status") != "rejected"
    ]
    OUT.write_text(json.dumps(maps, ensure_ascii=False), encoding="utf-8")
    print(f"{len(maps)} Avalons salvas em {OUT.name}")


if __name__ == "__main__":
    main()

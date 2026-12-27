from playwright.sync_api import sync_playwright
import subprocess, sys, time, json, os

server = subprocess.Popen(
    [sys.executable, "app.py"], env={**os.environ, "VERITAS_PORT": "18531"}
)
try:
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        page = b.new_page(viewport={"width": 1360, "height": 960})
        page.set_default_timeout(6000)
        page.goto("http://127.0.0.1:18531/#lab")
        page.wait_for_selector("#list button")
        assert page.locator("#list button").count() == 5
        page.locator("#list button").nth(2).click()
        page.get_by_text("Operation", exact=True).click()
        page.screenshot(path="screenshots/audit.png", full_page=True)
        page.set_input_files("#file", "data/visits.csv")
        page.get_by_text("0 claims reviewed", exact=True).wait_for()
        page.fill("#report", "Count rows is 26")
        page.click("#run")
        page.wait_for_selector(".VERIFIED")
        with page.expect_download() as ev:
            page.click("#save")
        assert json.loads(ev.value.path().read_text())["claims"][0]["actual"] == 26
        b.close()
finally:
    server.terminate()
    server.wait()

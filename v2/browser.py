"""Live smoke test, distinct from frozen evaluation."""

import json, subprocess, sys, os
from playwright.sync_api import sync_playwright

server = subprocess.Popen(
    [sys.executable, "app.py"], env={**os.environ, "VERITAS_PORT": "18479"}
)
try:
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        page = b.new_page()
        page.set_default_timeout(240000)
        page.goto("http://127.0.0.1:18479")
        page.wait_for_selector("#list button")
        assert page.locator("#mode").input_value() == "offline"
        assert page.locator("#list button").count() == 5
        page.select_option("#mode", "semantic")
        page.fill("#report", "The dataset contains 24 rows.")
        page.click("#run")
        page.get_by_text("Interpretation", exact=True).click()
        assert "original" in page.inner_text("#detail")
        with page.expect_download() as ev:
            page.click("#save")
        report = json.loads(ev.value.path().read_text())
        a = report["claims"][0]
        assert report["mode"] == "semantic" and "model_record" in a["semantic"]
        print("Live smoke:", a["verdict"], a["actual"], a["semantic"].get("canonical"))
        page.select_option("#mode", "offline")
        page.fill("#report", "Count rows is 24")
        page.click("#run")
        page.wait_for_function(
            "document.querySelector('#status').innerText=='1 claims reviewed'"
        )
        assert page.locator(".VERIFIED").count() == 1
        b.close()
finally:
    server.terminate()
    server.wait()

"""Exercise actual routes and live deterministic calculations on loopback."""

from playwright.sync_api import sync_playwright
import os, sys, subprocess, json, time
from pathlib import Path

base = "http://127.0.0.1:18522/"
out = Path(os.getenv("SHOTS", "screenshots"))
out.mkdir(exist_ok=True, parents=True)
server = subprocess.Popen(
    [sys.executable, "app.py"], env={**os.environ, "VERITAS_PORT": "18522"}
)
try:
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        for label, width, height in [("desktop", 1440, 960), ("mobile", 390, 844)]:
            page = b.new_page(
                viewport=dict(width=width, height=height), reduced_motion="reduce"
            )
            errors = []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.set_default_timeout(7000)

            def snap(name):
                page.evaluate("document.fonts.ready")
                page.wait_for_timeout(120)
                page.screenshot(
                    path=out / (label + "-" + name + ".png"), full_page=True
                )
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= innerWidth"
                ), name

            page.goto(base)
            page.get_by_text("SUM → 13,846", exact=True).wait_for()
            snap("overview")
            page.click('a[href="#investigation"]')
            page.click("#next")
            assert page.locator("#stage tbody tr").count() == 7
            page.click("#next")
            assert "7 rows" in page.inner_text("#stage")
            page.click("#next")
            assert "13,846" in page.inner_text("#stage")
            page.click("#next")
            page.click("#next")
            page.wait_for_selector("#explorer .compare")
            page.click("#explorer .compare button:last-child")
            page.click("#explorer .nodes button:nth-child(1)")
            assert page.locator("#explorer tbody tr").count() == 7
            snap("evidence")
            page.click('nav a[href="#lab"]')
            page.wait_for_selector("#list button")
            assert page.locator("#list button").count() == 5
            assert page.locator("#mode").input_value() == "offline"
            page.locator("#list button").nth(2).click()
            page.get_by_text("Operation", exact=True).first.click()
            snap("lab")
            for k in ["second", "rides", "sample"]:
                page.select_option("#sample", k)
                page.wait_for_selector("#list button")
            page.click("#help")
            page.click("dialog button")
            page.set_input_files("#file", "data/visits.csv")
            page.get_by_text("0 claims reviewed", exact=True).wait_for()
            page.fill("#report", "Count rows is 26\nMean units where region=East is 0")
            page.click("#run")
            page.wait_for_selector("#list .VERIFIED")
            page.locator("#list button").last.click()
            with page.expect_download() as ev:
                page.click("#save")
            a = json.loads(ev.value.path().read_text())
            assert a["claims"][0]["actual"] == 26 and len(a["claims"][1]["rows"]) == 13
            page.click("#expand")
            page.locator("#explorer").get_by_role(
                "button", name="Subset", exact=True
            ).click()
            assert "East" in page.inner_text(
                "#explorer .nodeDetail"
            ) or "east" in page.inner_text("#explorer .nodeDetail")
            for item in page.locator("#explorer .nodes button").all():
                item.click()
            page.click('nav a[href="#research"]')
            for i in range(9):
                if label == "mobile":
                    page.select_option("#mobileexp", str(i))
                else:
                    page.locator("#experiments button").nth(i).click()
                assert f"E00{i+1}" in page.inner_text("#context")
                assert page.locator(".barrow").count() >= 2
                if i != 6:
                    page.select_option("#metric", "coverage")
                    page.select_option("#metric", "accuracy")
                page.locator(".barrow").first.click()
                assert page.locator(".tip").first.is_visible()
                page.locator(".barrow").first.click()
            page.mouse.move(0, 0)
            snap("research")
            page.click('nav a[href="#overview"]')
            page.locator("h1").wait_for()
            assert not errors, errors
            page.close()
            print(label, "passed")
        b.close()
finally:
    server.terminate()
    server.wait()

"""Exercise motion controls, delayed startup, a failed download and a retry."""

import sys
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", args=["--enable-unsafe-swiftshader"])
    page = browser.new_page(viewport={"width": 1366, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    held = []
    page.route("**/runtime/pyodide.js", lambda route: held.append(route))
    page.goto(sys.argv[1])
    page.wait_for_selector(".optics.rendered")
    page.mouse.move(1100, 340)
    page.click("#motion")
    assert page.get_attribute("#motion", "aria-label").startswith("Play")
    page.click("#motion")
    page.click('a[href="#investigation"]')
    page.click("#auto")
    page.click("#next")
    page.click("#back")
    page.click('nav a[href="#lab"]')
    page.wait_for_selector("#runtime")
    page.fill("#report", "Count rows is 23")
    page.click("#run")
    assert held
    held.pop().abort()
    page.wait_for_selector("#retry")
    page.unroute("**/runtime/pyodide.js")
    page.click("#retry")
    page.fill("#report", "Count rows is 24")
    page.click("#run")
    page.wait_for_selector("#list .VERIFIED", timeout=90000)
    assert page.locator("#list button").count() == 1 and "23" not in page.inner_text(
        "#list"
    )
    assert not errors, errors
    print("Prism, investigation, startup editing, retry and latest input passed")
    browser.close()

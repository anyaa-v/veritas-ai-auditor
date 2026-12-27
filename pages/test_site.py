"""Exercise a static site directly, with all traffic blocked after the initial audit."""

from playwright.sync_api import sync_playwright
from pathlib import Path
import sys, json, os

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import engine

url = sys.argv[1]
out = Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
raw = "group,price,quantity\nAlpha,22,9\nBeta,31,5\nAlpha,17,2\nBeta,40,7\n"
report = "Sum price where group=Alpha is 39\nMean quantity is 7\nCount rows is 4\nShare group=Beta is 50%\nMedian price is 26.5\nCorrelation price quantity is 1"
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    for name, w, h in [("desktop", 1440, 960), ("mobile", 390, 844)]:
        ctx = b.new_context(
            viewport=dict(width=w, height=h),
            is_mobile=name == "mobile",
            has_touch=name == "mobile",
            reduced_motion="reduce",
        )
        page = ctx.new_page()
        page.set_default_timeout(180000)
        log = []
        errors = []
        page.on("request", lambda r: log.append((r.method, r.url)))
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "console",
            lambda m: print(m.text[:300], flush=True) if m.type == "error" else None,
        )
        page.on(
            "response",
            lambda r: print(r.status, r.url, flush=True) if r.status >= 400 else None,
        )

        def snap(part):
            page.evaluate("document.fonts.ready")
            page.screenshot(path=out / (name + "-" + part + ".png"), full_page=True)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")

        page.goto(url, wait_until="domcontentloaded")
        page.get_by_text("SUM → 13,846", exact=True).wait_for()
        snap("home")
        page.click('a[href="#investigation"]')
        page.click("#next")
        assert page.locator("#stage tbody tr").count() == 7
        page.click('nav a[href="#research"]')
        page.locator("#context h3").wait_for()
        for i in range(9):
            if name == "mobile":
                page.select_option("#mobileexp", str(i))
            else:
                page.locator("#experiments button").nth(i).click()
            assert "E00" + str(i + 1) in page.inner_text("#context")
        assert not any("/runtime/" in u for m, u in log)
        page.click('nav a[href="#lab"]')
        page.locator("#status:not(.busy):not(:empty)").wait_for()
        print(name, page.inner_text("#status"), errors, flush=True)
        assert page.locator("#list button").count() == 5
        assert page.locator("#mode").count() == 0
        assert page.locator("#motion").is_hidden()
        assert page.locator("#list .UNSUPPORTED").count() == 1
        for key, answer in [("second", "26"), ("rides", "13,846")]:
            page.select_option("#sample", key)
            page.wait_for_selector("#list .values")
            assert answer in page.inner_text("#list")
        page.on("requestfailed", lambda r: print("Blocked", r.url, flush=True))
        ctx.set_offline(True)
        page.set_input_files(
            "#file", dict(name="private.csv", mimeType="text/csv", buffer=raw.encode())
        )
        page.get_by_text("0 claims reviewed", exact=True).wait_for(timeout=8000)
        page.fill("#report", report)
        page.click("#run")
        page.wait_for_selector("#list .VERIFIED", timeout=8000)
        snap("lab")
        with page.expect_download() as ev:
            page.click("#save")
        obj = json.loads(ev.value.path().read_text())
        assert "Pyodide" in obj["execution"]
        assert [a["actual"] for a in obj["claims"][:5]] == [39, 5.75, 4, 50, 26.5]
        refs = engine.audit(engine.read(raw), report)
        assert len(obj["claims"]) == len(refs)
        for a, r in zip(obj["claims"], refs):
            for key in [
                "source",
                "rows",
                "verdict",
                "operation",
                "filters",
                "expected",
                "variables",
            ]:
                assert a[key] == r[key], (key, a, r)
            assert abs(a["actual"] - r["actual"]) < 1e-10
        page.click("#expand")
        page.locator("#explorer").get_by_role(
            "button", name="Subset", exact=True
        ).click()
        assert "alpha" in page.inner_text("#explorer").lower()
        page.click('nav a[href="#lab"]')
        page.set_input_files(
            "#file",
            dict(
                name="energy.csv",
                mimeType="text/csv",
                buffer=b"zone,kwh\nEast,6\nWest,18\nEast,15\n",
            ),
        )
        page.get_by_text("0 claims reviewed", exact=True).wait_for(timeout=8000)
        page.click("#builder summary")
        page.select_option("#op", "Sum")
        page.select_option("#column", "kwh")
        page.select_option("#filter", "zone")
        page.fill("#condition", "East")
        page.fill("#expected", "20")
        page.click("#construct button")
        assert page.input_value("#report") == "Sum kwh where zone=East is 20"
        page.fill(
            "#report",
            page.input_value("#report") + "\nMean kwh is 13\nZone causes usage.",
        )
        page.click("#run")
        page.wait_for_selector("#list .CONTRADICTED", timeout=8000)
        with page.expect_download() as ev:
            page.click("#save")
        rows = json.loads(ev.value.path().read_text())["claims"]
        assert [(r["verdict"], r["actual"], r["delta"]) for r in rows] == [
            ("CONTRADICTED", 21, 1),
            ("VERIFIED", 13, 0),
            ("UNSUPPORTED", None, None),
        ]
        page.fill("#report", "Count rows is 3")
        assert page.is_disabled("#save") and not page.locator("#list button").count()
        assert not errors and all(m == "GET" and "/audit" not in u for m, u in log), (
            errors,
            log,
        )
        print(name, "offline upload and export matched native V1", flush=True)
        ctx.close()
    b.close()

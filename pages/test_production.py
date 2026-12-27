"""Independent checks for a served Pages build. Only invented data enters the tab."""

from playwright.sync_api import sync_playwright
import sys, json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import engine

with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome", args=["--enable-unsafe-swiftshader"])
    page = b.new_page(viewport={"width": 1440, "height": 900})
    page.set_default_timeout(90000)
    page.add_init_script(
        """const proto=WebGL2RenderingContext.prototype,draw=proto.drawArrays;window.frames3d=[];
 proto.drawArrays=function(kind,start,n){draw.call(this,kind,start,n);if(n===24&&kind===this.TRIANGLES){
 const p=this.getParameter(this.CURRENT_PROGRAM);frames3d.push([this.getUniform(p,this.getUniformLocation(p,'travel')),this.getError()])}}"""
    )
    requests = []
    page.on("request", lambda r: requests.append((r.method, r.url)))

    def until(expr):
        for _ in range(120):
            if page.evaluate(expr):
                return
            page.wait_for_timeout(100)
        raise AssertionError(expr)

    page.goto(sys.argv[1])
    until("frames3d.length>3")
    a = page.locator("#glass").screenshot()
    page.mouse.move(1190, 400)
    page.evaluate("scrollBy(0,425)")
    until("frames3d.at(-1)[0]>.35")
    assert a != page.locator("#glass").screenshot()
    assert page.evaluate("frames3d.every(f=>f[1]===0)")
    print(
        "Mesh frames and scroll",
        page.evaluate("[frames3d.length,frames3d.at(-1)]"),
        flush=True,
    )
    page.click(".actions .primary")
    page.wait_for_selector("#list button")
    page.context.set_offline(True)

    def upload(raw):
        page.set_input_files(
            "#file", dict(name="audit.csv", mimeType="text/csv", buffer=raw)
        )

    for bad in [
        b"",
        b"a,b\n1\n",
        b"x,X\n1,2",
        b"bad\n\xff",
        b"x" * 1500001,
        b'x\n"unclosed',
    ]:
        upload(bad)
        page.wait_for_selector("#retry")
    raw = b'zone,period,cost,tag\nNorth,1,2,"a,b"\nSouth,1,6,c\nNorth,2,8,d\nSouth,2,12,e\nNorth,2,,f\n'
    V, C, S, U = engine.V, engine.C, engine.S, engine.U

    def audit(raw, cases):
        upload(raw)
        page.get_by_text("0 claims reviewed", exact=True).wait_for()
        report = "\n".join(cases)
        page.fill("#report", report)
        page.click("#run")
        page.wait_for_selector("#list button")
        with page.expect_download() as ev:
            page.click("#save")
        obj = json.loads(ev.value.path().read_text())
        refs = engine.audit(engine.read(raw.decode()), report)
        assert len(obj["claims"]) == len(cases) == len(refs)
        for claim, (value, label), a, r in zip(
            cases, cases.values(), obj["claims"], refs
        ):
            assert (a["actual"], a["verdict"]) == (value, label), (claim, a)
            for k in [
                "verdict",
                "actual",
                "delta",
                "dependencies",
                "source",
                "variables",
                "filters",
                "rows",
                "operation",
                "category",
            ]:
                assert a[k] == r[k], (claim, k)
        return obj

    result = audit(
        raw,
        {
            "Count rows is 5": (5, V),
            "Count cost is 4": (4, V),
            "Missing cost is 1": (1, V),
            "Sum cost is 28": (28, V),
            "Sum cost is 29": (28, C),
            "Mean cost is 7": (7, V),
            "Median cost is 7": (7, V),
            "Top cost by zone is South": ("South", V),
            "Change cost by period is 150%": (150, V),
            "Share zone=North is 60% | denominator: 4": (60, C),
            "Sum cost where zone=North is 10": (10, V),
            "Mean tag is 2": (None, U),
            "Weather causes costs": (None, S),
            "It was normal": (None, U),
        },
    )
    assert result["claims"][4]["dependencies"] == [result["claims"][3]["id"]]
    assert result["profile"]["preview"][0][-1] == "a,b"
    audit(
        raw.replace(b",12,", b",22,"),
        {"Sum cost is 28": (38, C), "Mean cost where zone=South is 14": (14, V)},
    )
    assert all(m == "GET" and u.startswith(sys.argv[1]) for m, u in requests), requests
    print(
        "Six invalid inputs recovered. All 16 independent checks and native comparisons passed offline."
    )
    b.close()

"""Build a self-contained GitHub Pages artifact from an explicit allowlist."""

import json, shutil, sys
from pathlib import Path
from runtime import runtime
from check_metrics import check

check()

root = Path(__file__).resolve().parents[1]
dest = Path(sys.argv[1]).resolve()
cache = Path(sys.argv[2]).resolve()
if dest == root or root in dest.parents or dest in root.parents:
    raise SystemExit("Use a separate output folder.")
dest.mkdir(exist_ok=True, parents=True)
runtime(cache, dest / "runtime")
for name in [
    "engine.py",
    "LICENSE",
    "pages/NOTICE.txt",
    "pages/PYODIDE-LICENSE",
    "pages/worker.js",
    "pages/browser.js",
    "web/ui.js",
    "web/prism.js",
    "web/manrope.ttf",
    "web/news.ttf",
    "web/mark.svg",
    "web/prism.png",
    "web/manrope-license.txt",
    "web/newsreader-license.txt",
]:
    shutil.copyfile(root / name, dest / Path(name).name)
for key, src in {
    "metrics.json": "results/metrics.json",
    "expanded.json": "expansion/runs/metrics.json",
    "semantic-results.json": "v2/runs/metrics.json",
    "rides.csv": "v2/fixtures/rides1.csv",
    "sample.csv": "data/orders.csv",
    "second.csv": "data/visits.csv",
}.items():
    shutil.copyfile(root / src, dest / key)
with (root / "v2/runs/E009.jsonl").open() as stream:
    case = next(r for r in map(json.loads, stream) if r["id"] == "n01")
(dest / "case.json").write_text(json.dumps(case))
(dest / "health.json").write_text(json.dumps({"semantic": False, "browser": True}))
(dest / ".nojekyll").touch()
html = (
    (root / "index.html")
    .read_text()
    .replace('href="/', 'href="./')
    .replace('src="/', 'src="./')
)
html = html.replace(
    '<script defer src="./ui.js"',
    '<script defer src="./browser.js"></script>\n    <script defer src="./ui.js"',
)
html = (
    html.replace('<html lang="en">', '<html lang="en" data-runtime="browser">')
    .replace("Live verification", "Live verification · In your browser")
    .replace("V1 · Deterministic", "V1 · Live Python in browser")
)
html = (
    html[: html.index('<div id="localMode"')]
    + html[html.index('<p class="note" id="hint"') :]
)
html = html.replace(
    "<head>",
    """<head>
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; worker-src 'self'; connect-src 'self'; base-uri 'none'; object-src 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">""",
)
assert "browser.js" in html and 'data-runtime="browser"' in html
(dest / "index.html").write_text(html)
(dest / "style.css").write_text(
    (root / "web/style.css").read_text().replace("url(/", "url(./")
)

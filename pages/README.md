# GitHub Pages deployment

[Open VERITAS](https://anyaa-v.github.io/veritas-ai-auditor/) · [Live Audit Lab](https://anyaa-v.github.io/veritas-ai-auditor/#lab) · [Archived research](https://anyaa-v.github.io/veritas-ai-auditor/#research)

The public site is served from the root of the separate gh-pages branch over HTTPS. There is no application server, paid hosting, account requirement or model API. The main branch retains the local Python app. The published build copies engine.py unchanged. The investigation is an explicitly labeled replay of E009 N01. Charts use the original E001–E009 files. Selecting a dataset in the lab executes a fresh calculation.

## Browser runtime

The first visit to Audit Lab downloads roughly 22 MiB of runtime assets before browser caching and HTTP compression. The [Pyodide worker](https://pyodide.org/en/0.27.7/usage/webworker.html) runs Python 3.12, NumPy 2.0.2 and pandas 2.2.3. The native research environment used pandas 2.3.3. No experiment was rerun to replace an archived result. Package differences may affect type inference or edge cases. Use the original environment to reproduce the published research.

All runtime assets come from this Pages site. The worker receives upload contents and report text through postMessage. Neither is posted to GitHub or an API. Browser memory and local JSON exports contain user data. GitHub receives ordinary static file requests. After the runtime starts, uploads, calculations and export work without network access in that tab. Reloading, selecting an uncached example or opening the site for the first time may require a connection. Startup allows four minutes. Each calculation has a 30-second timeout. Retry restarts a failed worker. You can edit claims while Python loads. Changing inputs invalidates previous results. A WebAssembly-capable browser is required. The website keeps the interactive archive accessible without loading Python.

Public limits are 1.5 MB for the serialized input, 50,000 data rows, 100 columns, 500,000 cells including headers, 4,096 characters per field and 5,000 report characters. The worker also bounds report segments and the product of segment and row counts. V2 remains [a local opt-in with Ollama](../v2/README.md). The static build does not connect to a visitor's localhost.

## Rebuild

From the project root use Python 3 and curl. Use a separate, clean gh-pages checkout and a cache outside the source tree. The builder checks the npm tarball SHA-256 and the five wheel hashes from the pinned distribution. Rebuilds do not delete stale files. Review the output branch before pushing.

```sh
git clone --single-branch --branch gh-pages https://github.com/anyaa-v/veritas-ai-auditor.git ../veritas-static
python3 pages/build.py ../veritas-static ../veritas-cache
python3 -m http.server 8080 --bind 127.0.0.1 --directory ../veritas-static
```

In another shell, with the project requirements, Playwright 1.49.1 and Chrome installed, run

```sh
python3 pages/test_startup.py http://127.0.0.1:8080/
python3 pages/test_site.py http://127.0.0.1:8080/ ../veritas-check
git -C ../veritas-static status --short
```

Commit only the reviewed generated files on gh-pages and push that branch. Updating main alone does not republish the site. The GitHub Pages setting is Deploy from a branch, gh-pages, root. Verify the live site after the Pages build completes.

```sh
python3 pages/test_site.py https://anyaa-v.github.io/veritas-ai-auditor/ ../veritas-live-check
```

The build checks 149 plotted values and E007 counts against the archived case records. Run `python3 pages/check_metrics.py` to repeat this check independently. The startup test uses software WebGL, interrupts the Python download and verifies recovery with revised input. Small screens and reduced-motion browsers use a static prism.

The site test uses desktop Chrome and mobile emulation, navigates the archive and all nine result panels, starts a sample audit, then disables network access before uploading a fresh CSV. It compares six exported results against native V1, including the input hash, filters, selected rows, verdicts and numeric results. It also checks independently calculated values on two CSVs, including a filtered sum built through the guided form. These checks leave all experiments unchanged. See NOTICE.txt for attribution.

## Production regression checks

Run `python3 pages/test_production.py https://anyaa-v.github.io/veritas-ai-auditor/` with Playwright and Chrome. The test observes the projected mesh draw calls, checks the camera uniform after scrolling and compares rendered frames. It disconnects the browser before uploading six invalid files and two versions of a small table. It checks 16 manually specified results against JSON exports, then compares the trace with the native engine. The companion site test covers two other datasets and emulated mobile layouts.

The WebGL2 renderer combines a perspective mesh with glass ray tracing. The scene follows the scroll position and the E009 stages. Reduced motion, small screens, data saving or a missing WebGL context retain the static image. Slow frames lower the resolution and particle count. Audit execution has no graphics dependency.

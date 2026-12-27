# Serving VERITAS

**[The live site](https://anyaa-v.github.io/veritas-ai-auditor/) runs on GitHub Pages.** See the [static release guide](pages/README.md). The server configuration below is an unused alternative and is not required by the public application.

## Local use

Run `python3 app.py` from the repository after installing requirements.txt. The loopback server uses port 18473 unless VERITAS_PORT is set. The default V1 mode needs no account, inference server or network after installation. Local V2 needs Ollama with qwen3:8b. The demo server is for one local user. A slow semantic request may block subsequent requests until inference finishes.

## Railway preparation

The [Dockerfile](Dockerfile) is the public entry point. It includes the static UI, the existing deterministic engine, demo tables and selected read-only evidence files. It excludes the semantic compiler, training data, full retail workbook and developer environment. PORT or VERITAS_PUBLIC=1 forces public behavior. Public POST /audit rejects semantic mode with HTTP 403. There is no external model fallback.

For a future deployment, select this repository's root as the Railway service source, keep the Dockerfile start command and let Railway supply PORT. [Railway health checks](https://docs.railway.com/deployments/healthchecks) use GET /health, configured in railway.toml. Check that the response contains "ok": true and "semantic": false. Use the public HTTPS domain. No volume, API key or Ollama endpoint is required. See [Railway Dockerfile builds](https://docs.railway.com/builds/dockerfiles).

To build and smoke-test on a Docker host, run

```sh
docker build -t veritas-demo .
docker run --rm -p 127.0.0.1:8080:8080 --memory=768m --cpus=1 -e PORT=8080 veritas-demo
```

Check /health, /#lab and /#research. The memory and CPU values are starting budgets, not measured minimum requirements. Configure resource caps and request-rate limits at the hosting or reverse-proxy layer before unrestricted public traffic. This software has no accounts, tenant quotas or durable job queue.

## Resource and privacy boundaries

- Two isolated synchronous Gunicorn processes, a 30-second worker timeout, periodic process recycling and single-threaded numeric libraries bound simultaneous work. The Gunicorn master replaces stalled workers. Timeout responses may surface as gateway errors. Clients stop waiting for V1 after 35 seconds. The development server is loopback only.
- Public requests must use JSON with a known length up to 1,500,000 bytes including encoding and report. Maximum CSV size is 50,000 data rows, 100 columns, 500,000 cells including the header and 4,096 characters per field. Use rectangular UTF-8 CSV. The report has a 5,000-character ceiling. Public screening limits each clause to 700 characters and counts sentence and conjunction boundaries conservatively, with at most 40 segments and 250,000 row-segment combinations.
- The app processes each request in memory. It does not save uploads, record request bodies or contact third-party analytics. Only listed assets and published research records can be fetched. Responses use no-store and the UI renders user values as text. Network infrastructure can retain request metadata. Public mode is intended for non-sensitive data only.
- Local V2 shares statement text, headers, types and sample categories with local Ollama. A JSON download contains data previews, profile summaries, row identifiers and potentially model prompts. Protect downloads as you would the input. Closing or refreshing the tab clears the in-page workspace. No service worker or persistent browser storage is used.

## Regression checks

From a checkout with the project dependencies, Chrome, Playwright 1.49.1 and Gunicorn 23.0.0 installed, run

```sh
python3 -m unittest -v
(cd expansion && python3 tests.py)
python3 browser_test.py
python3 browser_ui_test.py
python3 public_smoke.py
python3 -m v2.browser
```

The expansion tests need the cached source datasets described in expansion/README.md. The final browser test needs the local model. The other browser checks run deterministic audits, export and inspect JSON, select all nine studies, and inspect the archive and current traces. Browser screenshots go in screenshots/. The public smoke test starts a local two-worker Gunicorn instance and checks concurrent results, the disabled semantic endpoint and early HTTP 413 rejection. This does not replace building and testing the container in a deployment environment.

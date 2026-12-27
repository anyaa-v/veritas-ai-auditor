"""Local WSGI entry point and restricted public application."""

import csv, io, json, os, re
from pathlib import Path
from wsgiref.simple_server import make_server, WSGIRequestHandler
from engine import read, audit, profile

ROOT = Path(__file__).resolve().parent
PUBLIC = bool(os.getenv("PORT")) or os.getenv("VERITAS_PUBLIC") == "1"
MAX_BODY = 1500000
ROUTES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/sample": ("data/orders.csv", "text/plain; charset=utf-8"),
    "/second": ("data/visits.csv", "text/plain; charset=utf-8"),
    "/rides": ("v2/fixtures/rides1.csv", "text/plain; charset=utf-8"),
    "/metrics": ("results/metrics.json", "application/json"),
    "/expanded": ("expansion/runs/metrics.json", "application/json"),
    "/semantic-results": ("v2/runs/metrics.json", "application/json"),
}
for filename, kind in {
    "ui.js": "text/javascript",
    "style.css": "text/css",
    "prism.js": "text/javascript",
    "prism.png": "image/png",
    "manrope.ttf": "font/ttf",
    "news.ttf": "font/ttf",
    "mark.svg": "image/svg+xml",
}.items():
    ROUTES["/" + filename] = ("web/" + filename, kind)
HEADERS = [
    ("Cache-Control", "no-store"),
    ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "no-referrer"),
    ("Permissions-Policy", "camera=(), microphone=(), geolocation=()"),
    (
        "Content-Security-Policy",
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",
    ),
]


def check_public(raw, report):
    # Guard allocation before pandas expands an untrusted rectangular table.
    width = 0
    n = 0
    for row in csv.reader(io.StringIO(raw), strict=True):
        if not row:
            continue
        if not width:
            width = len(row)
        if len(row) != width or width > 100 or max(map(len, row)) > 4096:
            raise ValueError(
                "Use a rectangular CSV with up to 100 columns and 4,096 characters per field."
            )
        n += 1
        if n > 50001 or width * n > 500000:
            raise ValueError("Public limit is 50,000 rows and 500,000 cells.")
    parts = re.split(r"[;\n]+|\.\s+|\s+and\s+", report, flags=re.I)
    if len(parts) > 40 or len(parts) * n > 250000 or any(len(x) > 700 for x in parts):
        raise ValueError("Split the report into shorter batches for this table.")


def application(env, start_response):
    def send(value, code="200 OK", mime="application/json"):
        body = (
            value
            if isinstance(value, bytes)
            else json.dumps(value, allow_nan=False).encode()
        )
        start_response(
            code, HEADERS + [("Content-Type", mime), ("Content-Length", str(len(body)))]
        )
        return [body]

    path = env["PATH_INFO"]
    if env["REQUEST_METHOD"] == "GET":
        if path in ROUTES:
            file, typ = ROUTES[path]
            return send((ROOT / file).read_bytes(), mime=typ)
        if path == "/health":
            return send(dict(ok=True, semantic=not PUBLIC))
        if path == "/case":
            with (ROOT / "v2/runs/E009.jsonl").open() as f:
                return send(
                    next(
                        json.loads(line)
                        for line in f
                        if json.loads(line)["id"] == "n01"
                    )
                )
        return send(dict(error="Not found"), "404 Not Found")
    if env["REQUEST_METHOD"] != "POST" or path != "/audit":
        return send(dict(error="Unsupported request"), "405 Method Not Allowed")
    try:
        n = int(env.get("CONTENT_LENGTH") or 0)
        if n > MAX_BODY:
            return send(
                dict(error="CSV and report exceed the 1.5 MB request limit."),
                "413 Payload Too Large",
            )
        if (
            n <= 0
            or env.get("CONTENT_TYPE", "").split(";")[0] != "application/json"
            or env.get("HTTP_TRANSFER_ENCODING")
        ):
            raise ValueError("Use a JSON request with a known size.")
        payload = json.loads(env["wsgi.input"].read(n))
        raw, t = payload["csv"], payload["report"]
        mode = payload.get("mode", "offline")
        if (
            mode not in ("offline", "semantic")
            or not isinstance(raw, str)
            or not isinstance(t, str)
        ):
            raise ValueError("Invalid audit request.")
        if mode == "semantic" and PUBLIC:
            return send(
                dict(error="V2 requires the local application and Ollama."),
                "403 Forbidden",
            )
        if len(t) > 5000 or t.count(";") + t.count("\n") > 80:
            raise ValueError("Shorten the report.")
        if PUBLIC:
            check_public(raw, t)
        d = read(raw)
        if mode == "semantic":
            from v2.compiler import semantic_audit

            claims = semantic_audit(d, t)
        else:
            claims = audit(d, t)
        return send(dict(mode=mode, profile=profile(d), claims=claims))
    except Exception as e:
        msg = "Check the CSV format, limits and report."
        if type(e) is ValueError and str(e).startswith(
            (
                "Use a rectangular",
                "Split the report",
                "Public limit",
                "Require ",
                "Shorten",
                "Semantic mode",
            )
        ):
            msg = str(e)
        return send(dict(error=msg), "400 Bad Request")


class Quiet(WSGIRequestHandler):
    def log_message(self, *args):
        pass


if __name__ == "__main__":
    with make_server(
        "127.0.0.1",
        int(os.getenv("VERITAS_PORT", "18473")),
        application,
        handler_class=Quiet,
    ) as server:
        server.serve_forever()

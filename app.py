from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from engine import read, audit, profile
import json, os
from v2.compiler import semantic_audit


class Handler(BaseHTTPRequestHandler):
    def reply(self, x: bytes, kind: str = "application/json", status: int = 200):
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(x)))
        self.end_headers()
        self.wfile.write(x)

    def do_GET(self):
        routes = {
            "/": "index.html",
            "/sample": "data/orders.csv",
            "/second": "data/visits.csv",
            "/metrics": "results/metrics.json",
        }
        if self.path not in routes:
            return self.send_error(404)
        self.reply(
            Path(routes[self.path]).read_bytes(),
            "text/html" if self.path == "/" else "text/plain",
        )

    def do_POST(self):
        try:
            n = int(self.headers["Content-Length"])
            if (
                self.path != "/audit"
                or self.headers.get("Content-Type") != "application/json"
                or not 0 < n <= 1500000
            ):
                raise ValueError("Expected JSON up to 1.5 MB")
            x = json.loads(self.rfile.read(n))
            d = read(x["csv"])
            t = x["report"]
            if len(t) > 5000 or t.count(";") + t.count("\n") > 80:
                raise ValueError("Shorten the report")
            mode = x.get("mode", "offline")
            if mode not in ("offline", "semantic"):
                raise ValueError("Unknown audit mode")
            claims = semantic_audit(d, t) if mode == "semantic" else audit(d, t)
            self.reply(
                json.dumps(
                    dict(mode=mode, profile=profile(d), claims=claims), allow_nan=False
                ).encode()
            )
        except Exception as e:
            self.reply(json.dumps(dict(error=str(e)[:180])).encode(), status=400)


if __name__ == "__main__":
    os.chdir(Path(__file__).parent)
    HTTPServer(
        ("127.0.0.1", int(os.environ.get("VERITAS_PORT", "18473"))), Handler
    ).serve_forever()

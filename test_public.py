import io, json, unittest
from unittest.mock import patch
import app


class PublicTests(unittest.TestCase):
    def request(self, path="/audit", payload=None, method="POST"):
        blob = json.dumps(payload or {}).encode()
        env = {
            "REQUEST_METHOD": method,
            "PATH_INFO": path,
            "CONTENT_TYPE": "application/json",
            "CONTENT_LENGTH": str(len(blob)),
            "wsgi.input": io.BytesIO(blob),
        }

        def start(code, headers):
            self.status = int(code.split()[0])
            self.headers = dict(headers)

        with patch.object(app, "PUBLIC", True):
            body = b"".join(app.application(env, start))
        self.assertEqual(self.headers["Cache-Control"], "no-store")
        self.assertIn("frame-ancestors 'none'", self.headers["Content-Security-Policy"])
        return json.loads(body)

    def test_live(self):
        a = self.request(payload={"csv": "rate\n3\n9", "report": "Mean rate is 6"})
        self.assertEqual(a["claims"][0]["verdict"], "VERIFIED")
        self.assertEqual(a["claims"][0]["actual"], 6)

    def test_semantic_off(self):
        self.assertFalse(self.request("/health", method="GET")["semantic"])
        self.request(
            payload={"csv": "a\n1", "report": "Count rows is 1", "mode": "semantic"}
        )
        self.assertEqual(self.status, 403)

    def test_limits(self):
        self.request(payload={"csv": "x" * 1500000})
        self.assertEqual(self.status, 413)
        for raw, report in [
            ("a\n1,2", ""),
            ("a\n" + "a" * 4100, ""),
            ("x\n1", "Count rows is 1;" * 45),
            ("x\n1", "a" * 5001),
        ]:
            self.request(payload={"csv": raw, "report": report})
            self.assertEqual(self.status, 400)

    def test_private(self):
        self.request("/../app.py", method="GET")
        self.assertEqual(self.status, 404)
        data = self.request(
            payload={"csv": "abc,abc\nsensitive,private", "report": "secret"}
        )
        self.assertNotIn("sensitive", str(data))
        self.assertEqual(self.status, 400)

    def test_case(self):
        rec = self.request("/case", method="GET")
        self.assertEqual(rec["id"], "n01")
        self.assertEqual(
            rec["traces"]["oracle"][0]["actual"], rec["references"][0]["actual"]
        )
        self.assertFalse(rec["evidence"]["V2"])

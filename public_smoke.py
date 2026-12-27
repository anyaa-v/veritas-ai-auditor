from urllib import request, error
from http.client import HTTPConnection
import subprocess, sys, os, json, time, concurrent.futures

url = "http://127.0.0.1:18540"
proc = subprocess.Popen(
    [
        sys.executable,
        "-m",
        "gunicorn",
        "--bind",
        "127.0.0.1:18540",
        "--workers",
        "2",
        "--timeout",
        "30",
        "--max-requests",
        "150",
        "--limit-request-field_size",
        "4096",
        "app:application",
    ],
    env={**os.environ, "VERITAS_PUBLIC": "1"},
)


def run(i):
    p = dict(csv="sales\n2\n" + str(i), report="Sum sales is " + str(i + 2))
    data = json.dumps(p).encode()
    r = request.urlopen(
        request.Request(url + "/audit", data, {"Content-Type": "application/json"})
    )
    assert json.load(r)["claims"][0]["actual"] == i + 2


try:
    time.sleep(2)
    assert json.load(request.urlopen(url + "/health")) == dict(ok=True, semantic=False)
    with concurrent.futures.ThreadPoolExecutor(4) as t:
        list(t.map(run, range(16)))
    for body, status in [(dict(mode="semantic", csv="x\n1", report=""), 403)]:
        try:
            request.urlopen(
                request.Request(
                    url + "/audit",
                    json.dumps(body).encode(),
                    {"Content-Type": "application/json"},
                )
            )
        except error.HTTPError as e:
            assert e.code == status
        else:
            raise AssertionError()
    conn = HTTPConnection("127.0.0.1", 18540, timeout=5)
    conn.request(
        "POST",
        "/audit",
        headers={"Content-Length": "1500001", "Content-Type": "application/json"},
    )
    assert conn.getresponse().status == 413
    conn.close()
    print("Production worker smoke passed")
finally:
    proc.terminate()
    proc.wait()

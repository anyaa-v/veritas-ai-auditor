"""Pin and verify all runtime artifacts before copying to the static site."""

import hashlib, json, subprocess, tarfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

VERSION = "0.27.7"
NPM_SHA = "89d5d952675eb08e11286e52c7238f1248ce71726e896db9703e73bef23dc343"


def fetch(path, urls, digest):
    def valid(p):
        return p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() == digest

    if valid(path):
        return path
    tmp = path.with_suffix(".download")
    for url in urls:
        if subprocess.run(
            [
                "curl",
                "--connect-timeout",
                "15",
                "--max-time",
                "900",
                "-fsSL",
                url,
                "-o",
                str(tmp),
            ]
        ).returncode == 0 and valid(tmp):
            tmp.replace(path)
            return path
    raise RuntimeError("Failed download or checksum: " + path.name)


def runtime(cache, dest):
    cache.mkdir(parents=True, exist_ok=True)
    dest.mkdir(parents=True, exist_ok=True)
    dist = fetch(
        cache / "npm.tgz",
        [f"https://registry.npmjs.org/pyodide/-/pyodide-{VERSION}.tgz"],
        NPM_SHA,
    )
    with tarfile.open(dist) as arc:
        for f in [
            "pyodide.js",
            "pyodide.asm.js",
            "pyodide.asm.wasm",
            "python_stdlib.zip",
            "pyodide-lock.json",
        ]:
            (dest / f).write_bytes(arc.extractfile("package/" + f).read())
    packages = json.loads((dest / "pyodide-lock.json").read_text())["packages"]

    def wheel(key):
        item = packages[key]
        f = item["file_name"]
        urls = [
            f"https://{host}.jsdelivr.net/pyodide/v{VERSION}/full/{f}"
            for host in ("fastly", "gcore", "testingcf", "cdn")
        ]
        (dest / f).write_bytes(fetch(cache / f, urls, item["sha256"]).read_bytes())

    with ThreadPoolExecutor(5) as pool:
        list(pool.map(wheel, ["numpy", "pandas", "six", "python-dateutil", "pytz"]))

from pathlib import Path
import subprocess, hashlib, json

p = Path("cache")
p.mkdir(exist_ok=True)
urls = {
    "retail.zip": "https://archive.ics.uci.edu/static/public/352/online+retail.zip",
    "bikes.zip": "https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip",
    "mirror.jsonl": "https://huggingface.co/datasets/Multilingual-Multimodal-NLP/TableBench/resolve/main/TableBench.jsonl",
}
for name, url in urls.items():
    dest = p / name
    if not dest.exists():
        for link in dict.fromkeys(
            [url, url.replace("huggingface.co", "hf-mirror.com")]
        ):
            if (
                subprocess.run(
                    [
                        "curl",
                        "--connect-timeout",
                        "20",
                        "-fsSL",
                        link,
                        "-o",
                        str(dest) + ".part",
                    ]
                ).returncode
                == 0
            ):
                Path(str(dest) + ".part").replace(dest)
                break
    assert (
        hashlib.sha256(dest.read_bytes()).hexdigest()
        == json.loads(Path("sources.json").read_text())[name]
    ), name

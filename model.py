import json, urllib.request, pathlib, time


def ask(prompt: str) -> dict:
    body = dict(
        model="qwen3:8b",
        prompt=prompt,
        think=False,
        stream=False,
        options=dict(seed=713, temperature=0, num_predict=300),
    )
    t = time.perf_counter()
    result = json.load(
        urllib.request.urlopen(
            "http://127.0.0.1:11434/api/generate",
            json.dumps(body).encode(),
            timeout=300,
        )
    )
    return dict(
        request=body,
        response=result["response"],
        seconds=time.perf_counter() - t,
        digest=result.get("model"),
    )


for name in ["energy", "freight", "sales"]:
    data = pathlib.Path("data/" + name + ".csv").read_text()
    a = ask(
        data
        + "\nGive exactly three lines replacing N with your calculations, no explanations. Mean units is N.\nSum units is N.\nMissing cost is N."
    )
    b = ask(
        data
        + "\nAudit your previous analysis against this CSV. Return one verdict per line, VERIFIED, CONTRADICTED, UNSUPPORTED or UNVERIFIABLE only.\n"
        + a["response"]
    )
    pathlib.Path("results/" + name + ".json").write_text(json.dumps([a, b], indent=2))

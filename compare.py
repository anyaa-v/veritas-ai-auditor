from bench import *
import urllib.request

rows = []
for name in ["energy", "freight", "sales"]:
    src = P("data/" + name + ".csv").read_text()
    d = read(src)
    for mode in ["B1", "B3"]:
        qs = cases(name)
        prompt = (
            src
            + "\nCheck these numbered claims. VERIFIED for correct, CONTRADICTED for incorrect including wrong methods or charts, UNSUPPORTED for missing evidence or causal overreach, UNVERIFIABLE for ambiguity. Return a JSON object keyed by claim number.\n"
        )
        for i, (t, *_) in enumerate(qs):
            prompt += str(i) + ". " + t + "\n"
        if mode == "B3":
            prompt += "Numeric hints:\n" + d.describe().to_string()
        keys = list(map(str, range(len(qs))))
        body = dict(
            model="qwen3:8b",
            think=False,
            stream=False,
            prompt=prompt,
            options=dict(seed=713, temperature=0, num_ctx=4096, num_predict=900),
            format=dict(
                type="object",
                properties={k: dict(type="string", enum=labels) for k in keys},
                required=keys,
            ),
        )
        result = json.load(
            urllib.request.urlopen(
                "http://127.0.0.1:11434/api/generate",
                json.dumps(body).encode(),
                timeout=500,
            )
        )
        P("results/" + mode + name + ".json").write_text(
            json.dumps([body, result["response"], result["total_duration"]], indent=2)
        )
        pred = json.loads(result["response"])
        for i, (t, g, f, level) in enumerate(qs):
            rows.append(
                dict(
                    dataset=name,
                    mode=mode,
                    text=t,
                    family=f,
                    gold=g,
                    pred=pred[str(i)],
                    ms=result["total_duration"] / 1e6 / len(qs),
                    trace=False,
                )
            )
        P("results/local.json").write_text(json.dumps(rows, indent=2))

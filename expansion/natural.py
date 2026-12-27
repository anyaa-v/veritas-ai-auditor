import json, sys, urllib.request, hashlib
from pathlib import Path
import pandas as pd
from zipfile import ZipFile

root = Path("cache")


def ask(prompt, fmt=None):
    body = dict(
        model="qwen3:8b",
        stream=False,
        think=False,
        prompt=prompt,
        options=dict(seed=713, temperature=0, num_predict=400, num_ctx=4096),
    )
    if fmt:
        body["format"] = fmt
    result = json.load(
        urllib.request.urlopen(
            "http://127.0.0.1:11434/api/generate",
            json.dumps(body).encode(),
            timeout=300,
        )
    )
    return dict(
        body=body,
        response=result["response"],
        duration_ns=result["total_duration"],
        reason=result.get("done_reason"),
    )


def sample(kind, i):
    if kind == "bike":
        d = pd.read_csv(ZipFile(root / "bikes.zip").open("day.csv"))[
            ["dteday", "casual", "registered", "cnt"]
        ]
    else:
        d = pd.read_csv(root / "months.csv")[["period", "orders", "units", "revenue"]]
    return d.iloc[i * 6 : i * 6 + 6].reset_index(drop=True)


if __name__ == "__main__":
    for i in range(2):
        kind = sys.argv[1]
        d = sample(kind, i)
        data = d.to_csv(index=False)
        date, a, b, c = d.columns
        prompt = (
            f"""You are a business analyst. Write a short natural English performance report using this CSV. Write exactly four standalone sentences on separate lines, no headings, lists or commentary. In order give the total {c}, mean {a}, maximum {b}, and absolute signed change in {c} (last minus first). One statistic per sentence. Use numeric figures with two decimal places where needed.\n"""
            + data
        )
        gen = ask(prompt)
        p = Path(f"{kind}{i}.json")
        p.write_text(json.dumps(dict(generation=gen), indent=2))
        claims = [x.strip() for x in gen["response"].splitlines() if x.strip()]
        keys = [str(j + 1) for j in range(len(claims))]
        schema = dict(
            type="object",
            properties={
                k: dict(
                    type="string",
                    enum=["VERIFIED", "CONTRADICTED", "UNSUPPORTED", "UNVERIFIABLE"],
                )
                for k in keys
            },
            required=keys,
            additionalProperties=False,
        )
        check = ask(
            data
            + "\nAudit your own report against the CSV. Use VERIFIED for accurate, CONTRADICTED for wrong results, UNSUPPORTED for absent evidence, UNVERIFIABLE for ambiguity. Return JSON keyed by sentence number.\n"
            + "\n".join(k + ". " + t for k, t in zip(keys, claims)),
            schema,
        )
        p.write_text(json.dumps(dict(generation=gen, check=check), indent=2))

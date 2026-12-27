"""Read-only audit of all research plots against the archived case predictions."""

import json, math
from pathlib import Path
from statistics import mean

R = Path(__file__).resolve().parents[1]


def load(f):
    return json.loads((R / f).read_text())


def lines(f):
    return list(map(json.loads, (R / f).read_text().splitlines()))


V, C, S, U = "VERIFIED CONTRADICTED UNSUPPORTED UNVERIFIABLE".split()


def check():
    pilot = load("results/metrics.json")
    expanded = load("expansion/runs/metrics.json")
    v2 = load("v2/runs/metrics.json")
    raw = [a for a in load("results/raw.json") if a["split"] == "test"] + load(
        "results/local.json"
    )
    count = 0
    for i, n in enumerate([81, 201, 135, 96, 16, 36, 32, 32, 16], 1):
        code = f"E{i:03d}"
        scores = pilot if i == 1 else (expanded if i <= 6 else v2)[code]
        data = (
            raw
            if i == 1
            else lines(
                f"expansion/runs/{code}.jsonl"
                if i <= 6
                else f"v2/runs/E{max(i,8):03d}.jsonl"
            )
        )
        if i == 7:
            comp = [
                x for x in data if all(a["verdict"] in (V, C) for a in x["references"])
            ]
            exact = [x for x in comp if x["exact"]]
            assert scores == dict(
                n=len(data),
                exact=sum(x["exact"] for x in data),
                accepted=sum(x["accepted"] for x in data),
                validated_exact=sum(x["accepted"] and x["exact"] for x in data),
                computable=len(comp),
                oracle_correct=sum(x["evidence"]["oracle"] for x in comp),
                exact_computable=len(exact),
                correct_when_exact=sum(x["evidence"]["semantic"] for x in exact),
            )
            print(code, "interpretation counts matched")
            continue
        for method, m in scores.items():
            rows = (
                [x for x in data if x.get("mode", method) == method] if i == 1 else data
            )
            assert len(rows) == n == m.get("n", n)
            pairs = [
                (x["gold"], x["pred"] if i == 1 else x.get("predictions", x)[method])
                for x in rows
            ]
            decided = [a == b for a, b in pairs if b in (V, C)]
            f1 = []
            for label in [V, C, S, U]:
                denom = sum((a == label) + (b == label) for a, b in pairs)
                f1.append(2 * pairs.count((label, label)) / denom if denom else 0)
            expected = {
                "accuracy": mean(a == b for a, b in pairs),
                "coverage": len(decided) / n,
                "selective": mean(decided) if decided else None,
                "macro" if i == 1 else "macro_f1": mean(f1),
            }
            if "abstention" in m:
                expected["abstention"] = mean(b == U for _, b in pairs)
            if i >= 8:
                expected["false_verification_rate"] = mean(
                    b == V for a, b in pairs if a != V
                )
                eligible = [
                    r["evidence"][method]
                    for r in rows
                    if method in r["evidence"] and r["predictions"][method] in (V, C)
                ]
                expected["evidence_correct"] = mean(eligible) if eligible else None
            for k, value in expected.items():
                assert m[k] == value or (
                    value != None
                    and m[k] != None
                    and math.isclose(m[k], value, abs_tol=1e-12)
                ), (code, method, k, value, m[k])
                count += 1
            if i == 2 and method == "VERITAS":
                errors = [x for x in rows if x[method] != x["gold"]]
                assert len(errors) == 40 and all(
                    x[method] == U
                    and x["family"] in ("invoice denominator", "month change")
                    for x in errors
                )
            if i == 5:
                assert (
                    len(
                        [x for x in rows if x["gold"] == V and x["family"] == "maximum"]
                    )
                    == 4
                )
            if i == 8:
                assert (
                    sum(
                        "Unexpected second argument" in x["traces"]["V2"][0]["category"]
                        for x in rows
                    )
                    == 17
                )
            if i == 9:
                assert sum(x["gold"] == V for x in rows) == 2
        print(code, n, "claims", len(scores), "methods")
    print(count, "chart metrics verified, plus E007")


if __name__ == "__main__":
    check()

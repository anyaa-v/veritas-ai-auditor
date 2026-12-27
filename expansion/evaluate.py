from cases import *
from natural import sample
from pathlib import Path
import sys, hashlib, collections

sys.path.insert(0, "..")
import engine

labels = [V, C, S, U]


def metrics(rows, method):
    pairs = [(a["gold"], a[method]) for a in rows]
    n = len(pairs)
    classes = {}
    for k in labels:
        tp = pairs.count((k, k))
        p = sum(y == k for x, y in pairs)
        g = sum(x == k for x, y in pairs)
        classes[k] = dict(
            support=g,
            precision=tp / p if p else 0,
            recall=tp / g if g else 0,
            f1=2 * tp / (p + g) if p + g else 0,
        )
    decided = [x == y for x, y in pairs if y in (C, V)]
    valid = sum(y in labels for x, y in pairs)
    return dict(
        n=n,
        correct=sum(x == y for x, y in pairs),
        accuracy=sum(x == y for x, y in pairs) / n,
        macro_f1=st.mean(v["f1"] for v in classes.values()),
        classes=classes,
        coverage=len(decided) / n,
        selective=sum(decided) / len(decided) if decided else None,
        invalid=n - valid,
        valid_fraction=valid / n,
        confusion=[[pairs.count((x, y)) for y in labels + ["INVALID"]] for x in labels],
    )


def run(name, batches):
    rows = []
    for frame, items in batches:
        d = engine.read(frame.to_csv(index=False))
        for item in items:
            text = item["text"]
            a = engine.audit(d, text)
            vs = [c["verdict"] for c in a]
            prediction = vs[0] if len(set(vs)) == 1 else C if C in vs else U
            nums = re.findall(r"\d+(?:\.\d+)?", text)
            base = (
                U
                if not nums
                else V if float(nums[-1]) in d.select_dtypes("number").values else C
            )
            for c in a:
                c["selected"] = len(c.pop("rows"))
                for step in c["steps"]:
                    if isinstance(step, dict):
                        step.pop("used", None)
            rows.append(dict(**item, VERITAS=prediction, B2=base, audit=a))
    out = Path("runs")
    out.mkdir(exist_ok=True)
    (out / (name + ".jsonl")).write_text(
        "".join(json.dumps(a, allow_nan=False) + "\n" for a in rows)
    )
    print(name, len(rows), len(set(x["group"] for x in rows)))
    for m in ["B2", "VERITAS"] + (["Qwen"] if name == "E005" else []):
        s = metrics(rows, m)
        print(m, s["correct"], s["macro_f1"], s["coverage"], s["invalid"])


def generated():
    for kind in ["bike", "retail"]:
        for i in range(2):
            key = kind + str(i)
            obj = json.loads(Path(key + ".json").read_text())
            d = sample(kind, i)
            assert d.to_csv(index=False) in obj["generation"]["body"]["prompt"]
            lines = [
                x.strip()
                for x in obj["generation"]["response"].splitlines()
                if x.strip()
            ]
            assert len(lines) == 4
            try:
                checks = json.loads(obj["check"]["response"])
                if set(checks) != set("1234"):
                    checks = {}
            except (ValueError, KeyError, TypeError):
                checks = {}
            a, b, c = [d[k].tolist() for k in d.columns[1:]]
            rows = []
            for j, (text, y, family) in enumerate(
                zip(
                    lines,
                    [sum(c), st.mean(a), max(b), c[-1] - c[0]],
                    ["sum", "mean", "maximum", "signed change"],
                )
            ):
                vals = re.findall(r"[-+]?\d+(?:\.\d+)?", text.replace(",", ""))
                assert len(vals) == 1, (text, vals)
                v = float(vals[0])
                if re.search("decreas|declin|fell|drop", text, re.I):
                    v = -abs(v)
                answer = checks.get(str(j + 1))
                rows.append(
                    dict(
                        group=key,
                        family=family,
                        text=text,
                        reference=y,
                        reported=v,
                        calculation=family + " on " + str(d.columns[[3, 1, 2, 3][j]]),
                        gold=V if abs(v - y) <= 0.005000001 else C,
                        Qwen=answer if answer in labels else "INVALID",
                    )
                )
            yield d, rows


if __name__ == "__main__":
    for code in sys.argv[1:] or ["E002", "E003", "E004", "E005", "E006"]:
        run(
            code,
            {"E004": transfer, "E005": generated, "E006": external}.get(
                code, lambda: controlled(code)
            )(),
        )

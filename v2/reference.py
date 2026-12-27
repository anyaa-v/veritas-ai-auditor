"""Independent standard-library oracle. No pandas or model imports."""

import statistics as st, operator, csv, re, json, math
from pathlib import Path

P = Path(__file__).parent
V, C, S, U = "VERIFIED CONTRADICTED UNSUPPORTED UNVERIFIABLE".split()


def combine(vs):
    if C in vs:
        return C
    return vs[0] if vs and len(set(vs)) == 1 else U


def reference(ds, plan):
    if len(plan) == 1:
        return dict(verdict=S if plan[0] == "unsupported" else U)
    op, x, y, w, expected, unit, den = plan
    with (P / "fixtures" / (ds + ".csv")).open() as f:
        rows = list(csv.DictReader(f))

    def keep(row):
        if not w:
            return True
        col, o, v = re.fullmatch(r"(\w+)(>=|<=|!=|<|>|=)(.+)", w).groups()
        a = row[col]
        if o == "=":
            return a == v
        return {
            ">": operator.gt,
            "<": operator.lt,
            ">=": operator.ge,
            "<=": operator.le,
            "!=": operator.ne,
        }[o](float(a), float(v))

    ids = [i for i, r in enumerate(rows) if keep(r)]
    data = [rows[i] for i in ids]

    def nums(k):
        return [float(r[k]) for r in data if r[k] != ""]

    if op == "count":
        actual = len(data)
    elif op == "missing":
        actual = sum(r[x] == "" for r in data)
    elif op == "share":
        actual = 100 * sum(r[x] == y for r in data) / len(data)
    elif op == "correlation":
        a, b = nums(x), nums(y)
        actual = sum((u - st.mean(a)) * (v - st.mean(b)) for u, v in zip(a, b)) / (
            (len(a) - 1) * st.stdev(a) * st.stdev(b)
        )
    elif op in ("trend", "top"):
        means = {
            g: st.mean(float(r[x]) for r in data if r[y] == g)
            for g in set(r[y] for r in data)
        }
        if op == "top":
            actual = max(means, key=means.get)
        else:
            diff = means[max(means, key=int)] - means[min(means, key=int)]
            actual = "up" if diff > 0 else "down" if diff < 0 else "flat"
    else:
        actual = {"sum": sum, "mean": st.mean, "median": st.median}[op](nums(x))
    match = (
        expected.lower() == actual.lower()
        if isinstance(actual, str)
        else abs(actual - float(expected)) <= 0.005000001
    )
    badunit = (
        op in ("mean", "median", "sum")
        and {"water_l": "l", "harvest_kg": "kg", "delay_min": "min"}.get(x, "number")
        != unit
    )
    return dict(
        actual=actual,
        rows=ids,
        verdict=(
            U if badunit else V if match and (not den or int(den) == len(ids)) else C
        ),
    )


def annotate():
    rows = []
    for key in ["rides1", "rides2", "France", "Germany"]:
        gen = json.loads((P / "reports" / (key + ".json")).read_text())
        lines = list(json.loads(gen["response"]).values())
        assert len(lines) == 4
        cols = (P / "fixtures" / (key + ".csv")).read_text().splitlines()[0].split(",")[
            1:
        ] + ["rows"]
        for j, (op, col, text) in enumerate(
            zip(["sum", "mean", "median", "count"], cols, lines)
        ):
            vals = re.findall(r"\d+(?:\.\d+)?", text.replace(",", ""))
            assert len(vals) == 1, (text, vals)
            plan = [op, col, "", "", vals[0], "number", ""]
            rows.append(
                dict(
                    id="n%02d" % (len(rows) + 1),
                    dataset=key,
                    group=key,
                    text=text,
                    plans=[plan],
                )
            )
            print(text, reference(key, plan)["actual"])
    (P / "fixtures/natural.json").write_text(json.dumps(rows, indent=2))


if __name__ == "__main__":
    annotate()

"""Offline replay. Stored model records are never silently regenerated."""

from .compiler import execute, parse, render, prompt, schema, num, OPS
from .reference import reference, combine, P, V, C, S, U
from engine import read, audit
import re, json, statistics as st

LABELS = [V, C, S, U]
METHODS = ["B2", "V1", "judge", "semantic", "V2"]


def norm(plan):
    if plan[0] in ("ambiguous", "unsupported"):
        return [plan[0]]
    op, x, y, w, v, u, den = plan
    if op == "correlation":
        x, y = sorted([x, y])
    return [
        op,
        x.lower(),
        y.lower(),
        w.lower(),
        float(v) if num(v) else v.lower(),
        u,
        den,
    ]


def compact(p):
    return [
        p.op,
        p.field,
        p.other,
        " and ".join(f.field + f.operator + f.value for f in p.filters),
        p.expected,
        p.unit,
        p.denominator,
    ]


def oracle(plan):
    op = plan[0]
    if len(plan) == 1:
        return dict(
            op=op,
            field="",
            other="",
            filters=[],
            expected="",
            unit="number",
            denominator="",
        )
    op, x, y, w, v, u, n = plan
    filters = []
    if w:
        k, a, b = re.fullmatch(r"(\w+)(>=|<=|!=|<|>|=)(.+)", w).groups()
        filters = [dict(field=k, operator=a, value=b)]
    return dict(
        op=op, field=x, other=y, filters=filters, expected=v, unit=u, denominator=n
    )


def same(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) < 1e-7
    return str(a).lower() == str(b).lower()


def evidence(atoms, refs, plans):
    if len(atoms) != len(refs):
        return False
    for a, r, p in zip(atoms, refs, plans):
        if (
            "actual" not in r
            or not a.get("source")
            or a["operation"] != p[0]
            or a["rows"] != r["rows"]
            or not same(a["actual"], r["actual"])
        ):
            return False
        variables = [] if p[1] == "rows" else [p[1]]
        if p[2] and p[0] != "share":
            variables.append(p[2])
        if p[0] == "correlation":
            if sorted(a["variables"]) != sorted(variables):
                return False
        elif a["variables"] != variables:
            return False
        if p[0] == "share" and (
            not a["steps"] or a["steps"][0].get("denominator") != len(r["rows"])
        ):
            return False
        if a["verdict"] != r["verdict"]:
            return False
    return True


def evaluate(row):
    key = row["id"]
    text = row["text"]
    ds = row["dataset"]
    d = read((P / "fixtures" / (ds + ".csv")).read_text())
    refs = [reference(ds, p) for p in row["plans"]]
    gold = combine([r["verdict"] for r in refs])
    resp = json.loads((P / "runs" / ("parse_" + key + ".json")).read_text())
    assert resp["request"]["prompt"] == prompt(d, text) and resp["request"][
        "format"
    ] == schema(d)
    try:
        predicted = [
            compact(parse(d, p)) for p in json.loads(resp["response"])["claims"]
        ]
        exact = (
            list(map(norm, predicted)) == list(map(norm, row["plans"]))
            and resp["done_reason"] == "stop"
        )
    except (ValueError, KeyError, TypeError, AttributeError):
        predicted = []
        exact = False
    posed = dict(
        done_reason="stop",
        response=json.dumps(dict(claims=[oracle(p) for p in row["plans"]])),
    )
    outputs = {
        "V1": audit(d, text),
        "semantic": execute(d, text, resp, False),
        "V2": execute(d, text, resp),
        "oracle": execute(d, text, posed, False),
    }
    pred = {k: combine([a["verdict"] for a in atoms]) for k, atoms in outputs.items()}
    nums = re.findall(r"\d+(?:\.\d+)?", text)
    pred["B2"] = (
        U
        if not nums
        else V if float(nums[-1]) in d.select_dtypes("number").values else C
    )
    judge = json.loads((P / "runs" / ("judge_" + key + ".json")).read_text())
    assert judge["request"]["prompt"].endswith("Claim: " + text)
    try:
        ans = json.loads(judge["response"])["answer"]
        pred["judge"] = (
            ans if ans in LABELS and judge["done_reason"] == "stop" else "INVALID"
        )
    except (ValueError, TypeError, KeyError):
        pred["judge"] = "INVALID"
    ev = {k: evidence(a, refs, row["plans"]) for k, a in outputs.items()}
    accepted = outputs["V2"][0]["semantic"]["validation"] == "passed"
    for atoms in outputs.values():
        for a in atoms:
            if "semantic" in a:
                a["semantic"].pop("model_record", None)
    return dict(
        **row,
        references=refs,
        gold=gold,
        predictions=pred,
        evidence=ev,
        interpretation=predicted,
        exact=exact,
        accepted=accepted,
        traces=outputs,
        model_record="parse_" + key + ".json"
    )


def rate(xs):
    return sum(xs) / len(xs) if xs else None


def metrics(rows, m):
    pairs = [(a["gold"], a["predictions"][m]) for a in rows]
    binary = [a for a in rows if a["predictions"][m] in (V, C)]
    classes = {}
    for k in LABELS:
        tp = pairs.count((k, k))
        p = sum(y == k for x, y in pairs)
        g = sum(x == k for x, y in pairs)
        classes[k] = dict(
            support=g,
            precision=tp / p if p else 0,
            recall=tp / g if g else 0,
            f1=2 * tp / (p + g) if p + g else 0,
        )
    return dict(
        n=len(rows),
        correct=sum(x == y for x, y in pairs),
        accuracy=rate([x == y for x, y in pairs]),
        macro_f1=st.mean(a["f1"] for a in classes.values()),
        coverage=len(binary) / len(rows),
        selective=rate([a["gold"] == a["predictions"][m] for a in binary]),
        abstention=rate([y == U for x, y in pairs]),
        false_verified=sum(x != V and y == V for x, y in pairs),
        false_verification_rate=rate([y == V for x, y in pairs if x != V]),
        false_discovery=rate([x != V for x, y in pairs if y == V]),
        invalid=sum(y not in LABELS for x, y in pairs),
        evidence_correct=(
            rate([a["evidence"][m] for a in binary])
            if m in ("V1", "semantic", "V2")
            else None
        ),
        classes=classes,
    )


def score():
    summary = {}
    for code, file in [("E008", "heldout"), ("E009", "natural")]:
        rows = [
            evaluate(x)
            for x in json.loads((P / "fixtures" / (file + ".json")).read_text())
        ]
        (P / "runs" / (code + ".jsonl")).write_text(
            "".join(json.dumps(a, allow_nan=False) + "\n" for a in rows)
        )
        summary[code] = {m: metrics(rows, m) for m in METHODS}
        if code == "E008":
            calc = [
                a for a in rows if all(r["verdict"] in (V, C) for r in a["references"])
            ]
            summary["E007"] = dict(
                n=len(rows),
                exact=sum(a["exact"] for a in rows),
                validated_exact=sum(a["exact"] and a["accepted"] for a in rows),
                accepted=sum(a["accepted"] for a in rows),
                computable=len(calc),
                oracle_correct=sum(a["evidence"]["oracle"] for a in calc),
                correct_when_exact=sum(
                    a["exact"] and a["evidence"]["semantic"] for a in calc
                ),
                exact_computable=sum(a["exact"] for a in calc),
            )
    (P / "runs/metrics.json").write_text(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    s = score()
    print(s["E007"])
    for code in ["E008", "E009"]:
        for m, r in s[code].items():
            print(
                code,
                m,
                *[
                    r[k]
                    for k in [
                        "correct",
                        "coverage",
                        "selective",
                        "abstention",
                        "false_verified",
                        "false_verification_rate",
                        "false_discovery",
                        "evidence_correct",
                        "macro_f1",
                        "invalid",
                    ]
                ]
            )

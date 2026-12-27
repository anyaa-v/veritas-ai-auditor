import pandas as pd, numpy as np, re, io, csv, hashlib, math
from dataclasses import dataclass, asdict, field
from typing import Optional

V, C, S, U = "VERIFIED CONTRADICTED UNSUPPORTED UNVERIFIABLE".split()


def read(raw: str) -> pd.DataFrame:
    headers = next(csv.reader(io.StringIO(raw)), [])
    if (
        not 0 < len(headers) <= 100
        or len(set(x.lower() for x in headers)) != len(headers)
        or not all(x.strip() for x in headers)
    ):
        raise ValueError("Require unique, nonempty headers (max 100)")
    d = pd.read_csv(io.StringIO(raw), index_col=False)
    if d.empty or len(d) > 50000:
        raise ValueError("Require 1–50000 rows")
    d.attrs["source"] = hashlib.sha256(raw.encode()).hexdigest()
    return d


def profile(d: pd.DataFrame) -> dict:
    return dict(
        rows=len(d),
        duplicates=int(d.duplicated().sum()),
        preview=d.head().fillna("").values.tolist(),
        columns={
            k: dict(
                dtype=str(x.dtype),
                missing=int(x.isna().sum()),
                unique=x.nunique(),
                summary=x.describe().astype(str).to_dict(),
            )
            for k, x in d.items()
        },
    )


@dataclass
class Claim:
    id: int
    text: str
    operation: str = ""
    variables: list = field(default_factory=list)
    filters: list = field(default_factory=list)
    expected: Optional[str] = None
    dependencies: list = field(default_factory=list)
    requires: str = "explicit measure, population and value"


def audit(d: pd.DataFrame, report: str, mode: str = "full") -> list:
    cols = {x.lower(): x for x in d}
    out = []

    def col(x):
        if x not in cols:
            raise KeyError("Need column " + x)
        return cols[x]

    parts = re.split(
        r"[;\n]+|(?<!\d)\.\s+|\.\s+|\s+and\s+(?=(?:mean|sum|median|count|missing|average)\b)",
        report,
        flags=re.I,
    )
    for t in parts:
        if not t.strip():
            continue
        q = Claim(len(out) + 1, t.strip())
        s = t.strip().rstrip(".").lower()
        z = d
        steps = []
        actual = delta = None

        def emit(v, reason):
            out.append(
                dict(
                    **asdict(q),
                    verdict=v,
                    category=reason,
                    severity={V: "none", C: "high", S: "medium", U: "review"}[v],
                    source=d.attrs.get("source"),
                    rows=z.index.tolist(),
                    steps=steps.copy(),
                    actual=actual,
                    delta=delta
                )
            )

        try:
            if mode != "no_method" and re.search(
                r"\b(causes?|caused|proves?|everyone|worldwide|always|all future)\b", s
            ):
                emit(S, "Need causal design or population evidence")
                continue
            main, *notes = s.split(" | ")
            if not re.search(r" (?:is|was|equals|=) ", main):
                emit(U, "Specify operation, scope and expected result")
                continue
            expr, q.expected = re.split(r" (?:is|was|equals|=) ", main, maxsplit=1)
            expr = expr.removeprefix("the ").replace(" of ", " ")
            expr, *where = expr.split(" where ")
            if len(where) > 1:
                raise ValueError()
            tokens = expr.split()
            op = tokens[0]
            if op in ("average", "total") and mode != "no_adapt":
                steps.append("Retry with canonical reduction")
                op = {"average": "mean", "total": "sum"}[op]
            q.operation = op
            if (
                op
                not in "mean median sum count missing share change trend correlation top difference ratio".split()
            ):
                emit(U, "Clarify measure or provide calculation")
                continue
            if where:
                for f in where[0].split(" and "):
                    k, a, b = re.fullmatch(
                        r"([\w]+)\s*(>=|<=|!=|=|>|<)\s*(.+)", f
                    ).groups()
                    k = col(k)
                    x = z[k]
                    if pd.api.types.is_numeric_dtype(x):
                        b = float(b)
                    else:
                        x = x.str.lower()
                    q.filters.append([k, a, b])
                    z = z[
                        x.notna()
                        & getattr(
                            x,
                            {
                                "=": "eq",
                                "!=": "ne",
                                ">": "gt",
                                "<": "lt",
                                ">=": "ge",
                                "<=": "le",
                            }[a],
                        )(b)
                    ]
            if z.empty:
                emit(U, "No matching rows")
                continue
            args = tokens[1:]
            if op == "count" and args in ([], ["rows"]):
                actual = len(z)
            elif op == "share" and len(args) == 1:
                k, val = args[0].split("=")
                k = col(k)
                q.variables = [k]
                n = int(z[k].astype(str).str.lower().eq(val).sum())
                steps.append(dict(numerator=n, denominator=len(z)))
                actual = 100 * n / len(z)
            elif (
                op in ("top", "trend", "change") and len(args) == 3 and args[1] == "by"
            ):
                k, g = col(args[0]), col(args[2])
                q.variables = [k, g]
                if not pd.api.types.is_numeric_dtype(z[k]):
                    raise ValueError()
                h = z.groupby(g)[k].mean().dropna()
                steps.append({str(a): float(b) for a, b in h.items()})
                if op == "top":
                    if (h == h.max()).sum() != 1:
                        raise ValueError()
                    actual = str(h.idxmax())
                else:
                    if len(h) < 2 or not pd.api.types.is_numeric_dtype(h.index):
                        raise ValueError()
                    diff = h.iloc[-1] - h.iloc[0]
                    if op == "change" and h.iloc[0] == 0:
                        raise ValueError()
                    actual = (
                        float(diff * 100 / h.iloc[0])
                        if op == "change"
                        else ("up" if diff > 0 else "down" if diff < 0 else "flat")
                    )
            elif op in ("difference", "ratio", "correlation") and len(args) == 2:
                a, b = map(col, args)
                q.variables = [a, b]
                p = z[[a, b]].dropna()
                if (
                    a == b
                    or p.empty
                    or not all(pd.api.types.is_numeric_dtype(p[k]) for k in [a, b])
                ):
                    raise ValueError()
                x, y = float(p[a].mean()), float(p[b].mean())
                steps.append(dict(pairs=len(p), means=[x, y], used=p.index.tolist()))
                actual = (
                    float(p[a].corr(p[b]))
                    if op == "correlation"
                    else x - y if op == "difference" else x / y
                )
            elif len(args) == 1 and op in ("mean", "sum", "median", "missing", "count"):
                k = col(args[0])
                q.variables = [k]
                x = z[k]
                steps.append(dict(observed=int(x.count()), missing=int(x.isna().sum())))
                if op == "missing":
                    actual = int(x.isna().sum())
                elif op == "count":
                    actual = int(x.count())
                elif x.count() and pd.api.types.is_numeric_dtype(x):
                    actual = float(getattr(x.astype(float), op)())
                else:
                    raise ValueError()
            else:
                raise ValueError()
            q.requires = "CSV rows and " + op
            if isinstance(actual, str):
                ok = actual.lower() == q.expected
            else:
                if "%" in q.expected and op not in ("change", "share"):
                    raise ValueError()
                delta = actual - float(q.expected.removesuffix("%"))
                if not math.isfinite(delta):
                    actual = delta = None
                    raise ValueError()
                ok = abs(delta) <= 0.005000001
            issue = ""
            for note in notes:
                key, value = note.split(":", 1)
                value = value.strip()
                if key == "chart":
                    if mode != "no_graph" and abs(float(value) - float(actual)) > 0.005:
                        issue = "Chart mismatch"
                elif key == "denominator" and op == "share":
                    if mode != "no_method" and int(value) != len(z):
                        issue = "Wrong denominator"
                elif key == "used":
                    if mode != "no_method" and value != expr + (
                        " where " + where[0] if where else ""
                    ):
                        issue = (
                            "Missing filter"
                            if where and " where " not in value
                            else (
                                "Wrong aggregation"
                                if value.split()[0] != op
                                else (
                                    "Wrong period or filter"
                                    if " where " in value
                                    else "Wrong column"
                                )
                            )
                        )
                else:
                    raise ValueError()
            if mode != "no_graph":
                for prev in out:
                    if (
                        prev["text"].lower().split(" | ")[0].rstrip(".") == main
                        and prev["verdict"] == V
                    ):
                        q.dependencies.append(prev["id"])
                    elif (
                        prev["verdict"] == V
                        and all(
                            prev[k] == getattr(q, k)
                            for k in ["operation", "variables", "filters"]
                        )
                        and not ok
                        and op != "share"
                    ):
                        q.dependencies.append(prev["id"])
                        issue = "Conflicting claims"
            emit(
                C if issue or not ok else V,
                issue or ("Matches" if ok else "Value mismatch"),
            )
        except KeyError as e:
            emit(S, e.args[0])
        except (
            ValueError,
            TypeError,
            AttributeError,
            IndexError,
            ZeroDivisionError,
            OverflowError,
        ):
            emit(U, "Check syntax, units, ties or insufficient observations")
    return out

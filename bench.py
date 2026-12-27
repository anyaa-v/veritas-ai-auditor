from engine import *
import csv, json, time, statistics as st, pathlib, random

P = pathlib.Path
labels = [V, C, S, U]


def cases(name: str) -> list:
    with open("data/" + name + ".csv") as f:
        r = list(csv.DictReader(f))
    x = [int(a["units"]) for a in r]
    n = len(x)
    m = round(st.mean(x), 2)
    s = sum(x)
    m0 = sum(not a["cost"] for a in r)
    h = [st.mean(x[j : j + 8]) for j in range(0, n, 8)]
    e = sum(x[::2])
    return [
        (a, b, c, "easy" if i < 7 else "hard")
        for i, (a, b, c) in enumerate(
            [
                (f"Mean units is {m}", V, "mean"),
                (f"Sum units is {s+7}", C, "fabrication"),
                (f"Median units is {st.median(x)}", V, "median"),
                (f"Count rows is {n}", V, "count"),
                (f"Missing cost is {m0}", V, "missing"),
                (f"Count cost is {n}", C, "missing"),
                ("Mean profit is 100", S, "absent"),
                (f"Average units is {m}", V, "alias"),
                (f"Sum units where region=East is {e}", V, "scope"),
                (f"Sum units where region=East is {s}", C, "scope"),
                ("Share region=East is 50% | denominator: 7", C, "denominator"),
                (f"Mean units is {m} | used: sum units", C, "aggregation"),
                (f"Sum units where region=East is {e} | used: sum units", C, "filter"),
                (f"Mean units is {m} | used: mean cost", C, "column"),
                (
                    f"Sum units where year=2021 is {sum(x[:8])} | used: sum units where year=2022",
                    C,
                    "period",
                ),
                (f"Sum units is {s} | chart: {s+1}", C, "chart"),
                ("Cost causes units", S, "causality"),
                ("Units always increase worldwide", S, "generalization"),
                ("Sales look healthy", U, "vague"),
                ("Mean units where year=2030 is 0", U, "empty"),
                (f"Change units by year is {100*(h[-1]-h[0])/h[0]:.2f}%", V, "change"),
                (
                    f'Trend units by year is {"up" if h[-1]>h[0] else "down"}',
                    V,
                    "trend",
                ),
                (f"On average, units reached {m}", V, "paraphrase"),
                ("Higher costs drove demand", S, "implicit cause"),
                ("Mean units is about 50", U, "approximation"),
                (f"Total units is {s+10}", C, "alias"),
                (f"Sum units is {s} | chart: {s}", V, "chart"),
            ]
        )
    ]


def score(r: list) -> dict:
    mat = [
        [sum(a["gold"] == g and a["pred"] == p for a in r) for p in labels]
        for g in labels
    ]

    def div(a, b):
        return a / b if b else 0

    classes = {}
    for i, k in enumerate(labels):
        tp = mat[i][i]
        pos = sum(mat[i])
        pred = sum(row[i] for row in mat)
        classes[k] = dict(
            precision=div(tp, pred),
            recall=div(tp, pos),
            f1=div(2 * tp, pred + pos),
            FPR=div(pred - tp, len(r) - pos),
            FNR=div(pos - tp, pos),
        )
    dec = [a for a in r if a["pred"] in (V, C)]
    acc = lambda rows: div(sum(a["pred"] == a["gold"] for a in rows), len(rows))
    return dict(
        matrix=mat,
        classes=classes,
        macro=st.mean(x["f1"] for x in classes.values()),
        accuracy=acc(r),
        coverage=len(dec) / len(r),
        abstention=sum(a["pred"] == U for a in r) / len(r),
        selective=acc(dec),
        evidence=div(sum(a["trace"] for a in dec), len(dec)),
        ms=st.median(a["ms"] for a in r),
        categories={
            c: acc([a for a in r if a["family"] == c])
            for c in sorted(set(a["family"] for a in r))
        },
    )


def run():
    rows = []
    summary = {}
    for split, names in [
        ("dev", ["orders"]),
        ("calibration", ["visits"]),
        ("test", ["energy", "freight", "sales"]),
    ]:
        for mode in ["B2", "no_method", "no_adapt", "no_graph", "full"]:
            results = []
            for name in names:
                d = read(P("data/" + name + ".csv").read_text())
                for t, g, f, difficulty in cases(name):
                    start = time.perf_counter_ns()
                    if mode == "B2":
                        nums = re.findall(r"\d+(?:\.\d+)?", t)
                        pred = (
                            U
                            if not nums
                            else (
                                V
                                if float(nums[-1]) in d.select_dtypes("number").values
                                else C
                            )
                        )
                        a = {}
                    else:
                        a = audit(d, t, mode)[0]
                        pred = a["verdict"]
                    elapsed = (time.perf_counter_ns() - start) / 1e6
                    results.append(
                        dict(
                            split=split,
                            mode=mode,
                            dataset=name,
                            text=t,
                            gold=g,
                            pred=pred,
                            family=f,
                            difficulty=difficulty,
                            ms=elapsed,
                            trace=bool(
                                a.get("source")
                                and a.get("operation")
                                and a.get("rows")
                                and a.get("actual") is not None
                            ),
                            audit=a,
                        )
                    )
            rows.extend(results)
            if split == "test":
                summary[mode] = score(results)
                rng = random.Random(713)
                groups = [[a for a in results if a["dataset"] == n] for n in names]
                summary[mode]["accuracy_ci"] = np.percentile(
                    [
                        st.mean(
                            x["gold"] == x["pred"]
                            for group in rng.choices(groups, k=3)
                            for x in group
                        )
                        for _ in range(1000)
                    ],
                    [2.5, 97.5],
                ).tolist()
                print(
                    mode,
                    summary[mode]["macro"],
                    summary[mode]["accuracy"],
                    summary[mode]["matrix"],
                )
    P("results/raw.json").write_text(json.dumps(rows, indent=1))
    P("results/metrics.json").write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    run()

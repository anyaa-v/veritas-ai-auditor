from bench import *
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from collections import Counter

m = json.loads(P("results/metrics.json").read_text())
local = json.loads(P("results/local.json").read_text())
for k in ["B1", "B3"]:
    r = [x for x in local if x["mode"] == k]
    assert len(r) == 81
    m[k] = score(r)
P("results/metrics.json").write_text(json.dumps(m, indent=2))
for k, v in m.items():
    print(
        k,
        *[round(v[x], 4) for x in ["macro", "accuracy", "coverage", "selective", "ms"]],
        v.get("accuracy_ci")
    )
raw = json.loads(P("results/raw.json").read_text())
r = [a for a in raw if a["split"] == "test" and a["mode"] == "full"]
natural = []
for name in ["energy", "freight", "sales"]:
    gen, check = json.loads(P("results/" + name + ".json").read_text())
    d = read(P("data/" + name + ".csv").read_text())
    claims = audit(d, gen["response"])
    answers = check["response"].split()
    if [a["operation"] for a in claims] != ["mean", "sum", "missing"]:
        natural.append(dict(dataset=name, error="Malformed generation"))
        continue
    refs = [
        cases(name)[0][0].split()[-1],
        str(sum(map(int, d.units))),
        cases(name)[4][0].split()[-1],
    ]
    for a, y in zip(claims, refs):
        natural.append(
            dict(
                dataset=name,
                claim=a["text"],
                reference=y,
                gold=V if abs(float(a["expected"]) - float(y)) <= 0.005 else C,
                pred=a["verdict"],
                self_check=(
                    "invalid length" if len(answers) != 3 else answers[claims.index(a)]
                ),
            )
        )
P("results/natural.json").write_text(json.dumps(natural, indent=2))
print(natural)
plt.rcParams.update(
    {
        "font.size": 11,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "svg.fonttype": "none",
    }
)


def save(name, title):
    plt.title(title, loc="left", weight="bold", pad=18)
    plt.tight_layout()
    plt.savefig("figures/" + name + ".svg", bbox_inches="tight")
    plt.close()


def bars(name, title, d):
    plt.figure(figsize=(8, max(3, len(d) * 0.37 + 1)))
    b = plt.barh(
        list(d),
        list(d.values()),
        color=["#0c786d" if k == "full" else "#37638c" for k in d],
    )
    plt.bar_label(b, fmt="%.3f", padding=4)
    plt.xlim(0, max(d.values()) * 1.23)
    save(name, title)


bars(
    "comparison",
    "Four-class macro F1",
    {k: m[k]["macro"] for k in ["B1", "B2", "B3", "full"]},
)
bars(
    "ablation",
    "Macro F1 after component removal",
    {k: m[k]["macro"] for k in m if not k.startswith("B")},
)
bars(
    "runtime",
    "Median milliseconds per claim • model batches amortized",
    {k: v["ms"] for k, v in m.items()},
)
bars("categories", "Accuracy by controlled claim family", m["full"]["categories"])
bars(
    "failures",
    "Incorrect decisions by family",
    Counter(x["family"] for x in r if x["gold"] != x["pred"]),
)
plt.figure(figsize=(8, 5))
plt.imshow(m["full"]["matrix"], cmap="Blues")
for i, row in enumerate(m["full"]["matrix"]):
    for j, n in enumerate(row):
        plt.text(j, i, str(n), ha="center", color="white" if n > 15 else "black")
plt.xticks(range(4), labels, rotation=28, ha="right")
plt.yticks(range(4), labels)
plt.xlabel("Predicted")
plt.ylabel("Reference")
save("matrix", "VERITAS decisions • 81 cases")
plt.figure(figsize=(8, 5))
for i, (k, v) in enumerate(m.items()):
    plt.scatter(v["coverage"], v["selective"], s=60)
    plt.annotate(
        k,
        (v["coverage"], v["selective"]),
        xytext=(5, [-12, 5, 5, -15, 5, 6, -12][i]),
        textcoords="offset points",
    )
plt.xlim(0, 1.12)
plt.ylim(0, 1.1)
plt.xlabel("Decision coverage")
plt.ylabel("Accuracy on decided claims")
save("coverage", "Operating points by method")
a = r[8]["audit"]
for name, nodes in [
    (
        "architecture",
        [
            "CSV profile",
            "Claim parser",
            "Scope checks",
            "Reduction",
            "Consistency",
            "Verdict",
        ],
    ),
    (
        "graph",
        [
            "energy.csv",
            str(len(a["rows"])) + " East rows",
            "Sum units",
            str(a["actual"]),
            a["text"],
            a["verdict"],
        ],
    ),
]:
    plt.figure(figsize=(7, 5))
    plt.axis("off")
    for i, n in enumerate(nodes):
        y = 0.93 - i * 0.17
        plt.text(
            0.5,
            y,
            n,
            ha="center",
            va="center",
            bbox=dict(boxstyle="round,pad=.55", fc="#e0f4f1", ec="#087769"),
        )
        if i:
            plt.annotate(
                "", (0.5, y + 0.05), (0.5, y + 0.12), arrowprops=dict(arrowstyle="->")
            )
    save(
        name,
        (
            "Verification pipeline"
            if name == "architecture"
            else "Evidence trace • filtered sum"
        ),
    )

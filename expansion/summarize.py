from evaluate import *
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

p = Path("runs")
allrows = {
    f.stem: [json.loads(a) for a in f.read_text().splitlines()]
    for f in sorted(p.glob("E*.jsonl"))
}
pilot = json.loads(Path("../results/raw.json").read_text())
allrows["E001"] = [
    dict(gold=r["gold"], VERITAS=r["pred"], B2=b["pred"], family=r["family"])
    for r, b in zip(
        [x for x in pilot if x["split"] == "test" and x["mode"] == "full"],
        [x for x in pilot if x["split"] == "test" and x["mode"] == "B2"],
    )
    if r["text"] == b["text"]
]
assert len(allrows["E001"]) == 81
allrows["controlled"] = allrows["E002"] + allrows["E003"]
scores = {}
for code, rows in sorted(allrows.items()):
    scores[code] = {}
    for m in ["VERITAS", "B2"] + (["Qwen"] if code == "E005" else []):
        s = metrics(rows, m)
        s["by_family"] = {
            k: metrics([a for a in rows if a["family"] == k], m)
            for k in sorted(set(x["family"] for x in rows))
        }
        scores[code][m] = s
        print(
            code,
            m,
            s["correct"],
            s["n"],
            *[
                round(s[k], 4) if s[k] != None else "-"
                for k in [
                    "accuracy",
                    "macro_f1",
                    "coverage",
                    "selective",
                    "valid_fraction",
                ]
            ],
        )
(p / "metrics.json").write_text(json.dumps(scores, indent=2))
names = ["Pilot", "Retail", "Bikes", "Unseen wording", "Qwen prose", "TableBench*"]
plt.rcParams.update(
    {
        "svg.hashsalt": "veritas",
        "svg.fonttype": "none",
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)
fig, axes = plt.subplots(1, 2, figsize=(11, 5))
for ax, key, title in zip(
    axes, ["accuracy", "coverage"], ["Four-way accuracy", "Binary decision coverage"]
):
    for i, (method, color) in enumerate(
        [("VERITAS", "#087569"), ("B2", "#6b86a8"), ("Qwen", "#c4682b")]
    ):
        vals = [
            (j, s[method][key])
            for j, (code, s) in enumerate(sorted(scores.items())[:6])
            if method in s
        ]
        bars = ax.barh(
            [j + (i - 1) * 0.24 for j, v in vals],
            [v for j, v in vals],
            0.22,
            color=color,
            label=method,
        )
        ax.bar_label(bars, labels=[f"{v:.0%}" for j, v in vals], padding=3, fontsize=8)
    ax.set_yticks(range(6), names)
    ax.invert_yaxis()
    ax.set_xlim(0, 1.18)
    ax.set_title(title, loc="left", weight="bold")
fig.legend(
    *axes[0].get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False
)
fig.tight_layout(rect=(0, 0.09, 1, 1))
fig.savefig(p / "comparison.svg", metadata={"Date": None})
fig, axes = plt.subplots(2, 3, figsize=(11, 7))
for ax, name, (code, s) in zip(axes.flat, names, sorted(scores.items())):
    matrix = [r[:4] for r in s["VERITAS"]["confusion"]]
    ax.imshow(matrix, cmap="GnBu")
    for i, r in enumerate(matrix):
        for j, n in enumerate(r):
            ax.text(
                j,
                i,
                n,
                ha="center",
                va="center",
                color="white" if n > max(map(max, matrix)) * 0.63 else "black",
            )
    ax.set_xticks(range(4), ["V", "C", "S", "U"])
    ax.set_yticks(range(4), ["V", "C", "S", "U"])
    ax.set_title(name)
fig.suptitle("VERITAS • reference rows and predicted columns", weight="bold")
fig.tight_layout()
fig.savefig(p / "matrices.svg", metadata={"Date": None})

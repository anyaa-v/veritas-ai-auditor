from .reference import P
import json
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

plt.rcParams.update(
    {
        "svg.fonttype": "none",
        "svg.hashsalt": "v2",
        "axes.spines.right": False,
        "axes.spines.top": False,
        "font.size": 10,
        "text.color": "#19333d",
    }
)
s = json.loads((P / "runs/metrics.json").read_text())


def save(fig, name):
    path = P / "runs" / (name + ".svg")
    fig.savefig(path, metadata={"Date": None}, bbox_inches="tight")
    path.write_text("\n".join(x.rstrip() for x in path.read_text().splitlines()) + "\n")
    plt.close(fig)


names = ["Cell match", "V1", "Qwen judge", "Parse only", "Validated V2"]
colors = ["#91a5b4", "#435b75", "#c67b38", "#547cc0", "#087769"]
fig, axes = plt.subplots(2, 3, figsize=(13, 5.8), layout="constrained")
for row, code in enumerate(["E008", "E009"]):
    for ax, k, title in zip(
        axes[row],
        ["accuracy", "coverage", "false_verification_rate"],
        ["Accuracy", "Decision coverage", "False verification rate"],
    ):
        vals = [v[k] for v in s[code].values()]
        bars = ax.barh(names, vals, color=colors, height=0.62)
        ax.bar_label(bars, labels=[f"{x:.1%}" for x in vals], padding=3, fontsize=9)
        ax.invert_yaxis()
        ax.set_xlim(0, 1.22)
        ax.set_xticks([0, 0.5, 1])
        ax.xaxis.set_major_formatter(PercentFormatter(1))
        ax.set_title(code + "  /  " + title, loc="left", weight="bold")
save(fig, "methods")
v = s["E007"]
fig, ax = plt.subplots(figsize=(8, 3.5))
pairs = [
    (v["exact"], v["n"]),
    (v["validated_exact"], v["n"]),
    (v["correct_when_exact"], v["exact_computable"]),
    (v["oracle_correct"], v["computable"]),
]
bars = ax.barh(
    [
        "Exact interpretation",
        "Exact and accepted",
        "Execution after exact parse",
        "Execution from gold plan",
    ],
    [x / y if y else 0 for x, y in pairs],
    color=["#547cc0", "#087769", "#435b75", "#91a5b4"],
)
ax.bar_label(
    bars,
    labels=[
        f"{x}/{y}" if y else "Undefined (no exact computable plans)" for x, y in pairs
    ],
    padding=5,
)
ax.invert_yaxis()
ax.set_xlim(0, 1.2)
ax.xaxis.set_major_formatter(PercentFormatter(1))
ax.set_title("E007  /  Interpretation and execution", loc="left", weight="bold")
save(fig, "interpretation")

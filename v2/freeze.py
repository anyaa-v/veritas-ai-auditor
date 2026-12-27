"""Run from repository root. No engine or model imports."""

import csv, json, statistics as st, math, zipfile, io
from pathlib import Path

P = Path("v2/fixtures")


def build():
    data = []

    def add(ds, group, text, *plans):
        data.append(
            dict(
                id=f"g{len(data)+1:02}", dataset=ds, group=group, text=text, plans=plans
            )
        )

    def l(group, text, *plans):
        add("lab", group, text, *plans)

    def f(group, text, *plans):
        add("farm", group, text, *plans)

    # op, measure, second field or share category, filter, expected, unit, stated row denominator
    l(
        "delay",
        "At Delta, the average delay came to 17.33 minutes.",
        ["mean", "delay_min", "", "site=Delta", "17.33", "min", ""],
    )
    l(
        "delay",
        "Ridge had a mean waiting time of 28 minutes.",
        ["mean", "delay_min", "", "site=Ridge", "28", "min", ""],
    )
    l(
        "volume",
        "Across batches numbered 3 or higher, 209 tests were performed in total.",
        ["sum", "tests", "", "batch>=3", "209", "number", ""],
    )
    l(
        "volume",
        "Before batch 3 the combined test count reached 200.",
        ["sum", "tests", "", "batch<3", "200", "number", ""],
    )
    l(
        "missing",
        "One Delta record lacks a delay measurement.",
        ["missing", "delay_min", "", "site=Delta", "1", "number", ""],
    )
    l(
        "missing",
        "There were two blank entries in the delay column.",
        ["missing", "delay_min", "", "", "2", "number", ""],
    )
    l(
        "share",
        "Of the 8 records, 62.5% had pass status.",
        ["share", "status", "pass", "", "62.5", "percent", "8"],
    )
    l(
        "share",
        "Failures made up 37.5% of all records, using 7 as the denominator.",
        ["share", "status", "fail", "", "37.5", "percent", "7"],
    )
    l(
        "conditional",
        "Half of the Ridge records were marked fail.",
        ["share", "status", "fail", "site=Ridge", "50", "percent", ""],
    )
    l(
        "conditional",
        "Among Delta records, the pass rate was 50%.",
        ["share", "status", "pass", "site=Delta", "50", "percent", ""],
    )
    l(
        "rank",
        "Ridge led the sites in average errors.",
        ["top", "errors", "site", "", "Ridge", "number", ""],
    )
    l(
        "rank",
        "Delta recorded the highest mean number of tests per site.",
        ["top", "tests", "site", "", "Delta", "number", ""],
    )
    l(
        "compound",
        "At Delta the tests totaled 192 and the errors totaled 9.",
        ["sum", "tests", "", "site=Delta", "192", "number", ""],
        ["sum", "errors", "", "site=Delta", "9", "number", ""],
    )
    l(
        "compound",
        "For Ridge, average errors were 6.5 and total tests were 220.",
        ["mean", "errors", "", "site=Ridge", "6.5", "number", ""],
        ["sum", "tests", "", "site=Ridge", "220", "number", ""],
    )
    l("ambiguous", "The normal delay was 24 minutes.", ["ambiguous"])
    l("ambiguous", "The number was 30 for batch 1.", ["ambiguous"])
    l("inference", "Longer delays caused more errors.", ["unsupported"])
    l("inference", "The average staff salary was 900 dollars.", ["unsupported"])
    f(
        "middle",
        "For rye the median harvest weighed 18.5 kg.",
        ["median", "harvest_kg", "", "crop=rye", "18.5", "kg", ""],
    )
    f(
        "middle",
        "The 50th percentile of water use for oats was 170 litres.",
        ["median", "water_l", "", "crop=oats", "170", "l", ""],
    )
    f(
        "unit",
        "The entire harvest amounted to 174 litres.",
        ["sum", "harvest_kg", "", "", "174", "l", ""],
    )
    f(
        "unit",
        "Water use averaged 150 kilograms.",
        ["mean", "water_l", "", "", "150", "kg", ""],
    )
    f(
        "relationship",
        "The Pearson coefficient linking water use and harvest was 0.90.",
        ["correlation", "water_l", "harvest_kg", "", "0.90", "number", ""],
    )
    f(
        "relationship",
        "Harvest and water use had a Pearson correlation of 0.50.",
        ["correlation", "harvest_kg", "water_l", "", "0.50", "number", ""],
    )
    f(
        "plot",
        "Plot A used 390 litres of water altogether.",
        ["sum", "water_l", "", "plot=A", "390", "l", ""],
    )
    f(
        "plot",
        "The cumulative harvest from plot B was 70 kg.",
        ["sum", "harvest_kg", "", "plot=B", "70", "kg", ""],
    )
    f(
        "threshold",
        "There were 3 observations with water use above 160 litres.",
        ["count", "rows", "", "water_l>160", "3", "number", ""],
    )
    f(
        "threshold",
        "Four entries had harvests of at least 22 kg.",
        ["count", "rows", "", "harvest_kg>=22", "4", "number", ""],
    )
    f(
        "time",
        "Average harvest rose from the first week to the last.",
        ["trend", "harvest_kg", "week", "", "up", "number", ""],
    )
    f(
        "time",
        "Mean weekly water consumption decreased between the earliest and latest weeks.",
        ["trend", "water_l", "week", "", "down", "number", ""],
    )
    f(
        "direct",
        "Sum water_l where crop=rye is 550.",
        ["sum", "water_l", "", "crop=rye", "550", "l", ""],
    )
    f(
        "direct",
        "Mean harvest_kg where plot=C is 25.",
        ["mean", "harvest_kg", "", "plot=C", "25", "kg", ""],
    )
    return data


if __name__ == "__main__":
    (P / "heldout.json").write_text(json.dumps(build(), indent=2))
    with zipfile.ZipFile("expansion/cache/bikes.zip") as z:
        a = list(csv.DictReader(io.TextIOWrapper(z.open("day.csv"))))
    market = list(csv.DictReader(open("expansion/cache/market.csv")))
    for key, rows, cols in [
        ("rides1", a[90:97], ["dteday", "registered", "casual", "cnt"]),
        ("rides2", a[480:487], ["dteday", "registered", "casual", "cnt"]),
    ] + [
        (
            k,
            [
                x
                for x in market
                if x["country"] == k
                and x["cancel"] == "0"
                and 201102 <= int(x["period"]) <= 201108
            ],
            ["period", "units", "orders", "lines"],
        )
        for k in ["France", "Germany"]
    ]:
        with (P / (key + ".csv")).open("w") as h:
            w = csv.writer(h)
            w.writerow(cols)
            w.writerows([[x[c] for c in cols] for x in rows])

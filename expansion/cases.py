from natural import root, pd, ZipFile
import sqlite3, math, json, statistics as st, re

V, C, S, U = "VERIFIED CONTRADICTED UNSUPPORTED UNVERIFIABLE".split()


def corr(x, y):
    a = [v - st.mean(x) for v in x] if len(x) < 30 else [v - sum(x) / len(x) for v in x]
    b = [v - st.mean(y) for v in y] if len(y) < 30 else [v - sum(y) / len(y) for v in y]
    return sum(i * j for i, j in zip(a, b)) / math.sqrt(
        sum(i * i for i in a) * sum(i * i for i in b)
    )


def controlled(kind):
    bike = kind == "E003"
    d = (
        pd.read_csv(ZipFile(root / "bikes.zip").open("day.csv"))
        if bike
        else pd.read_csv(root / "market.csv")
    )
    db = sqlite3.connect(":memory:")
    d.to_sql("t", db, index=False)

    def scalar(sql):
        return db.execute(sql).fetchone()[0]

    items = []

    def add(family, question, text, gold, ref, query):
        items.append(
            dict(
                family=family,
                group=question,
                text=text,
                gold=gold,
                reference=ref,
                calculation=query,
            )
        )

    def pair(family, expr, sql, alt=None, method=None):
        y = scalar(sql)
        if alt is None:
            alt = round(y * 1.1 + 1, 2)
        if isinstance(y, (float, int)):
            assert abs(y - alt) > 0.005

        def fmt(v):
            return f"{v:.2f}" if isinstance(v, float) else str(v)

        add(family, expr, expr + " is " + fmt(y), V, y, sql)
        add(family, expr, expr + " is " + fmt(alt), C, y, sql)
        if method:
            add(family, expr, expr + " is " + fmt(y) + " | " + method, C, y, sql)

    if bike:
        for month in range(1, 13):
            k = ["cnt", "casual", "registered"][month % 3]
            where = f"mnth={month}"
            pair(
                "monthly mean",
                f"Mean {k} where {where}",
                f"select avg({k}) from t where {where}",
                scalar(f"select avg({k}) from t where {where} and yr=1"),
                f"used: sum {k} where {where}",
            )
            pair(
                "year comparison",
                f"Change cnt by yr where {where}",
                f"select 100.0*(avg(case when yr=1 then cnt end)/avg(case when yr=0 then cnt end)-1) from t where {where}",
            )
        for weather in (1, 2, 3):
            for k in ["casual", "registered", "cnt"]:
                w = f"weathersit={weather}"
                pair(
                    "weather",
                    f"Sum {k} where {w}",
                    f"select sum({k}) from t where {w}",
                    scalar(f"select sum({k}) from t where {w} and workingday=1"),
                )
                pair(
                    "weekday ranking",
                    f"Top {k} by weekday where {w}",
                    f"select weekday from t where {w} group by weekday order by avg({k}) desc limit 1",
                    scalar(
                        f"select weekday from t where {w} group by weekday order by avg({k}) asc limit 1"
                    ),
                )
        for x in ["temp", "atemp", "hum", "windspeed"]:
            for y in ["casual", "registered", "cnt"]:
                r = corr(d[x].tolist(), d[y].tolist())
                q = f"Correlation {x} {y}"
                for v, g in [(r, V), (-r, C)]:
                    assert abs(r) > 0.01
                    add(
                        "Pearson",
                        q,
                        f"{q} is {v:.2f}",
                        g,
                        r,
                        "centered dot product / norms",
                    )
                add(
                    "causal",
                    q,
                    f"{x} causes changes in {y}",
                    S,
                    None,
                    "Observational data cannot identify intervention effects",
                )
        for k in ["cnt", "registered", "casual"]:
            add(
                "ambiguous",
                k,
                f"{k} grew substantially",
                U,
                None,
                "No comparison window or threshold",
            )
    else:
        for country in [
            "United Kingdom",
            "France",
            "Germany",
            "Spain",
            "Netherlands",
            "Belgium",
            "Portugal",
            "Australia",
            "Switzerland",
            "Italy",
        ]:
            w = f"country={country} and cancel=0"
            scope = f"country='{country}'"
            for k in ["orders", "units", "revenue"]:
                q = f"select sum({k}) from t where {scope}"
                pair(
                    "cancellation filter",
                    f"Sum {k} where {w}",
                    q + " and cancel=0",
                    scalar(q),
                    f"used: sum {k} where country={country.lower()}",
                )
            q = f"select 100.0*sum(case when cancel=1 then orders else 0 end)/sum(orders) from t where {scope}"
            a = scalar(q)
            add(
                "invoice denominator",
                scope,
                f"Cancelled invoices represent {a:.2f}% of orders in {country}",
                V,
                a,
                q,
            )
            b = scalar(q.replace("orders", "lines"))
            if abs(b - a) > 0.01:
                add(
                    "invoice denominator",
                    scope,
                    f"Cancelled invoices represent {b:.2f}% of orders in {country}",
                    C,
                    a,
                    q,
                )
        for month in range(1, 12):
            p = 201100 + month
            for k in ["revenue", "orders"]:
                q = f"select country from t where period={p} and cancel=0 order by {k} desc limit 1"
                pair(
                    "market ranking",
                    f"Top {k} by country where period={p} and cancel=0",
                    q,
                    scalar(q + " offset 1"),
                )
            q = f"select sum(revenue) from t where period={p}"
            pair(
                "net value",
                f"Sum revenue where period={p}",
                q,
                scalar(q + " and cancel=0"),
            )
        for p in range(201101, 201111):
            sql = f"select 100.0*(sum(case when period={p+1} then revenue end)/sum(case when period={p} then revenue end)-1) from t"
            y = scalar(sql)
            q = f"Net revenue from {p} to {p+1}"
            for v, g in [(y, V), (-y, C)]:
                add("month change", q, f"{q} changed by {v:.2f}%", g, y, sql)
        for k in ["margin", "shippingtime", "taxrate", "profit"]:
            add(
                "missing measure",
                k,
                f"Mean {k} is 15",
                S,
                None,
                "No corresponding column",
            )
        add(
            "ambiguous",
            "sales",
            "Sales improved recently",
            U,
            None,
            "Undefined period and measure",
        )
    yield d, items


def transfer():
    d = pd.read_csv(ZipFile(root / "bikes.zip").open("day.csv"))
    items = []
    for season in range(1, 5):
        a = d[d.season == season]
        for k in ["casual", "registered", "cnt"]:
            x = a[k].tolist()
            mid = st.median(x)
            spread = max(x) - min(x)
            above = sum(i > mid for i in x)
            for family, template, v in [
                (
                    "terminology",
                    f"The midpoint (median) of {k} in season {season} was {{}}",
                    mid,
                ),
                (
                    "paraphrase",
                    f"In season {season}, the 50th percentile for {k} came to {{}}",
                    mid,
                ),
                (
                    "range",
                    f"Subtracting the lowest {k} from the peak in season {season} gives {{}}",
                    spread,
                ),
                (
                    "two stage",
                    f"In season {season}, {{}} days had {k} strictly above the within-season median",
                    above,
                ),
            ]:
                for n, g in [(v, V), (v + 3, C)]:
                    items.append(
                        dict(
                            group=f"{season}/{k}",
                            family=family,
                            text=template.format(n),
                            gold=g,
                            reference=v,
                            calculation=dict(
                                median=mid, minimum=min(x), maximum=max(x), above=above
                            ),
                        )
                    )
    yield d, items


def external():
    records = [json.loads(x) for x in (root / "mirror.jsonl").read_text().splitlines()]
    assert len(records) == 886
    for i, cols in {
        0: [2],
        3: [2],
        5: [6],
        8: [4],
        9: [7],
        636: [2, 3],
        638: [2, 3],
        639: [3, 4],
        641: [2, 4],
        642: [1, 4],
        643: [6, 5],
        52: [1, 2, 3],
        53: [1, 5],
        54: [1, 0],
        55: [1, 2, 3],
        56: [1, 2],
        58: [1, 3],
        59: [1, 2, 0],
    }.items():
        item = records[i]
        tab = item["table"]
        ans = item["answer"]
        keys = ["c" + str(j) for j in cols]
        data = {
            k: [str(row[j]).strip().rstrip("%").replace(",", "") for row in tab["data"]]
            for k, j in zip(keys, cols)
        }
        d = pd.DataFrame(data)
        rows = []

        def append(t, g, y):
            rows.append(
                dict(
                    group=item["id"],
                    family=item["qtype"],
                    question=item["question"],
                    official=ans,
                    text=t,
                    gold=g,
                    reference=y,
                    calculation=dict(
                        index=i,
                        fields={k: tab["columns"][j] for k, j in zip(keys, cols)},
                    ),
                )
            )

        if item["qtype"] == "FactChecking":
            match = d[d.c1.str.lower() == ans.lower()]
            assert len(match) == 1
            for k in keys[1:]:
                d[k] = pd.to_numeric(d[k], errors="coerce")
            values = {k: int(match[k].iloc[0]) for k in keys[1:]}
            assert all(str(v) in item["question"] for v in values.values())
            w = " and ".join(k + "=" + str(v) for k, v in values.items())
            for n in [1, 0]:
                append(f"Count rows where c1={ans} and {w} is {n}", V if n else C, 1)
        else:
            d = d.astype(float)
            if len(cols) == 1:
                y = st.mean(d.iloc[:, 0].tolist())
                q = "Mean " + keys[0]
            else:
                y = corr(*[d[k].tolist() for k in keys])
                q = "Correlation " + " ".join(keys)
            given = float(str(ans).split()[-1].rstrip("%"))
            for v in [given, given + 0.1 if len(cols) == 1 else -given]:
                append(f"{q} is {v:.6f}", V if abs(y - v) <= 0.005000001 else C, y)
        yield d, rows

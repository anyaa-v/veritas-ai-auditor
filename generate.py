import random, csv

for i, name in enumerate(["orders", "visits", "energy", "freight", "sales"]):
    rng = random.Random(713 + i)
    with open("data/" + name + ".csv", "w") as f:
        w = csv.writer(f)
        w.writerow(["year", "region", "units", "cost"])
        for j in range(24 + i * 2):
            w.writerow(
                [
                    2021 + j // 8,
                    ["East", "West"][j % 2],
                    rng.randrange(10, 100),
                    "" if j % 7 == 0 else rng.randrange(5, 60),
                ]
            )

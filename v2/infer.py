from .compiler import prompt, schema
from .local import P, saved, judge
from engine import read
import json

if __name__ == "__main__":
    for name in ["heldout", "natural"]:
        for row in json.loads((P / "fixtures" / (name + ".json")).read_text()):
            d = read((P / "fixtures" / (row["dataset"] + ".csv")).read_text())
            saved(
                P / "runs" / ("parse_" + row["id"] + ".json"),
                prompt(d, row["text"]),
                schema(d),
                750,
            )
    judge()

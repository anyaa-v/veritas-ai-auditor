import json, urllib.request
from pathlib import Path

P = Path(__file__).parent


def call(prompt: str, schema=None, limit=450) -> dict:
    body = dict(
        model="qwen3:8b",
        stream=False,
        think=False,
        prompt=prompt,
        options=dict(temperature=0, seed=713, num_ctx=4096, num_predict=limit),
    )
    if schema:
        body["format"] = schema
    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/generate",
        json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=240) as r:
        obj = json.load(r)
    return dict(
        request=body,
        **{
            k: obj.get(k)
            for k in [
                "response",
                "done_reason",
                "total_duration",
                "eval_count",
                "prompt_eval_count",
                "model",
            ]
        },
    )


def obj(fields):
    return dict(
        type="object",
        properties=fields,
        required=list(fields),
        additionalProperties=False,
    )


def saved(path, *args):
    if not path.exists():
        path.write_text(json.dumps(call(*args), indent=2))
    return json.loads(path.read_text())


def generate():
    for key in ["rides1", "rides2", "France", "Germany"]:
        csv = (P / "fixtures" / (key + ".csv")).read_text()
        _, a, b, c = csv.splitlines()[0].split(",")
        prompt = (
            f"""As a data analyst, write a short English briefing on the CSV below. Write four natural, standalone declarative sentences, one per line. No bullets, headings or commentary. Report in order the total {a}, the arithmetic average of {b}, the median of {c}, and the number of data rows. Give one numeric figure per sentence in digits, rounding to two decimal places as needed. Avoid dates and other numbers.\n"""
            + csv
        )
        saved(P / "reports" / "bare" / (key + ".json"), prompt, None, 240)
        prompt = (
            "Write a polished short narrative report in English prose for a manager. Each JSON field must be a complete standalone English sentence including the metric name and its value. Use digits, no other numbers or dates. Round to two decimals. Use varied natural wording.\n"
            + csv
        )
        schema = obj(
            {
                k: dict(type="string")
                for k in [
                    "sentence about the total " + a,
                    "sentence about the average " + b,
                    "sentence about the median " + c,
                    "sentence about the number of data rows",
                ]
            }
        )
        saved(P / "reports" / (key + ".json"), prompt, schema, 320)


def judge():
    for file in ["heldout", "natural"]:
        for row in json.loads((P / "fixtures" / (file + ".json")).read_text()):
            csv = (P / "fixtures" / (row["dataset"] + ".csv")).read_text()
            prompt = (
                """Check this claim against the CSV. VERIFIED if all claims are correct, CONTRADICTED for a wrong value or denominator, UNSUPPORTED for causal conclusions or absent evidence, UNVERIFIABLE for ambiguity or incompatible units. Use absolute tolerance 0.005.\n"""
                + csv
                + "\nClaim: "
                + row["text"]
            )
            schema = obj(
                {
                    "answer": dict(
                        type="string",
                        enum=[
                            "VERIFIED",
                            "CONTRADICTED",
                            "UNSUPPORTED",
                            "UNVERIFIABLE",
                        ],
                    )
                }
            )
            saved(P / "runs" / ("judge_" + row["id"] + ".json"), prompt, schema, 60)


if __name__ == "__main__":
    import sys

    if sys.argv[1] == "generate":
        generate()
    else:
        judge()

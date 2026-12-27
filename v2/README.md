# VERITAS V2 • semantic compilation

The original deterministic auditor is still the default. V2 adds a local language model between a statement and the V1 operation grammar. The model proposes operations. Python checks their structure and grounding, and the original engine reconstructs the result. The model cannot submit code or an executable query. A separate research baseline asks Qwen to judge claims directly. The dashboard never calls that judge.

## Using the dashboard

Start the existing app from the repository root with `python3 app.py`. The optional environment variable VERITAS_PORT changes the loopback port. With Ollama serving qwen3:8b on 127.0.0.1:11434, choose **Semantic · V2 with local Qwen3**, then Run audit. Enter a single statement per line. One line can contain multiple assertions. Inspect **Interpretation** for the original text, prompt, typed model response, validation outcome and canonical operation. Inspect Subset and Operation for zero-based row positions and intermediate arithmetic. Export JSON retains these records. On model failure the mode abstains. Switch back to Offline for the original grammar without Ollama.

The local model receives the user's statement, column names, numeric type indicators and up to ten distinct examples per text column. Avoid sensitive data, including identifying categories. Exports contain these examples and a preview. Use short single-token headers. Semantic mode accepts up to 12 lines, 600 characters per line, and 30 columns. The app serves one request at a time. Local inference can take minutes for a full report.

## Pipeline and limitations

1. A dynamic JSON schema enumerates header names and allowed operators. A response can contain one to six atoms with at most four conjunctive predicates each. No general Boolean language, joins or unrestricted expressions are supported.
2. Frozen Python data classes represent each atom and predicate. The safety layer permits known operators, safe identifiers, typed literals, finite simple decimals and observed categorical values. These checks remain active in both model-assisted arms.
3. V2 additionally checks units, explicit denominator statements, category and numeric grounding and selected ambiguity cues. Explicit share denominators are tested by V1 against the filtered population. The validator recognizes a small unit vocabulary and header suffixes. It does not convert units. An absent, ungrounded or unsafe interpretation can lead to abstention. A model can still choose a wrong but well-typed operation or omit a clause. No calibrated confidence model is assumed.
4. Canonical statements are assembled from validated fields and dispatched individually to engine.audit. The dashboard shows separate atoms. Research scoring instead compares the whole line to its reference. Dependencies across separate lines are not inferred by this mode. A top operation ranks group means. Change and trend compare endpoints. Correlation uses complete pairs. See the parent technical reference for definitions.
5. The evidence record ties the input hash to the interpretation, selected rows, operation, intermediate values, discrepancy and verdict. For compactness replay traces refer to the raw parse file by name. An oracle trace uses the human plan with safety checks only. It is never a competitor.

## Reproduce without model access

Run from the project root with the parent dependencies installed.

```sh
python3 -m unittest -v
python3 -m v2.evaluate
python3 -m v2.figures
```

The replay reads the stored model responses. It checks that semantic prompts and schemas still match. It recalculates the reference values using csv, arithmetic and statistics, runs V1 on the original inputs and proposed operations, and regenerates the summaries. No network access or previous full dataset downloads are needed. The optional dashboard smoke test uses Chrome and Playwright 1.49.1 with `python3 -m v2.browser`.

## Reproduce with new model calls

Use a separate checkout to keep the archived responses intact. Use the parent expansion instructions to populate expansion/cache first if rebuilding slices. Run `python3 -m v2.freeze` to rebuild the held-out manifest and time windows. Move the existing v2/reports and v2/runs directories aside in that checkout, then create empty v2/reports/bare and v2/runs directories. The inference tools reuse existing response files. Run these steps in order.

```sh
python3 -m v2.local generate
python3 -m v2.reference
python3 -m v2.infer
python3 -m v2.evaluate
python3 -m v2.figures
```

Review regenerated sentences against the intended operations before accepting any labels. The reference script expects one value per field and uses field order. Different model outputs may require fresh annotation. Inspect the saved requests for exact local settings. The installed model was qwen3:8b, short ID 500a1f067a9f, temperature 0, seed 713, thinking off. Inference reproducibility can vary by model build and runtime.

## Data and research design

[Protocol](protocol.md) and [frozen manifest](fixtures/heldout.json) were committed at 90c4a51 before the compiler. Lab and farm data are original synthetic examples. Groups share rows and related operations. E007 and E008 reuse inputs for a paired diagnostic, not two independent tests. No E004 case is rescored. These are author-created fixtures, not blinded external annotations. Four E009 reports use disjoint time windows from the earlier six-row report prompts. The underlying source tables also appeared in earlier work. The France and Germany windows use different countries and the same seven calendar months. The report prompts request particular statistics and JSON sentence slots constrain the prose. This measures interpretation of supplied sentences, not automatic segmentation of unrestricted documents.

Derived data credit goes to D. Chen, [UCI Online Retail](https://doi.org/10.24432/C5BW33), and H. Fanaee-T, [UCI Bike Sharing](https://archive.ics.uci.edu/dataset/275/bike-sharing-dataset), both [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [upstream transformations and sources](../expansion/README.md). Bike records describe rentals. When the generation says “users” the annotation follows the requested rental count column, not unique individuals. Retail windows contain monthly units, distinct invoices and line counts for non-C invoices. One row is one country-month. Two seven-day bike slices start at zero-based daily offsets 90 and 480. No customer identifiers are included.

## Reading the metrics

The interpreter receives no full numeric rows. The judge sees all CSV rows and the original statement. Both deterministic arms use the same CSV. The B2 baseline compares the final unsigned numerical token with numeric cells. The parser-only arm removes semantic validation but retains the same model response, safety constraints and deterministic executor. Grounding, inferred operations and unsupported/ambiguous routes can all be wrong.

Exact interpretation compares all ordered atoms to manually annotated plans, with numeric and case normalization and symmetric correlation ordering. Rejection is counted separately. Oracle computation is evaluated only on binary-reference cases. Calculation evidence requires every atom's operation, ordered variables (unordered for Pearson), selected rows, reconstructed value, verdict, source presence and share denominator to agree. This is a task-specific trace check, not a proof of every reasoning step. Coverage means V or C. Abstention means U only, so unsupported decisions are outside both. Selective accuracy and evidence correctness are conditional on binary decisions. False verification rate divides false V by all non-V references. False discovery divides false V by predicted V. Undefined ratios are null. Macro F1 averages four classes with zero for absent labels. E009 has two reference classes and therefore a ceiling of 0.5. Descriptive results only.

## Results and failure analysis

**The evaluated V2 did not solve linguistic generalization.** Validation prevented some false verifications and rejected many usable interpretations. The deterministic engine remained reliable when supplied with a correct plan on this test. V2 remains opt-in for research.

### E007 • semantic interpretation

Only 1 of 32 ordered plans matched the reference exactly. That one plan captured an intentionally incompatible unit and validation correctly rejected it. Thus zero exact plans passed validation. Only two plans passed all checks. Neither was exact. For 26 items with a binary reference, the original engine reconstructed all 26 from human plans. Zero computable items had an exact model plan, so conditional execution accuracy after exact interpretation is undefined. The other six items involved ambiguity, incompatible units or absent evidence.

![Interpretation and execution](runs/interpretation.svg)

In 17 of 32 cases, the mandatory type check rejected an unexpected second argument. For g01 the model supplied the grouping field site both as a filter and as a second argument to a unary mean. This JSON satisfied the generation schema but violated the operation signature. No post-hoc repair was applied. The two compound statements also failed the type check. For g15, the model interpreted “normal” as an arithmetic mean. The observed mean happened to be 24, and the auditor incorrectly verified an ambiguous claim. In g21 it selected water instead of harvest and returned a contradiction instead of recognizing incompatible units. Schema validity does not establish semantic fidelity.

### E008 • new claim groups

32 statements, 16 related groups, 13 verified, 13 contradicted, four unverifiable and two unsupported. The full arm's two correct classifications were abstentions. Both binary decisions were wrong. A constant UNVERIFIABLE prediction would get 4/32. The judge had the highest observed accuracy, with eight false verifications. None of these results supports general superiority.

| Method | Correct | Macro F1 | V/C calls | U calls | False V / 19 non-V | Correct evidence / V or C |
|---|---:|---:|---:|---:|---:|---:|
| Numeric lookup | 13/32 | .240 | 24 | 8 | 2 | — |
| V1 | 7/32 | .299 | 2 | 29 | 0 | 2/2 |
| Qwen judge | 15/32 | .311 | 24 | 1 | 8 | — |
| Semantic parser + executor | 8/32 | .204 | 12 | 20 | 2 | 3/12 |
| Validated V2 | 2/32 | .029 | 2 | 30 | 1 | 0/2 |

### E009 • additional generated reports

The first four attempts produced only numbers, so 4/4 failed the prose requirement. All four replacement completions yielded sentences, with 16/16 scored. The fixed schema and guided questions limit free-form generalization. No invalid judge outputs occurred across E008 or E009.

| Method | Correct | Macro F1 | V/C calls | U calls | False V / 14 non-V | Correct evidence / V or C |
|---|---:|---:|---:|---:|---:|---:|
| Numeric lookup | 5/16 | .119 | 16 | 0 | 9 | — |
| V1 | 0/16 | .000 | 0 | 16 | 0 | undefined |
| Qwen judge | 4/16 | .125 | 16 | 0 | 12 | — |
| Semantic parser + executor | 12/16 | .458 | 12 | 4 | 0 | 6/12 |
| Validated V2 | 9/16 | .196 | 9 | 7 | 0 | 5/9 |

All nine V2 decisions were contradictions. The other seven claims received U, including both correct row counts. No prediction was VERIFIED. Zero false verifications therefore provide no estimate of precision among positive verifications. Always predicting contradiction would get 14/16. The two assisted arms used identical model outputs. Validation reduced coverage from 75% to 56.25% without increasing the number of correct traces. In n01, the model counted seven non-null values rather than summing 13,846 registrations. Both calculations contradict 12,658, but only the sum answers the question. Three other right verdicts also used wrong operations or columns. A correct verdict alone can conceal an invalid analysis.

![End-to-end methods](runs/methods.svg)

[Full metrics](runs/metrics.json) include class supports, precision, recall, selective accuracy and both false verification denominators. [E008 case records](runs/E008.jsonl) and [E009 case records](runs/E009.jsonl) link to parse files by ID. The corresponding judge files use the same ID. The retained bare outputs have positional diagnostics only. They were excluded from sentence scoring and were never silently rewritten.

Do not reuse these exposed cases for future claims of held-out improvement. A subsequent study would need a separate development set, independently authored test questions and a wider range of model-generated correct statements.

# External evaluation • review draft

The [protocol](protocol.md) precedes scoring. All runs import the frozen pilot engine. E001 remains in the parent directory. The dashboard still displays E001 only. The phase-two scripts run from this directory. No experimental data are uploaded to an external model.

## Reproduction

Use Python 3.9.6 and the parent requirements plus openpyxl 3.1.5. Run these commands from expansion.

```sh
python3 -m pip install -r ../requirements.txt openpyxl==3.1.5
python3 fetch.py
python3 prepare.py
python3 evaluate.py
python3 summarize.py
python3 tests.py
```

To repeat local inference, start Ollama with qwen3:8b (observed model ID 500a1f067a9f). In a separate checkout run python3 natural.py bike and python3 natural.py retail after preparation. These replace the four recorded responses. Inspect every sentence against its requested statistic before rescoring. The labels apply to the archived prose. The evaluator expects four unambiguous numbers in the requested order and fails closed on unexpected layouts. Do not assume a regenerated report has the same meaning. Repeating inference may change the outputs.

## Data and transformations

* D. Chen (2015), [Online Retail](https://doi.org/10.24432/C5BW33), UCI, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Aggregate invoice lines into country, calendar month and C-prefixed cancellation status before passing the table to the pilot. Revenue in GBP is signed quantity times unit price, including zero-price lines, adjustments and cancellations. No deduplication, customer filters or tax inference. Count distinct invoice IDs within cells. Summed order counts measure invoice occurrences across cells. Do not assume non-C invoices are all positive sales. December 2011 is incomplete. Comparisons use January through November 2011. Rankings use one observation per country in the chosen month and cancellation stratum. Both methods receive prepared tables. Neither reconstructs invoice lines.
* H. Fanaee-T, [Bike Sharing](https://archive.ics.uci.edu/dataset/275/bike-sharing-dataset), UCI, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Use all 731 daily observations in day.csv. Year 0 is 2011 and year 1 is 2012. Weather and season codes remain as supplied. Compare daily means for the same month across years. Pearson coefficients describe associations only.
* [TableBench authors](https://tablebench.github.io/), [test data](https://huggingface.co/datasets/Multilingual-Multimodal-NLP/TableBench/tree/main), Apache 2.0. The primary host timed out so this run used hf-mirror.com. Check sources.json for exact bytes. Only derived task records and selected question excerpts are stored. Source tables stay local. See the [Apache license](https://www.apache.org/licenses/LICENSE-2.0). The project MIT license does not override source licenses.

## What each task measures

E002 and E003 test controlled transfer, including matched alternatives from missing predicates, group totals in place of averages, wrong ranking, swapped signs, denominator changes and explicit method disagreements. The deterministic alternative for some numeric cases is 1.1 times the answer plus one. Labels come from SQLite queries, explicit statistical arithmetic and stipulated evidence requirements. The engine computes with pandas. Numerical evidence is prepared once and shared, so an upstream preparation error can affect both sides.

E004 holds out four new wording patterns over 12 season and measure combinations. It has paired correct and perturbed claims for a median synonym, a percentile paraphrase, a range and a count above a computed median. The first two express the same question. They remain grouped. All transfer data are evaluation only. No development split is carved from them. E001 shares canonical operators with E002 and E003 by design. E004 uses new combinations and phrasing, not a new domain. The parser receives original sentences without a rewriting aid.

E005 prompts specify the statistics and order while Qwen chooses the wording and values. Each report covers six consecutive observations. The comparison uses the same rows and fields for all methods. The analyst and self-checker use independent local calls with the report passed back to the same model. The self-checker sees numbered sentences and a four-verdict JSON schema. The auditor and cell baseline receive one original line per task. Segmentation is supplied. The gold calculations are sum, arithmetic mean, maximum and last minus first. No injected perturbations enter this stratum. Small windows and explicit instructions constrain naturalness. The underlying sources overlap E002 and E003, but no report serves as a development example.

E006 is a manually mapped diagnostic subset of 18 questions from 886 records. The mapping in cases.py records zero-based column indices. Five NumericalReasoning questions become means. Six DataAnalysis questions become Pearson coefficients, dropping significance and interpretation. Seven FactChecking answers become a count of rows matching the named nation and the attributes in the question. Percent strings become percentage points. Each answer is checked against the selected cells and paired with a changed number, reversed coefficient sign or zero match count. Original IDs, questions, answers and column mappings are retained. Selection favors simple numeric columns and clean matches. The conversion gives the operation and scope away. No score here is comparable to the official TableBench QA leaderboard.

## Scoring

The pilot B2 searches numeric cells for the final unsigned number, ignoring signs and operation semantics. No number means abstention. VERITAS receives the same evidence with the frozen grammar. A C overrides a mixed clause set, unanimous results stand, and other mixtures become U. Qwen checks only its own reports. No method receives gold verdicts. Methods see explicit calculation metadata where supplied. E006 conversions include candidate answers as part of the claim.

In runs/metrics.json each confusion matrix has reference rows and predicted columns ordered VERIFIED, CONTRADICTED, UNSUPPORTED, UNVERIFIABLE, with an extra invalid prediction column. Coverage is the fraction called V or C. Selective accuracy is null if no binary calls were made. Invalid self-check outputs count against accuracy. Macro F1 averages all four labels with zero for absent classes, preserving pilot scoring. A V/C-only set therefore has a maximum of 0.50. Compare methods within strata. Families, matched pairs and repeated tables are dependent. No inference to a population of independent claims is warranted.

## Observed results

| Stratum | Correct | Four-class macro F1 | Decision coverage | Selective accuracy |
|---|---:|---:|---:|---:|
| E001 synthetic pilot | 75/81 | .889 | 70.4% | 100% |
| E002 retail | 161/201 | .703 | 77.6% | 100% |
| E003 bikes | 135/135 | 1.000 | 88.9% | 100% |
| E002 + E003 controlled | 296/336 | .757 | 82.1% | 100% |
| E004 structural transfer | 0/96 | .000 | 0% | undefined |
| E005 Qwen reports | 6/16 | .167 | 37.5% | 100% |
| E006 converted TableBench | 36/36 | .500 | 100% | 100% |

![Method comparisons](runs/comparison.svg)

The asterisk marks converted questions. [Confusion matrices](runs/matrices.svg) and [full metrics by class and family](runs/metrics.json) accompany the 484 new claims. The controlled total is a subtotal. The pilot is excluded from the expansion count.

**Retail.** The 541,909 lines sum to 5,176,450 units and GBP 9,747,747.934. Summing grouped invoice counts gives 25,900, matching the raw distinct count. All 40 errors were abstentions, split equally between cancellation percentages and adjacent-month changes. The engine cannot reconstruct those phrases. A high selective accuracy hides this failure. Country rankings are easy because the UK dominates the selected months.

**Transport and language.** All 135 bike decisions matched the rubric, including explicit causal wording. This reflects controlled language and supplied method declarations. The 96 transfer variants span only 12 groups. All elicited abstention, even the single-step median paraphrases. Failure starts at parsing. This design cannot distinguish downstream arithmetic failure from the missing parse. The cell baseline scored 52/96, close to guessing on balanced pairs. Additional blinded wording and independent annotators are needed.

**Natural errors.** Four reports yielded 12 wrong numbers and four correct maxima. VERITAS flagged six errors and abstained on six errors and all four correct claims. Unsupported maximum and endpoint-change phrasing accounted for eight abstentions. Thousands separators blocked two more reductions. For example the first bike report gave 9,853 rides against 7,903. Qwen endorsed that error. All four schema-constrained responses had four valid keys (0/16 invalid). Qwen issued 14 binary decisions and two unsupported labels, with 6/16 correct overall and 6/14 correct among decisions. It accepted eight wrong numbers. VERITAS also got 6/16 correct, but made only six binary decisions. B2 got 15/16 by exploiting this sample's structure. Three correct maxima appeared as literal cells while the errors did not match. Commas broke the fourth maximum. Predicting contradiction everywhere would already score 12/16. These reports provide little evidence about arbitrary analytical writing.

**External validity.** All 18 reference answers agreed with independent arithmetic or matching. The 18 counterclaims test opposite labels on the same questions. A perfect score after human mapping says nothing about autonomous interpretation of the original questions. No held-out cases were used to revise the auditor. No significance tests or pooled headline across the five distinct designs are justified.

## Audit files

Each runs/E00*.jsonl line contains the original claim, group, reference, gold label, predictions and engine trace. Row lists are compacted to counts. Recreate them from the identified evidence table and filters with engine.audit. The four top-level report JSON files contain exact prompts, outputs, generation settings and runtime. The early protocol and run history are retained in Git.

# An Auditable AI Agent for Detecting Hallucinations in LLM-Generated Data Analysis

Experimental report draft · Topics in New Software Technology

## Question and related work

Can a constrained auditor distinguish an incorrect result from an unsupported inference while leaving a reproducible record? [TabFact, Chen et al., 2019 preprint](https://arxiv.org/abs/1909.02164) frames table verification as entailment or refutation. [FActScore, Min et al., EMNLP 2023](https://aclanthology.org/2023.emnlp-main.741/) motivates evaluating individual facts. [PAL, Gao et al., 2022 preprint](https://arxiv.org/abs/2211.10435) delegates computation to an interpreter. [Data Interpreter, Findings of ACL 2025](https://aclanthology.org/2025.findings-acl.1016/) studies agent-based analysis. VERITAS audits the downstream report with a finite operation vocabulary. Its source and transformation records draw on the entity and activity distinction in [W3C PROV-DM, 2013](https://www.w3.org/TR/prov-dm/). The graph is application-specific.

The contribution is a testable combination of four-way decisions, declared-method checks and replayable evidence. The experiment isolates cases where a correct number masks a wrong method. It makes no priority claim.

## Protocol

Orders supplied development examples and visits supplied calibration checks at a fixed two-decimal tolerance. No parameter search was performed. Energy, freight and sales use separate random seeds and 28, 30 and 32 rows. Each table receives 27 templates. The split isolates tables but shares schema, vocabulary and templates. Evaluation is internal and the author knew the template families. Reference calculations use csv, Python arithmetic and statistics separately from the pandas auditor. Labels for unsupported and ambiguous claims follow the specified rubric. Incorrect methods, changed values and mismatched charts are controlled interventions. No model responses enter this set as claims.

B2 looks for the last numeric token in numeric cells and abstains without a number. This intentionally weak comparator cannot reconstruct aggregates. B1 in the controlled files is a Qwen3 8B judge given the CSV and numbered statements. B3 adds pandas summaries. Both use constrained JSON, temperature zero and seed 713. Neither sees labels. True self-review is reported separately. No training was performed.

| Method | Macro F1 | Accuracy | Decision coverage | Selective accuracy |
|---|---:|---:|---:|---:|
| Cell matching | .242 | .358 | .815 | .394 |
| Qwen judge | .506 | .556 | .679 | .636 |
| Qwen with summaries | .503 | .593 | .728 | .695 |
| Without method checks | .604 | .667 | .704 | .737 |
| Without alias retry | .823 | .852 | .630 | 1.000 |
| Without consistency checks | .864 | .889 | .704 | .947 |
| VERITAS | .889 | .926 | .704 | 1.000 |

## Interpretation

VERITAS verified 27 claims, contradicted 30, marked nine unsupported and abstained on 15. All 57 binary decisions agreed with the reference. All had a source, row selection, operation and result. This completeness measure checks presence only. Coverage excludes both nonbinary classes. Per-class precision, recall, F1 and one-versus-rest error rates appear in metrics.json. Matrix order is VERIFIED, CONTRADICTED, UNSUPPORTED, UNVERIFIABLE with reference rows. Undefined rates use zero.

Removing method checks lost 21 correct classifications, including causal statements and plausible values supported by incorrect methods. Removing retry lost six. Disabling consistency checks lost three chart cases. Single-clause tests do not isolate cross-sentence dependencies. The full system missed every instance of “On average, units reached …” and “Higher costs drove demand”. The parser abstained on both, losing three true statements and three unsupported inferences. A follow-up should use independently authored reports, new schemas and blinded annotations.

The 95% percentile bootstrap over three whole tables with 1,000 resamples collapses to 92.59% at both ends for VERITAS because the same two templates failed on each table. This gives no useful population uncertainty estimate. Model latency includes local inference amortized over 27 claims. Engine latency excludes CSV parsing and UI overhead. Hardware and cache effects preclude a general speed claim.

## Naturally generated reports

Qwen produced two parseable three-line reports and one malformed response. All six parseable claims were wrong and all six were contradicted. For example, energy had 1,537 units against a reported 1,113. Both corresponding self-reviews returned too many verdicts. Assigning labels by truncation would conceal a protocol failure. No valid self-review accuracy is available. The tiny error-only sample cannot establish specificity.

## Conclusion

Explicit scope and computation helped on these fixtures. The largest observed gap came from removing method checks. The fixtures favor the supported grammar and supplied annotations. Further assessment needs real heterogeneous datasets and an independent test author before any deployment claim.

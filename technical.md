# Technical reference

![Architecture](figures/architecture.svg)

POST /audit accepts application/json with csv and report strings. A successful response contains profile and claims. Invalid requests return an error. The input budget is 1.5 MB, 50,000 rows, 100 columns and 5,000 report characters. Use well-formed rectangular data. pandas infers types and NA markers, so inspect identifiers, missing codes and duplicates first. No uploaded code, SQL or expressions are executed. A SHA-256 fingerprint identifies the UTF-8 input. Row offsets exclude the header and start at zero.

## Controlled English

Use one clause per line or separate clauses with semicolons. Some conjunctions split when followed by another operation. Use single-token headers. Each clause has an operation, arguments, optional where predicates joined by and, then is, was, equals or = followed by a value. Predicates support = != < > <= >=. Text comparisons ignore case.

| Example | Definition |
|---|---|
| Count rows is 24 | Filtered population |
| Count cost is 20 | Non-null observations |
| Missing cost is 4 | Null count |
| Share region=East is 50% | Matching rows divided by all filtered rows |
| Average units where year=2021 is 45 | Mean of observed values. Median, sum and total also work |
| Top units by region is East | Unique highest group mean |
| Change units by year is 20% | Last minus first group mean divided by first, in numeric key order |
| Trend units by year is up | Endpoint direction, not a fitted slope |
| Correlation units cost is 0.4 | Pairwise complete Pearson correlation |
| Ratio units cost is 2 | Ratio of paired means |
| Difference units cost is 3 | First paired mean minus second |

Append a pipe and a declared method such as `| used: sum units`, `| denominator: 24` for shares or `| chart: 120` for numeric chart data. Method matching is textual. Supply normalized wording. No method can be inferred from a wrong answer alone. Chart images are outside scope.

## Controller and provenance

The parser dispatches only named operations. It retries average and total as mean and sum. Numeric tolerance is absolute 0.005, including percentage points. VERIFIED requires agreement. CONTRADICTED includes incompatible declared methods or chart annotations. UNSUPPORTED covers absent columns and explicit causal or population overreach. UNVERIFIABLE requests clarification for unknown syntax, empty selections, tied rankings or undefined statistics. Severity is a presentation rule.

![Example](figures/graph.svg)

The claim record stores a path through source, filtered row IDs, operation, intermediate values, claim and verdict. The UI expands individual nodes. Dependencies refer to earlier matching verified claims, including conflicts. Arbitrary references across sentences, joint inference, multiple tables and general reasoning over charts are outside this implementation. The profile flags complications for human review. It does not repair data.

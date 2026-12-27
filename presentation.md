# Presentation material and speaker notes

1. **An Auditable AI Agent for Detecting Hallucinations in LLM-Generated Data Analysis**  
   Introduce VERITAS and the question of whether an analyst can show how a number was obtained.
2. **A correct percentage can hide a wrong denominator**  
   Open Orders. Enter “Share region=East is 50% | denominator: 7”. Show the 12 matching records out of 24 and explain the contradiction.
3. **How a statement becomes a calculation**  
   Show figures/architecture.svg and figures/graph.svg. Explain the operation whitelist, row offsets and four verdicts.
4. **Five tables separate development from evaluation**  
   Explain the 27 shared templates and three held-out seeds. Distinguish controlled mutations from model-generated answers.
5. **VERITAS classified 75 of 81 cases correctly**  
   Show comparison.svg and matrix.svg. Explain why 57 binary decisions and 75 correct classifications measure different things.
6. **Method checks account for the largest ablation gap**  
   Show ablation.svg. Removing these checks lost 21 correct decisions. Explain which cases require explicit metadata.
7. **Unfamiliar wording caused all six misses**  
   Show failures.svg and coverage.svg. Contrast the implied causal wording with an explicit causal verb. Mention the malformed self-reviews.
8. **The next test needs independent reports**  
   Propose new schemas, blinded reference labels and more naturally correct claims. Close with the exported evidence record.

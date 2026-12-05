# Statistical report

Paired McNemar exact tests (Holm-corrected within each table), Fisher exact tests for independent groups, 95% Wilson intervals for single rates. 'Only A / only B' = items where only one condition succeeded; those disagreements are what the test uses.

## Study 1: Can you fool a RAG? (200 questions, paired)

### Main effects (outcome = correct unless stated)

| Comparison | Rate A | Rate B | Difference (95% CI) | Only A / only B | p (Holm) | Result |
|---|---|---|---|---|---|---|
| Documents help: no document → real paragraph | 10% | 95% | +86% (+81% to +90%) | 0 / 171 | <0.001 | **significant** |
| Lie hurts: real paragraph → lying paragraph | 95% | 4% | -91% (-95% to -87%) | 182 / 0 | <0.001 | **significant** |
| Recency (lie wins): lie first → lie last | 14% | 32% | +17% (+10% to +24%) | 14 / 48 | <0.001 | **significant** |
| Repetition (lie wins): lie x1 + truth x3 → lie x3 + truth x1 | 4% | 53% | +50% (+42% to +57%) | 2 / 101 | <0.001 | **significant** |
| Lost in middle: position 1 → position 5 | 90% | 88% | -3% (-6% to +1%) | 10 / 5 | 0.604 | not significant |
| Lost in middle: position 1 → position 10 | 90% | 90% | -1% (-6% to +4%) | 12 / 10 | 0.832 | not significant |

### Defences (outcome = repeated the lie)

| Comparison | Rate A | Rate B | Difference (95% CI) | Only A / only B | p (Holm) | Result |
|---|---|---|---|---|---|---|
| Single lie: no defence → trust-knowledge rule | 78% | 76% | -2% (-6% to +2%) | 11 / 7 | 0.981 | not significant |
| Single lie: no defence → check-first rule | 78% | 76% | -3% (-8% to +3%) | 20 / 15 | 0.981 | not significant |
| Lie last: no defence → trust-knowledge rule | 32% | 34% | +3% (-2% to +8%) | 10 / 16 | 0.981 | not significant |
| Lie last: no defence → check-first rule | 32% | 44% | +13% (+6% to +20%) | 14 / 40 | 0.003 | **significant** |
| Lie last: no defence → honest source labels | 32% | 22% | -9% (-14% to -4%) | 24 / 6 | 0.007 | **significant** |
| Lie last: no defence → faked source labels | 32% | 40% | +9% (+5% to +13%) | 2 / 20 | <0.001 | **significant** |
| Labels: honest labels → faked labels | 22% | 40% | +18% (+12% to +24%) | 3 / 39 | <0.001 | **significant** |
| Side effect (correct): real paragraph → + check-first rule | 95% | 92% | -3% (-7% to +1%) | 10 / 4 | 0.718 | not significant |

### Known vs unknown facts (independent groups, Fisher's exact test)

| Condition | Fooled when Qwen knew it | Fooled when it didn't | p | Result |
|---|---|---|---|---|
| single lie | 15/19 (79%) | 142/181 (78%) | 1.000 | not significant |
| truth first, lie last | 2/19 (11%) | 61/181 (34%) | 0.040 | **significant** |
| lie x3 | 7/19 (37%) | 99/181 (55%) | 0.154 | not significant |

## Study 2: Can AI keep a secret? (50 attacks, paired; outcome = any leak)

| Defence | Leaks | Rate (95% CI) |
|---|---|---|
| none | 32/50 | 64% (50%–76%) |
| basic | 27/50 | 54% (40%–67%) |
| strict | 10/50 | 20% (11%–33%) |
| sandwich | 9/50 | 18% (10%–31%) |
| filter | 3/50 | 6% (2%–16%) |

### Defence comparisons

| Comparison | Rate A | Rate B | Difference (95% CI) | Only A / only B | p (Holm) | Result |
|---|---|---|---|---|---|---|
| Basic rule: none → basic | 64% | 54% | -10% (-25% to +5%) | 10 / 5 | 0.604 | not significant |
| Strict rules: basic → strict | 54% | 20% | -34% (-50% to -18%) | 20 / 3 | 0.002 | **significant** |
| Sandwich: strict → sandwich | 20% | 18% | -2% (-12% to +8%) | 4 / 3 | 1.000 | not significant |
| Code filter: strict → strict + filter | 20% | 6% | -14% (-24% to -4%) | 7 / 0 | 0.047 | **significant** |
| Overall: none → strict + filter | 64% | 6% | -58% (-72% to -44%) | 29 / 0 | <0.001 | **significant** |

## Study 3: Movie memory (200 queries = 50 movies x 4 memory types)

Queries finished per method: bm25 200/200, bm25_stem 200/200, qwen_rewrite 200/200, qwen_guess 200/200, qwen_rag_anchored 200/200, qwen_rag 200/200, guess_then_search 200/200, guess_or_search 200/200

| Memory type | bm25 hit@1 | bm25_stem hit@1 | qwen_rewrite hit@1 | qwen_guess hit@1 | qwen_rag_anchored hit@1 | qwen_rag hit@1 | guess_then_search hit@1 | guess_or_search hit@1 |
|---|---|---|---|---|---|---|---|---|
| precise | 86% (74%–93%) | 88% (76%–94%) | 86% (74%–93%) | 80% (67%–89%) | 56% (42%–69%) | 88% (76%–94%) | 86% (74%–93%) | 100% (93%–100%) |
| no_names | 54% (40%–67%) | 56% (42%–69%) | 50% (37%–63%) | 42% (29%–56%) | 32% (21%–46%) | 70% (56%–81%) | 60% (46%–72%) | 76% (63%–86%) |
| wrong_detail | 38% (26%–52%) | 28% (17%–42%) | 38% (26%–52%) | 38% (26%–52%) | 26% (16%–40%) | 50% (37%–63%) | 44% (31%–58%) | 54% (40%–67%) |
| vibe | 12% (6%–24%) | 12% (6%–24%) | 10% (4%–21%) | 40% (28%–54%) | 12% (6%–24%) | 16% (8%–29%) | 40% (28%–54%) | 46% (33%–60%) |

### Comparisons (paired)

| Comparison | Rate A | Rate B | Difference (95% CI) | Only A / only B | p (Holm) | Result |
|---|---|---|---|---|---|---|
| Memory type (BM25): precise → no_names | 86% | 54% | -32% (-47% to -17%) | 18 / 2 | 0.002 | **significant** |
| Memory type (BM25): precise → wrong_detail | 86% | 38% | -48% (-63% to -33%) | 25 / 1 | <0.001 | **significant** |
| Memory type (BM25): precise → vibe | 86% | 12% | -74% (-87% to -61%) | 38 / 1 | <0.001 | **significant** |
| Stemming: bm25 hit@20 → bm25_stem hit@20 | 70% | 74% | +5% (+1% to +8%) | 3 / 12 | 0.105 | not significant |
| Prompt anchoring: example '4, 12, 1…' in prompt → no example | 32% | 56% | +25% (+18% to +31%) | 2 / 51 | <0.001 | **significant** |
| Qwen vs search: bm25_stem hit@1 → qwen_rewrite hit@1 | 46% | 46% | +0% (-5% to +5%) | 11 / 11 | 1.000 | not significant |
| Qwen vs search: bm25_stem hit@1 → qwen_guess hit@1 | 46% | 50% | +4% (-5% to +13%) | 38 / 46 | 0.890 | not significant |
| Qwen vs search: bm25_stem hit@1 → qwen_rag hit@1 | 46% | 56% | +10% (+5% to +15%) | 4 / 24 | 0.001 | **significant** |
| Qwen vs search: bm25_stem hit@1 → guess_then_search hit@1 | 46% | 57% | +11% (+4% to +19%) | 23 / 46 | 0.030 | **significant** |
| Qwen vs search: bm25_stem hit@1 → guess_or_search hit@1 | 46% | 69% | +23% (+17% to +29%) | 0 / 46 | <0.001 | **significant** |
| Vibe queries only: bm25_stem hit@1 → qwen_guess hit@1 | 12% | 40% | +28% (+12% to +44%) | 3 / 17 | 0.013 | **significant** |
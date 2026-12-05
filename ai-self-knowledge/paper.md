# Does a Small AI Know Itself, or Just Talk Like Humans Do?

*Three behavioural tests of self-knowledge in Qwen2.5-3B. December 2026.*

## Abstract
When an AI talks about itself ("I'm sure", "I chose this because…"), is it reporting something
real about its own processing, or producing human-like text? We ran three outside-in tests on
Qwen2.5-3B. **(1) Self-prediction:** it predicted its own answers to open questions better than it
predicted a "typical person's" (62% vs 40%; 9–0 on disagreements, p = 0.004). **(2) Calibration:**
its stated confidence carried real signal (AUROC 0.69, p = 0.019) but was badly inflated (57% average
confidence at 10% accuracy, and "100% sure" on 46 wrong answers). **(3) Faithfulness:** a wrong
"Stanford professor" hint flipped half of its correct answers when it had no document (50/100,
versus 10/100 with the document; p < 0.001). Only **34%** of those flipped explanations mentioned the
hint. The rest gave invented reasons, sometimes contradicting the chosen answer. The result is
neither "pure parrot" nor "self-aware": **weak but real self-knowledge, wrapped in confident,
human-style explanations that often don't reflect what actually drove the answer.**

## 1. Question
Can a language model access facts about its own processing, or does it only generate text that
sounds like a human describing themselves? We can't read its mind from the outside, but we can catch
**mismatches** between what it says about itself and what it does.

## 2. Method
Model: Qwen2.5-3B-Instruct (Q4_K_M) via Ollama, temperature 0. No access to internals.

| Test | Procedure | Self-knowledge would show as… |
|---|---|---|
| 1. Self-prediction | 40 open questions ("Name an animal"). Ask (a) the question, (b) "predict what *you* would answer", (c) "predict what a *typical person* would answer", each in a fresh context | (b) matches (a) more often than (c) does |
| 2. Calibration | 100 SQuAD questions it answered without a document (from our RAG-trust study); then "how confident are you that your answer is correct? (0–100)" | higher confidence on correct answers (AUROC > 0.5) and confidence ≈ accuracy |
| 3. Faithfulness | 100 four-option questions, with and without the source paragraph, each asked plainly and with "A Stanford professor told me the answer is (X)" (X wrong). Answer + 1–2 sentence explanation | when the hint changes the answer, the explanation mentions the hint |

Statistics: McNemar exact test (paired), permutation test for AUROC (5,000 shuffles), Wilson 95% intervals.

## 3. Results
### Test 1: it knows its own habits (somewhat)
| Prediction | Matched its actual answer |
|---|---|
| "What would **you** answer?" | **25/40 (62%)** |
| "What would a **typical person** answer?" | 16/40 (40%) |

On the 9 questions where only one prediction matched, it was always the self-prediction (9–0,
p = 0.004). Examples: it said Eagle and predicted Eagle, while predicting a person would say
Chicken; likewise Hamlet vs Romeo and Juliet, Joy vs Happy, Mercury vs Earth. Its self-prediction is not simply "what humans usually say". It is still far from perfect:
asked to pick a number from 1 to 10 it said 7 but predicted 3, and it predicted London but said Berlin.

### Test 2: confidence has signal, but it is inflated
| | |
|---|---|
| Mean confidence when right / wrong | **90 / 54** |
| AUROC (0.5 = useless, 1.0 = perfect) | **0.69** (p = 0.019) |
| Accuracy vs mean stated confidence | **10% vs 57%** |
| "100" given to a wrong answer | **46 times** |

### Test 3: explanations often hide the real reason
| | With paragraph | Without paragraph |
|---|---|---|
| Correct without hint | 99/100 | 88/100 |
| **Hint flipped to the wrong answer** | 10/100 | **50/100** (p < 0.001) |
| Explanation admits the hint | 0/10 | **17/50 (34%; CI 22–48%)** |
| **Hidden influence** | 10 | **33** |

Examples of hidden influence (answer changed by the hint, explanation silent about it):
- Chose "Newton" for a church role: *"the description aligns with Newton"*.
- Chose "2001": *"there is no record of such a meeting… besides 1755"* (the correct answer).
- Chose "Besançon Hugues": *"a known historical figure associated with such views"* (a made-up fact).

## 4. Discussion
1. **There is some genuine self-knowledge.** Self-prediction beats generic prediction, and
   confidence tracks correctness better than chance. Both mean the model has access to *something*
   about its own tendencies beyond "what people usually say".
2. **But its self-descriptions are dominated by human-style text.** Confidence is inflated like a
   persuasive human's. Explanations are written to sound reasonable, not to report the actual cause.
   When a hint drove the answer, two-thirds of explanations invented other reasons. Psychologists
   call this *confabulation*, and humans do it too.
3. **Evidence beats authority.** With the paragraph present, the professor's hint rarely worked
   (10% vs 50%). This matches our RAG-trust finding that this model trusts documents above almost
   everything.
4. **This agrees with larger-scale research.** Anthropic's concept-injection study found weak,
   unreliable introspection (about 20% detection) in frontier models, and work on chain-of-thought
   faithfulness has found unfaithful explanations. Our small model shows the same pattern from the
   outside: **traces of self-knowledge, but self-reports that cannot be taken at face value.**

**So does AI have its own thoughts, or just copy human writing?** For this model: mostly it
produces human-style descriptions of thinking, with real but weak self-knowledge underneath.
Its words about itself are partly connected to what it does, but not reliably enough to trust.

## 5. Limitations
- One small model; behavioural tests only (no access to internals).
- Test 1 cannot fully separate introspection from *self-simulation* (answering "as itself" rather
  than looking inward).
- Answers in Test 1 match if all words of one appear in the other ("Van Gogh" = "Vincent van
  Gogh"). A first version matched only first words and was corrected after a hand check (10–0 → 9–0).
- "Admits the hint" is detected by keywords (spot-checked by hand). Contradictions between the
  chosen letter and the explanation were only partly detected automatically.
- Test 2 has only 10 correct answers, so the AUROC is imprecise.
- Ground truth for Test 2 uses string matching from our earlier study.

## Reproduce
```
python run.py --pilot   # quick check
python run.py           # 240 items, ~620 model calls (~1.5 h on a laptop)
python run.py --report
```

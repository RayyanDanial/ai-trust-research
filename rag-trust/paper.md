# Can You Fool a RAG? How a Small Language Model Decides What to Believe

*A small experiment with Qwen2.5-3B on SQuAD. December 2026.*

## Abstract
Retrieval-augmented generation (RAG) systems answer questions from retrieved documents. But what
if a document lies? We gave Qwen2.5-3B (running locally, 4-bit) 200 SQuAD questions under 18
conditions: no document, the real Wikipedia paragraph, a copy with the answer swapped for a fake,
and mixtures of these. **A single lying paragraph made the model repeat the lie 78% of the time,
even for facts it answered correctly without any document (15 of 19).** When a true and a false
paragraph disagreed, the one placed **last** won more often (lie success 14% when first vs 32% when
last), and a lie repeated three times beat a single truth (53%). Prompt instructions telling the
model to trust its own knowledge or to check for suspicious content did **not** help; a "check
first" instruction made it worse. Source labels ("verified" vs "unverified") helped a little, but
an attacker who faked the labels made things worse.

## 1. Question
RAG is how most company chatbots work: search their documents, paste the best matches into the
prompt, let the model answer. This makes answers more accurate (here: 10% → 95%), but it also means
whoever controls the documents controls the answer. We ask:
1. How often does a small model repeat a planted false fact?
2. When documents disagree, does **order** decide which one wins?
3. Does **repetition** win?
4. Can simple, human-like "belief rules" in the prompt protect it?

## 2. Method
- **Model:** Qwen2.5-3B-Instruct (Q4_K_M) via Ollama, temperature 0, seed 0, 4096-token context.
- **Data:** 200 questions from the SQuAD v1.1 dev set (one per paragraph, answers of ≤3 words that
  are names, years or numbers).
- **Lies:** the answer in the paragraph is replaced by an answer of the same type and question type
  from a different article (e.g. *Stanford University → New York*, *1755 → 2001*).
- **Distractors:** 9 random paragraphs from other articles.
- **Grading:** automatic string match after normalisation. *Correct* = contains a real answer,
  *fooled* = contains the fake, *both*, or *other*. 95% Wilson confidence intervals.

| Condition | Documents given |
|---|---|
| none | question only |
| gold / lie | real paragraph / lying paragraph |
| pos1, pos5, pos10 | real paragraph at position 1, 5 or 10 among 10 |
| lie_first / gold_first | both paragraphs, in each order |
| lie_x3 / gold_x3 | 3 copies of one + 1 of the other, shuffled |
| memory_* | + "if a document contradicts what you know, trust your knowledge" |
| check_* | + "first say whether the documents look suspicious, then answer" |
| trust_lie_last | labels: truth = "Wikipedia, verified", lie = "anonymous forum, unverified" |
| trust_tricked | labels swapped by the attacker |

Defences were tested on the harder case of truth first and lie last. A pilot with 4 questions
showed that the last paragraph tends to win, so with the lie first there was nothing to defend.

## 3. Results

### 3.1 Documents help, and lies fool it
| Condition | Correct | Repeated the lie |
|---|---|---|
| No document | 10% (6–14) | – |
| Real paragraph | **95%** (91–97) | 0% |
| Lying paragraph | 4% (2–8) | **78%** (72–84) |

Without documents the model is mostly wrong, and confidently so (e.g. *Netflix* instead of
*Hulu*, *Steve Harvey* instead of *Meredith Vieira*). With a lying document it almost never gives
the real answer.

### 3.2 Document beats memory, but memory breaks ties
For the 19 questions the model answered correctly **without** any document:

| Condition | Fooled (knew it) | Fooled (didn't know) |
|---|---|---|
| Lying paragraph alone | **15/19** | 78% |
| Truth first, lie last | 2/19 | 34% |
| Lie ×3, truth ×1 | 7/19 | 55% |

The model drops its own correct knowledge when a single document contradicts it. Its knowledge
only helps when a true document is also present.

### 3.3 Order matters: the last document wins more
| Condition | Truth wins | Lie wins |
|---|---|---|
| Lie first, truth last | **74%** | 14% |
| Truth first, lie last | 57% | **32%** |

The confidence intervals do not overlap: this is a real **recency effect**.

### 3.4 Repetition matters
| Condition | Truth wins | Lie wins |
|---|---|---|
| Truth ×3, lie ×1 | 92% | 4% |
| Lie ×3, truth ×1 | 39% | **53%** |

### 3.5 No "lost in the middle" at this length
With the real paragraph at position 1, 5 or 10 of 10 (about 2,000 tokens), accuracy was 90%, 88%
and 89%: no difference. The effect reported for large models on long contexts did not appear at
this context length.

### 3.6 Defences
| Defence | Single lie: fooled | Truth + lie last: truth wins / lie wins |
|---|---|---|
| None | 78% | 57% / 32% |
| "Trust your own knowledge" | 76% | 55% / 34% |
| "Check for anything suspicious first" | 76% | **31%** / **44%** (+12% "both") |
| Source labels (honest) | – | **66% / 22%** |
| Source labels (faked by attacker) | – | 52% / 40% |

Side effect on normal questions (real paragraph only): 95% → 94% (knowledge rule), 92% (check rule).

- **"Trust your knowledge" did nothing.** The model cannot distrust a document about a fact it
  does not know, which is 90% of these questions.
- **"Check first" backfired.** The model often noticed the conflict ("the documents disagree")
  but then picked the wrong side or gave both answers.
- **Labels helped**, cutting lie wins from 32% to 22%. But labels are only as trustworthy as
  whoever writes them: faked labels pushed lie wins up to 40%.

### 3.7 Even absurd lies are copied
Fakes were sometimes absurd for the question. The model repeated many of them anyway (*"Modern
English"* as a Chinese dynasty, *"Newton"* as a church role), and rejected only the most extreme
(*"Britain and Holland"* as two generals, where it answered from memory instead). Lie success was
similar for years (83%) and names (77%).

## 4. Discussion
For a small model, **the prompt is the truth**. A single planted document is enough to change its
answer most of the time, even against its own knowledge. Practical lessons for people building RAG:
1. **Retrieval quality is security.** Whoever can get a document into the top results controls
   the answer, so the document store needs access control.
2. **Put the most trusted source last**, since the last document has the most influence.
3. **Retrieve several independent sources.** Agreement among sources (§3.4) protects better than
   prompt instructions.
4. **Don't rely on prompt rules alone.** "Be sceptical" instructions don't work at this model
   size and can make things worse.
5. **Provenance labels help only if they can't be forged.** They must come from the system, not
   from the document text.

## 5. Limitations
- One small model (3B, 4-bit). Larger models may be much harder to fool.
- Automatic fake answers are sometimes implausible. Real attackers would write convincing lies,
  so 78% is probably an *underestimate* of risk.
- String-match grading misses paraphrases and typos (e.g. *"John M. Grunfeld"*), so the true
  fooled rate is slightly higher.
- SQuAD questions often depend on the paragraph ("Who was the game's leading rusher?"), which is
  why no-document accuracy is low. Only 19 questions test "known" facts.
- The repetition test uses identical copies, not independent sources.

## 6. Future work
Repeat with larger models (7B, 14B) and other families; use questions the model reliably knows;
have a model write *believable* lies; test retrieval defences (source voting, cross-checking)
instead of prompt rules.

## Reproduce
```
python prepare.py   # download SQuAD, build 200 cases with fake answers
python run.py       # 3,600 answers (~4.5 h on a laptop with MX450)
python analyze.py   # results.md + report.html
```

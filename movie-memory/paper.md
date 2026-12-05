# "What's That Movie?" Searching From Vague Human Memories With Keyword Search and a Small LLM

*A small experiment with BM25 and Qwen2.5-3B. December 2026.*

## Abstract
People often remember a movie only vaguely: no names, a wrong detail, or just a scene or quote. We
wrote 200 descriptions of 50 well-known films at four levels of vagueness and searched 34,886
Wikipedia plot summaries. **Keyword search (BM25) found the right film first 86–88% of the time
from precise descriptions, but only 12% from "vibe" descriptions.** A small local LLM
(Qwen2.5-3B) naming the film from its own memory did much better on vibes (40% vs 12%, p = 0.010)
but sometimes invented films that don't exist. Letting the LLM pick from search's top-10
candidates beat search alone (56% vs 46%, p = 0.001). A buildable hybrid (use the LLM's guess if
it is a real title, otherwise search) reached 57%. The two methods fail on different queries:
choosing the right one perfectly would reach 69%. We also found that **one example in the prompt
("reply like: 4, 12, 1…") cut accuracy from 56% to 32%**, because the model copied the "4".

## 1. Question
"Tip-of-the-tongue" search, finding something you half-remember, is common and hard: people
describe feelings, scenes and quotes, while databases store plot summaries. We ask:
1. How much does each kind of memory error hurt keyword search?
2. Can a small local LLM help, by rewriting the query, guessing the title, or choosing among
   search results (RAG)?

## 2. Method
- **Corpus:** Wikipedia Movie Plots (34,886 films, 1901–2017, CC BY-SA 4.0). One document per film
  (title + plot).
- **Queries:** 50 well-known films (Hollywood, Bollywood, Japanese, Korean) × 4 memory types,
  written by hand:

| Type | Example (*Titanic*) |
|---|---|
| precise | "Jack and Rose fall in love aboard the Titanic before it hits an iceberg" |
| no names | "a poor artist and a rich engaged girl fall in love on a huge ship that sinks" |
| wrong detail | "...on a huge ship that **catches fire** and sinks" |
| vibe | "old sad romance where a woman stands at the front of a boat with her arms out..." |

- **Methods:**

| Method | How it works |
|---|---|
| bm25 | keyword search (k1 = 1.2, b = 0.75, title counted twice) |
| bm25_stem | the same, with a simple stemmer ("sinks" → "sink") |
| qwen_rewrite | Qwen rewrites the memory as a plot-style summary, then bm25_stem searches with it |
| qwen_guess | Qwen names the film from its own memory, without search |
| qwen_rag | bm25_stem finds the top 10, Qwen ranks them using titles and 200-character summaries |
| guess_then_search | Qwen's guess if it is a real title in the corpus, otherwise bm25_stem's #1 |
| guess_or_search | correct if either is correct: an upper bound, not a buildable system |

- **Model:** Qwen2.5-3B-Instruct (Q4_K_M), Ollama, temperature 0, seed 0.
- **Metric:** hit@1, meaning the right film is ranked first. Guesses count if they name the film
  or its subtitle ("A New Hope"), but not a sequel ("Terminator 2" for *The Terminator*).
- **Statistics:** paired McNemar exact tests with Holm correction, and Wilson 95% intervals.

## 3. Results

### 3.1 Hit@1 by memory type
| Memory type | bm25 | bm25_stem | qwen_rewrite | qwen_guess | qwen_rag | guess_then_search | guess_or_search (upper bound) |
|---|---|---|---|---|---|---|---|
| precise | 86% | 88% | 86% | 80% | **88%** | 86% | 100% |
| no names | 54% | 56% | 50% | 42% | **70%** | 60% | 76% |
| wrong detail | 38% | 28% | 38% | 38% | **50%** | 44% | 54% |
| vibe | 12% | 12% | 10% | **40%** | 16% | **40%** | 46% |
| **all** | 48% | 46% | 46% | 50% | **56%** | **57%** | 69% |

Search's top 20 contained the right film for 100% (precise), 90% (no names), 70% (wrong detail) and
36% (vibe) of queries (bm25_stem).

### 3.2 Significance tests (paired)
| Comparison | Result | p (Holm) |
|---|---|---|
| precise → no names (bm25) | 86% → 54% | 0.002 |
| precise → wrong detail (bm25) | 86% → 38% | <0.001 |
| precise → vibe (bm25) | 86% → 12% | <0.001 |
| stemming (hit@20) | 70% → 74% | 0.105 (n.s.) |
| search → qwen_rewrite | 46% → 46% | 1.000 (n.s.) |
| search → qwen_guess | 46% → 50% | 0.890 (n.s.) |
| search → **qwen_rag** | 46% → **56%** | **0.001** |
| search → **guess_then_search** | 46% → **57%** | **0.030** |
| vibe only: search → qwen_guess | 12% → **40%** | **0.010** |
| **prompt with example → without** (qwen_rag) | 32% → **56%** | **<0.001** |

### 3.3 What the LLM got wrong
Qwen's wrong guesses were often confident inventions: *"Invasion Earth: Vengeance of the Alien
Kids"* for *E.T.*, *"Aliens: Colonial Invasion"* for *Avatar*. Others were real but wrong films
(*A Bug's Life* for *Toy Story*, *Moana* for *Finding Nemo*, *The Sopranos* for *The Godfather*).
In 36 of 200 cases the guess was not a title in the corpus, so the hybrid fell back to search.

## 4. Discussion
1. **Vagueness kills keyword search.** Each step away from names costs accuracy, and vibe
   descriptions mostly fail: famous quotes and iconic scenes ("red pill or blue pill") rarely
   appear in plot summaries.
2. **The LLM's memory and the search index are complementary.** The LLM recognises iconic quotes
   and scenes it has seen discussed online. Search is precise and doesn't invent anything. They
   succeed on different queries (46 queries only the guess solved and 38 only search solved), so
   combining them helps. A perfect chooser would reach 69%, and our simple rule reaches 57%.
3. **Rewriting the query didn't help.** Turning "vibes" into plot-style words gave the same 46%:
   the rewritten text still lacked the plot's specific words.
4. **RAG works when it's done right**: the LLM choosing among search results beat search on every
   memory type except vibe, where search rarely retrieves the right film at all.
5. **Prompt examples are dangerous for small models.** An illustrative "like: 4, 12, 1, 7, 3" made
   the model put candidate #4 first in 78 of 200 queries, halving accuracy.

## 5. Limitations
- The queries were written by one person who knew the answers. Real users' memories are messier.
- 50 popular films. The LLM's memory advantage is likely smaller for obscure films.
- The corpus ends in 2017 and is about half American.
- Hit@1 only, and LLM guesses are graded by title matching (audited by hand for sequels and
  subtitles).
- One small model.

## 6. Future work
Real user queries (e.g. from tip-of-the-tongue forums); embeddings or hybrid retrieval; a learned
chooser between guess and search; adding quotes and reviews to the index; larger models.

## Reproduce
```
# put the dataset at data/movies.csv (Hugging Face: vishnupriyavr/wiki-movie-plots-with-summaries)
python build_index.py        # ~20 s
python evaluate.py           # BM25 methods, seconds
python evaluate.py --qwen    # Qwen methods, ~1 h on a laptop
```

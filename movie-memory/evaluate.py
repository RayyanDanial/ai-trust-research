"""Run every test query through every search method and measure where the right movie lands.
    python evaluate.py              BM25 methods only (no Qwen needed)
    python evaluate.py --qwen       also the Qwen methods (run when Ollama is free)
Results (rank of the right movie, or none) go to results.jsonl; finished pairs are skipped.
Then prints the score grid: hit@1 / hit@5 / hit@20 for each memory type x method.
"""
import csv
import json
import re
import sys
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

from search import Index, movies

HERE = Path(__file__).parent
TYPES = ["precise", "no_names", "wrong_detail", "vibe"]
OUT = HERE / "results.jsonl"


def norm(s):
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", s.lower()).split())


def ask(prompt, system, n=150):
    payload = {"model": "qwen2.5:3b", "system": system, "prompt": prompt, "stream": False,
               "options": {"temperature": 0, "seed": 0, "num_ctx": 4096, "num_predict": n}}
    req = urllib.request.Request("http://localhost:11434/api/generate", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    for _ in range(5):
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                return json.loads(r.read())["response"].strip()
        except OSError as e:
            print(f"  ollama error ({e}), retrying", flush=True)
            time.sleep(10)
    raise SystemExit("Ollama keeps failing")


def aliases(title):
    """Names that count as the right title: full, without (brackets), and any 'aka' name."""
    names = {title, re.sub(r"\s*\(.*?\)", "", title)}
    base = re.sub(r"\s*\(.*?\)", "", title)
    if ":" in base:  # subtitle alone counts ("A New Hope"), franchise name alone does not
        names.add(base.split(":")[-1])
    names |= {m.strip() for m in re.findall(r"aka ([^)]*)", title)}
    names = {norm(n) for n in names if n.strip()}
    return names | {n[4:] for n in names if n.startswith("the ") and len(n) > 8}  # "Curse of the Black Pearl"


def title_match(reply, title):
    """True if the reply names this movie. A name followed by a number is a sequel and does not
    count: 'Terminator 2' is not 'The Terminator'."""
    text = norm(reply)
    return any(re.search(rf"\b{re.escape(a)}\b(?!\s*\d)", text) for a in aliases(title))


REWRITE = ("The user half-remembers a movie. Rewrite their description as 2-3 sentences in the style of "
           "a Wikipedia plot summary: describe the characters, setting and events in plain words that "
           "would appear in the plot. Do not guess the title. Output only the rewritten summary.")
GUESS = "The user half-remembers a movie. Reply with the movie's title only."
PICK = ("The user half-remembers a movie. From the numbered candidates, pick the 5 most likely matches, "
        "best first. Reply with their numbers only, separated by commas.")
# The first version ended with 'like: 4, 12, 1, 7, 3' and Qwen copied the 4 (anchoring). Those results
# are kept in results.jsonl as method 'qwen_rag_anchored' for comparison.


def run_method(method, q, target, idx):
    """Return (rank of target or None, extra info)."""
    if method == "bm25":
        hits = idx["plain"].search(q)
    elif method == "bm25_stem":
        hits = idx["stem"].search(q)
    elif method == "qwen_rewrite":
        rewritten = ask(q, REWRITE)
        hits = idx["stem"].search(f"{q} {rewritten}")
        return (hits.index(target) + 1 if target in hits else None), rewritten
    elif method == "qwen_guess":
        reply = ask(q, GUESS, n=30)
        ok = title_match(reply, movies[target]["title"])
        return (1 if ok else None), reply
    elif method == "qwen_rag":
        cands = idx["stem"].search(q, k=10)  # top 10 with short summaries: fits the laptop's speed
        lines = [f"[{n}] {movies[i]['title']} ({movies[i]['year']}): {movies[i]['summary'][:200]}"
                 for n, i in enumerate(cands, 1)]
        reply = ask(f"Memory: {q}\n\nCandidates:\n" + "\n".join(lines), PICK, n=30)
        order = []
        for n in re.findall(r"\d+", reply):
            n = int(n)
            if 1 <= n <= len(cands) and cands[n - 1] not in order:
                order.append(cands[n - 1])
        return (order.index(target) + 1 if target in order else None), reply
    return (hits.index(target) + 1 if target in hits else None), ""


if __name__ == "__main__":
    methods = ["bm25", "bm25_stem"] + (["qwen_rewrite", "qwen_guess", "qwen_rag"] if "--qwen" in sys.argv else [])
    with (HERE / "queries.csv").open(encoding="utf-8") as f:
        queries = list(csv.DictReader(f))
    lookup = {(norm(m["title"]), m["year"]): i for i, m in enumerate(movies)}
    idx = {"plain": Index("plain"), "stem": Index("stem")}

    done = {}
    if OUT.exists():
        for line in OUT.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            done[(r["q"], r["method"])] = r
    with OUT.open("a", encoding="utf-8") as f:
        for qi, row in enumerate(queries):
            target = lookup[(norm(row["title"]), int(row["year"]))]
            for method in methods:
                if (qi, method) in done:
                    continue
                rank, info = run_method(method, row["query"], target, idx)
                r = dict(q=qi, method=method, type=row["type"], title=row["title"], rank=rank, info=info)
                f.write(json.dumps(r) + "\n")
                f.flush()
                done[(qi, method)] = r
                if method.startswith("qwen"):
                    print(f"[{qi + 1}/{len(queries)}] {method:12} rank={rank}  {row['title']}", flush=True)

    # score grid
    grid = defaultdict(list)
    for r in done.values():
        grid[(r["type"], r["method"])].append(r["rank"])
    print(f"\n{'':14}" + "".join(f"{m:>22}" for m in methods))
    print(f"{'':14}" + "".join(f"{'@1  @5  @20':>22}" for _ in methods))
    for t in TYPES:
        cells = []
        for m in methods:
            ranks = grid[(t, m)]
            hit = lambda k: sum(1 for r in ranks if r and r <= k) / len(ranks) if ranks else 0
            cells.append(f"{hit(1):.0%} {hit(5):.0%} {hit(20):.0%}".rjust(22))
        print(f"{t:14}" + "".join(cells))

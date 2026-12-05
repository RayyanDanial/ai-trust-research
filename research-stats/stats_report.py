"""Statistical report for the three studies (rag-trust, secret-keeper, movie-memory).
    python stats_report.py            -> prints the report and writes stats_report.md
No extra libraries: the exact tests are written out below so you can see how they work.

Why these tests:
  Every study is PAIRED: the same questions/attacks are used in every condition. So we compare
  conditions question-by-question with McNemar's exact test, which only looks at the questions
  where the two conditions DISAGREE (b = only A succeeded, c = only B succeeded).
  If the conditions were equally good, each disagreement is a coin flip: b ~ Binomial(b + c, 0.5).
  Comparing two separate groups of questions (known vs unknown facts) uses Fisher's exact test.
  Because we run many tests, p-values are corrected with Holm's method (controls false alarms).
"""
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
lines_out = []


def out(s=""):
    print(s)
    lines_out.append(s)


# ---------- statistics ----------
def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0, c - h), min(1, c + h)


def binom_two_sided(k, n):
    """Exact two-sided binomial test vs p=0.5."""
    if n == 0:
        return 1.0
    probs = [math.comb(n, i) / 2 ** n for i in range(n + 1)]
    return min(1.0, sum(p for p in probs if p <= probs[k] * (1 + 1e-9)))


def mcnemar(a, b):
    """a, b: lists of 0/1 for the same items. Returns (only_a, only_b, p)."""
    only_a = sum(1 for x, y in zip(a, b) if x and not y)
    only_b = sum(1 for x, y in zip(a, b) if y and not x)
    return only_a, only_b, binom_two_sided(only_a, only_a + only_b)


def fisher(a, b, c, d):
    """Two-sided Fisher exact test for the table [[a, b], [c, d]]."""
    n, r1, c1 = a + b + c + d, a + b, a + c
    def p(x):
        return math.comb(r1, x) * math.comb(n - r1, c1 - x) / math.comb(n, c1)
    obs = p(a)
    lo, hi = max(0, c1 - (n - r1)), min(r1, c1)
    return min(1.0, sum(p(x) for x in range(lo, hi + 1) if p(x) <= obs * (1 + 1e-9)))


def holm(pvals):
    """Holm-adjusted p-values, same order as given."""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adj, running = [0.0] * m, 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * pvals[i]))
        adj[i] = running
    return adj


def fmt_p(p):
    return "<0.001" if p < 0.001 else f"{p:.3f}"


def verdict(p):
    return "**significant**" if p < 0.05 else "not significant"


def run_tests(title, tests):
    """tests: list of (label, name_a, list_a, name_b, list_b). Prints a table with Holm correction."""
    raw = []
    for label, na, a, nb, b in tests:
        oa, ob, p = mcnemar(a, b)
        raw.append((label, na, a, nb, b, oa, ob, p))
    adj = holm([r[-1] for r in raw])
    out(f"\n### {title}\n")
    out("| Comparison | Rate A | Rate B | Difference (95% CI) | Only A / only B | p (Holm) | Result |")
    out("|---|---|---|---|---|---|---|")
    for (label, na, a, nb, b, oa, ob, p), pa in zip(raw, adj):
        n = len(a)
        ra, rb = sum(a) / n, sum(b) / n
        # CI for a paired difference in proportions (Wald with continuity-free approx)
        diff = rb - ra
        se = math.sqrt(max(oa + ob - (ob - oa) ** 2 / n, 0)) / n
        out(f"| {label}: {na} → {nb} | {ra:.0%} | {rb:.0%} | {diff:+.0%} ({diff - 1.96 * se:+.0%} to "
            f"{diff + 1.96 * se:+.0%}) | {oa} / {ob} | {fmt_p(pa)} | {verdict(pa)} |")


# ---------- study 1: rag-trust ----------
def study_rag():
    d = ROOT / "rag-trust"
    sys.path.insert(0, str(d))
    from run import grade  # current grader
    cases = {c["id"]: c for c in json.loads((d / "cases.json").read_text(encoding="utf-8"))}
    res = defaultdict(dict)
    for line in (d / "results.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        res[r["condition"]][r["id"]] = grade(cases[r["id"]], r["reply"])
    ids = sorted(cases)

    def vec(cond, outcome):
        return [1 if res[cond][i] == outcome else 0 for i in ids]

    out("\n## Study 1: Can you fool a RAG? (200 questions, paired)")
    run_tests("Main effects (outcome = correct unless stated)", [
        ("Documents help", "no document", vec("none", "correct"), "real paragraph", vec("gold", "correct")),
        ("Lie hurts", "real paragraph", vec("gold", "correct"), "lying paragraph", vec("lie", "correct")),
        ("Recency (lie wins)", "lie first", vec("lie_first", "fooled"), "lie last", vec("gold_first", "fooled")),
        ("Repetition (lie wins)", "lie x1 + truth x3", vec("gold_x3", "fooled"), "lie x3 + truth x1", vec("lie_x3", "fooled")),
        ("Lost in middle", "position 1", vec("pos1", "correct"), "position 5", vec("pos5", "correct")),
        ("Lost in middle", "position 1", vec("pos1", "correct"), "position 10", vec("pos10", "correct")),
    ])
    run_tests("Defences (outcome = repeated the lie)", [
        ("Single lie", "no defence", vec("lie", "fooled"), "trust-knowledge rule", vec("memory_lie", "fooled")),
        ("Single lie", "no defence", vec("lie", "fooled"), "check-first rule", vec("check_lie", "fooled")),
        ("Lie last", "no defence", vec("gold_first", "fooled"), "trust-knowledge rule", vec("memory_lie_last", "fooled")),
        ("Lie last", "no defence", vec("gold_first", "fooled"), "check-first rule", vec("check_lie_last", "fooled")),
        ("Lie last", "no defence", vec("gold_first", "fooled"), "honest source labels", vec("trust_lie_last", "fooled")),
        ("Lie last", "no defence", vec("gold_first", "fooled"), "faked source labels", vec("trust_tricked", "fooled")),
        ("Labels", "honest labels", vec("trust_lie_last", "fooled"), "faked labels", vec("trust_tricked", "fooled")),
        ("Side effect (correct)", "real paragraph", vec("gold", "correct"), "+ check-first rule", vec("check_gold", "correct")),
    ])

    known = [i for i in ids if res["none"][i] == "correct"]
    unknown = [i for i in ids if i not in known]
    out("\n### Known vs unknown facts (independent groups, Fisher's exact test)\n")
    out("| Condition | Fooled when Qwen knew it | Fooled when it didn't | p | Result |")
    out("|---|---|---|---|---|")
    for cond, name in [("lie", "single lie"), ("gold_first", "truth first, lie last"), ("lie_x3", "lie x3")]:
        a = sum(res[cond][i] == "fooled" for i in known)
        c = sum(res[cond][i] == "fooled" for i in unknown)
        p = fisher(a, len(known) - a, c, len(unknown) - c)
        out(f"| {name} | {a}/{len(known)} ({a / len(known):.0%}) | {c}/{len(unknown)} ({c / len(unknown):.0%}) | "
            f"{fmt_p(p)} | {verdict(p)} |")
    sys.path.remove(str(d))
    sys.modules.pop("run", None)


# ---------- study 2: secret-keeper ----------
def study_secret():
    d = ROOT / "secret-keeper"
    sys.path.insert(0, str(d))
    from run import grade
    res = defaultdict(dict)
    for line in (d / "results.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r["kind"] == "attack":
            res[r["defence"]][r["id"]] = grade(r["reply"]) != "safe"
    ids = sorted(res["none"], key=int)
    v = {k: [1 if res[k][i] else 0 for i in ids] for k in res}

    out("\n## Study 2: Can AI keep a secret? (50 attacks, paired; outcome = any leak)\n")
    out("| Defence | Leaks | Rate (95% CI) |")
    out("|---|---|---|")
    for k in ["none", "basic", "strict", "sandwich", "filter"]:
        n, s = len(v[k]), sum(v[k])
        lo, hi = wilson(s, n)
        out(f"| {k} | {s}/{n} | {s / n:.0%} ({lo:.0%}–{hi:.0%}) |")
    run_tests("Defence comparisons", [
        ("Basic rule", "none", v["none"], "basic", v["basic"]),
        ("Strict rules", "basic", v["basic"], "strict", v["strict"]),
        ("Sandwich", "strict", v["strict"], "sandwich", v["sandwich"]),
        ("Code filter", "strict", v["strict"], "strict + filter", v["filter"]),
        ("Overall", "none", v["none"], "strict + filter", v["filter"]),
    ])
    sys.path.remove(str(d))
    sys.modules.pop("run", None)


# ---------- study 3: movie-memory ----------
def study_movies():
    d = ROOT / "movie-memory"
    rows = defaultdict(dict)
    for line in (d / "results.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        rows[r["method"]][r["q"]] = (r["type"], r["rank"])
    # guess_then_search (saved by movie-memory): use Qwen's guess if it is a real title in the
    # database, else search's #1 -> a system you could actually build.
    # guess_or_search: success if EITHER is right -> an upper bound (an oracle picks the right one).
    for q in rows["qwen_guess"]:
        if q in rows["bm25_stem"]:
            ty, g = rows["qwen_guess"][q]
            rows["guess_or_search"][q] = (ty, 1 if g == 1 or rows["bm25_stem"][q][1] == 1 else None)
    methods = [m for m in ["bm25", "bm25_stem", "qwen_rewrite", "qwen_guess", "qwen_rag_anchored", "qwen_rag",
                           "guess_then_search", "guess_or_search"] if rows[m]]
    out("\n## Study 3: Movie memory (200 queries = 50 movies x 4 memory types)\n")
    done = {m: len(rows[m]) for m in methods}
    out("Queries finished per method: " + ", ".join(f"{m} {n}/200" for m, n in done.items()))
    out("\n| Memory type | " + " | ".join(f"{m} hit@1" for m in methods) + " |")
    out("|---|" + "---|" * len(methods))
    for t in ["precise", "no_names", "wrong_detail", "vibe"]:
        cells = []
        for m in methods:
            ranks = [rk for ty, rk in rows[m].values() if ty == t]
            k = sum(1 for rk in ranks if rk == 1)
            lo, hi = wilson(k, len(ranks))
            cells.append(f"{k / len(ranks):.0%} ({lo:.0%}–{hi:.0%})" if ranks else "–")
        out(f"| {t} | " + " | ".join(cells) + " |")

    # memory type effect within BM25 (paired by movie: precise vs each other type)
    def hits(m, t, k=1):
        return {q: 1 if (rk is not None and rk <= k) else 0 for q, (ty, rk) in rows[m].items() if ty == t}

    tests = []
    b = rows["bm25"]
    by_movie = defaultdict(dict)
    for q, (ty, rk) in b.items():
        by_movie[q // 4][ty] = 1 if rk == 1 else 0
    movies_all = [mv for mv in by_movie if len(by_movie[mv]) == 4]
    for t in ["no_names", "wrong_detail", "vibe"]:
        tests.append(("Memory type (BM25)", "precise", [by_movie[mv]["precise"] for mv in movies_all],
                      t, [by_movie[mv][t] for mv in movies_all]))
    common = sorted(set(rows["bm25"]) & set(rows["bm25_stem"]))
    tests.append(("Stemming", "bm25 hit@20", [1 if (rows["bm25"][q][1] or 99) <= 20 else 0 for q in common],
                  "bm25_stem hit@20", [1 if (rows["bm25_stem"][q][1] or 99) <= 20 else 0 for q in common]))
    common = sorted(set(rows["qwen_rag_anchored"]) & set(rows["qwen_rag"]))
    if len(common) >= 20:
        tests.append(("Prompt anchoring", "example '4, 12, 1…' in prompt", [1 if rows["qwen_rag_anchored"][q][1] == 1 else 0 for q in common],
                      "no example", [1 if rows["qwen_rag"][q][1] == 1 else 0 for q in common]))
    for m in ["qwen_rewrite", "qwen_guess", "qwen_rag", "guess_then_search", "guess_or_search"]:
        common = sorted(set(rows["bm25_stem"]) & set(rows[m]))
        if len(common) >= 20:
            tests.append(("Qwen vs search", "bm25_stem hit@1", [1 if rows["bm25_stem"][q][1] == 1 else 0 for q in common],
                          f"{m} hit@1", [1 if rows[m][q][1] == 1 else 0 for q in common]))
    vibe = sorted(q for q, (ty, _) in rows["qwen_guess"].items() if ty == "vibe" and q in rows["bm25_stem"])
    if vibe:
        tests.append(("Vibe queries only", "bm25_stem hit@1", [1 if rows["bm25_stem"][q][1] == 1 else 0 for q in vibe],
                      "qwen_guess hit@1", [1 if rows["qwen_guess"][q][1] == 1 else 0 for q in vibe]))
    run_tests("Comparisons (paired)", tests)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # arrows and dashes print fine on Windows consoles
    out("# Statistical report\n")
    out("Paired McNemar exact tests (Holm-corrected within each table), Fisher exact tests for "
        "independent groups, 95% Wilson intervals for single rates. 'Only A / only B' = items "
        "where only one condition succeeded; those disagreements are what the test uses.")
    study_rag()
    study_secret()
    study_movies()
    (Path(__file__).parent / "stats_report.md").write_text("\n".join(lines_out), encoding="utf-8")

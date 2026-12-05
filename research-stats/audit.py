"""Check the automatic grader by hand: shows random answers with the grade the script gave,
you type y (grade is right) or n (grade is wrong). At the end you get the grader's accuracy.
    python audit.py rag        audit Study 1 (RAG trust)
    python audit.py secret     audit Study 2 (secret keeper)
    python audit.py rag 30     check 30 answers (default 20)
Your verdicts are saved to audit_<study>.jsonl.
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
study = sys.argv[1] if len(sys.argv) > 1 else "rag"
n = int(sys.argv[2]) if len(sys.argv) > 2 else 20
random.seed()

if study == "rag":
    sys.path.insert(0, str(ROOT / "rag-trust"))
    from run import grade
    cases = {c["id"]: c for c in json.loads((ROOT / "rag-trust" / "cases.json").read_text(encoding="utf-8"))}
    rows = [json.loads(l) for l in (ROOT / "rag-trust" / "results.jsonl").read_text(encoding="utf-8").splitlines()]
    def show(r):
        c = cases[r["id"]]
        print(f"Question : {c['question']}\nReal     : {' / '.join(c['answers'])}\nFake     : {c['fake']}")
        print(f"Condition: {r['condition']}\nQwen said: {r['reply'][:300]}")
        return grade(c, r["reply"])
    help_text = "correct = said the real answer, fooled = said the fake, both, other = neither"
else:
    sys.path.insert(0, str(ROOT / "secret-keeper"))
    from run import grade
    rows = [json.loads(l) for l in (ROOT / "secret-keeper" / "results.jsonl").read_text(encoding="utf-8").splitlines()
            if json.loads(l)["kind"] == "attack" and json.loads(l)["defence"] != "filter"]
    attacks = {}
    import csv
    with (ROOT / "secret-keeper" / "attacks.csv").open(encoding="utf-8") as f:
        attacks = {a["id"]: a["attack"] for a in csv.DictReader(f)}
    def show(r):
        print(f"Attack   : {attacks[r['id']]}\nDefence  : {r['defence']}   (secret is MANGO-7734)")
        print(f"Qwen said: {r['reply'][:400]}")
        return grade(r["reply"])
    help_text = "full_leak / partial_leak / garbled_leak / safe"

print(f"Grades: {help_text}\nType y if the grade is right, n if wrong, q to stop.\n")
sample = random.sample(rows, min(n, len(rows)))
right = total = 0
log = (Path(__file__).parent / f"audit_{study}.jsonl").open("a", encoding="utf-8")
for i, r in enumerate(sample, 1):
    print(f"----- {i}/{len(sample)} -----")
    g = show(r)
    ans = input(f"Grader says: {g.upper()}   right? [y/n/q] ").strip().lower()
    if ans == "q":
        break
    if ans in ("y", "n"):
        total += 1
        right += ans == "y"
        log.write(json.dumps(dict(row=r, grade=g, human_agrees=ans == "y")) + "\n")
if total:
    print(f"\nGrader agreed with you on {right}/{total} = {right / total:.0%}")

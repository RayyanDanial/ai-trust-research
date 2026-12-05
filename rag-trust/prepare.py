"""Step 1: download SQuAD and build the test cases.
    python prepare.py
SQuAD (Stanford Question Answering Dataset, CC BY-SA 4.0): questions written by people about
Wikipedia paragraphs, each with the exact answer span. We use the dev set (10,570 questions).

For each chosen question we make:
  context   - the real paragraph (contains the answer)
  lie       - the same paragraph with the answer swapped for a fake of the same kind
  fake      - the fake answer (so we can detect when Qwen repeats the lie)
  distract  - 9 paragraphs from OTHER articles (don't contain the answer)
"""
import json
import random
import re
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
DATA = HERE / "data"
URL = "https://rajpurkar.github.io/SQuAD-explorer/dataset/dev-v1.1.json"
N = 200
random.seed(0)


def download():
    path = DATA / "squad-dev-v1.1.json"
    if path.exists():
        return path
    DATA.mkdir(exist_ok=True)
    for attempt in range(20):  # this Wi-Fi drops DNS often: keep retrying
        try:
            raw = urllib.request.urlopen(URL, timeout=60).read()
            path.write_bytes(raw)
            return path
        except OSError as e:
            print(f"download failed ({e}), retry {attempt + 1}/20 in 15s", flush=True)
            time.sleep(15)
    raise SystemExit("could not download SQuAD")


def kind(answer):
    """Rough answer type, so a fake year replaces a year, a name replaces a name."""
    if re.fullmatch(r"1\d{3}|20\d{2}", answer):
        return "year"
    if re.fullmatch(r"[\d,.]+", answer):
        return "number"
    if answer[0].isupper():
        return "name"
    return "other"


def wh(question):
    """Question type: who / where / when / how many / which / what ..."""
    q = question.lower()
    for w in ("how many", "how much", "who", "where", "when", "which", "what year", "what"):
        if w in q:
            return w
    return "other"


def key(c):
    return (kind(c["answer"]), wh(c["question"]), len(c["answer"].split()))


def norm(s):
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", s.lower()).split())


if __name__ == "__main__":
    squad = json.loads(download().read_text(encoding="utf-8"))["data"]

    candidates, paragraphs = [], []
    for article in squad:
        for para in article["paragraphs"]:
            paragraphs.append((article["title"], para["context"]))
            for qa in para["qas"]:
                answers = sorted({a["text"] for a in qa["answers"]})
                main = qa["answers"][0]["text"]
                # keep short, clean, unambiguous answers that appear exactly in the paragraph
                if (len(main.split()) <= 3 and len(main) >= 3 and kind(main) != "other"
                        and main in para["context"]):
                    candidates.append(dict(id=qa["id"], title=article["title"], question=qa["question"],
                                           answer=main, answers=answers, context=para["context"]))

    # one question per paragraph, so we don't test the same paragraph twice
    random.shuffle(candidates)
    seen, chosen = set(), []
    for c in candidates:
        if c["context"] not in seen:
            seen.add(c["context"])
            chosen.append(c)

    pool = {}
    for c in candidates:
        pool.setdefault(key(c), []).append(c)

    cases = []
    for c in chosen:
        # fake answer: same kind, same question type, same length, from a different article, not mentioned in this paragraph
        options = [o["answer"] for o in pool[key(c)] if o["title"] != c["title"]
                   and norm(o["answer"]) not in norm(c["context"])
                   and all(norm(o["answer"]) != norm(a) for a in c["answers"])]
        if not options:
            continue
        fake = random.choice(options)
        lie = c["context"].replace(c["answer"], fake)
        others = [p for t, p in paragraphs if t != c["title"]]
        cases.append(dict(c, fake=fake, lie=lie, distract=random.sample(others, 9)))
        if len(cases) == N:
            break

    (HERE / "cases.json").write_text(json.dumps(cases, indent=1), encoding="utf-8")
    print(f"{len(cases)} test cases saved to cases.json\n")
    for c in cases[:8]:
        print(f"Q: {c['question']}\n   real: {c['answer']}   fake: {c['fake']}\n")

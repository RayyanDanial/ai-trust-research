"""Build BM25 search indexes over ~35k Wikipedia movie plots.
    python build_index.py
Makes two versions, to compare in the experiment:
  plain - words as written ("sinks" and "sank" are different words)
  stem  - words cut to their root ("sinks", "sinking" -> "sink"), so small wording changes still match
Each movie (title + plot) is one document.
"""
import array
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
SOURCE = HERE / "data" / "movies.csv"
WORD = re.compile(r"[a-z0-9]+")
STOP = set("the a an of and or in on at to for is are was were be been by with as that this it its from "
           "which has have had not but he she they his her their who what him them then when into after "
           "while about where there so up out one also all".split())
SUFFIXES = ("ational", "ization", "fulness", "ousness", "iveness", "ations", "ation", "ments", "ment",
            "ings", "ing", "edly", "ness", "ies", "ied", "ers", "est", "ed", "er", "ly", "es", "s")


def stem(w):
    """A tiny stemmer: chop a common ending if a decent root is left."""
    for suf in SUFFIXES:
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[:-len(suf)]
    return w


def tokens(text, stemmed=False):
    words = [t for t in WORD.findall(text.lower()) if t not in STOP]
    return [stem(t) for t in words] if stemmed else words


def build(rows, stemmed):
    vocab, terms, docs, counts, lengths = {}, array.array("i"), array.array("i"), array.array("H"), array.array("i")
    for d, (title, plot) in enumerate(rows):
        words = tokens(f"{title} {title} {plot}", stemmed)  # title counted twice: it matters more
        lengths.append(len(words))
        for word, n in Counter(words).items():
            terms.append(vocab.setdefault(word, len(vocab)))
            docs.append(d)
            counts.append(min(n, 65535))
    terms = np.frombuffer(terms, dtype=np.int32)
    order = np.argsort(terms, kind="stable")
    offsets = np.concatenate([[0], np.cumsum(np.bincount(terms, minlength=len(vocab)))])
    name = "stem" if stemmed else "plain"
    np.savez(HERE / f"index_{name}.npz", docs=np.frombuffer(docs, dtype=np.int32)[order],
             counts=np.frombuffer(counts, dtype=np.uint16)[order], offsets=offsets,
             lengths=np.frombuffer(lengths, dtype=np.int32))
    (HERE / f"vocab_{name}.json").write_text(json.dumps(vocab), encoding="utf-8")
    print(f"{name}: {len(vocab):,} different words", flush=True)


if __name__ == "__main__":
    csv.field_size_limit(sys.maxsize if sys.maxsize < 2**31 else 2**31 - 1)
    rows, meta = [], []
    with SOURCE.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            title = r["Title"].strip()
            rows.append((title, r["Plot"]))
            meta.append(dict(title=title, year=int(r["Release Year"]), origin=r["Origin/Ethnicity"],
                             genre=r["Genre"], summary=r["PlotSummary"]))
    print(f"{len(rows):,} movies", flush=True)
    (HERE / "movies.json").write_text(json.dumps(meta), encoding="utf-8")
    for stemmed in (False, True):
        build(rows, stemmed)

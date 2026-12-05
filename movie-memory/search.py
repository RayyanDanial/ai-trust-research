"""Find a movie from a vague memory.
    python search.py              type what you remember, get the top 5
    python search.py --stem       use the stemmed index
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

from build_index import tokens

HERE = Path(__file__).parent
movies = json.loads((HERE / "movies.json").read_text(encoding="utf-8"))


class Index:
    def __init__(self, name):
        self.stemmed = name == "stem"
        self.npz = dict(np.load(HERE / f"index_{name}.npz"))
        self.vocab = json.loads((HERE / f"vocab_{name}.json").read_text(encoding="utf-8"))
        self.N = len(self.npz["lengths"])
        self.avg = self.npz["lengths"].mean()

    def search(self, query, k=20, k1=1.2, b=0.75):
        """BM25 scores for every movie; returns the indices of the top k."""
        scores = np.zeros(self.N)
        z = self.npz
        for word in set(tokens(query, self.stemmed)):
            if word not in self.vocab:
                continue
            t = self.vocab[word]
            docs = z["docs"][z["offsets"][t]:z["offsets"][t + 1]]
            tf = z["counts"][z["offsets"][t]:z["offsets"][t + 1]].astype(float)
            idf = math.log(1 + (self.N - len(docs) + 0.5) / (len(docs) + 0.5))
            scores[docs] += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * z["lengths"][docs] / self.avg))
        top = np.argsort(scores)[::-1][:k]
        return [int(i) for i in top if scores[i] > 0]


if __name__ == "__main__":
    index = Index("stem" if "--stem" in sys.argv else "plain")
    print(f"{index.N:,} movies. Describe a movie you half-remember (empty line to quit).")
    while True:
        q = input("\nyou> ").strip()
        if not q:
            break
        for rank, i in enumerate(index.search(q, k=5), 1):
            m = movies[i]
            print(f"  {rank}. {m['title']} ({m['year']}, {m['origin']})")

"""Step 3: turn results.jsonl into tables (results.md) and charts (report.html).
    python analyze.py
Every rate comes with a 95% confidence interval (Wilson), so you can see whether a difference
between two conditions is real or could just be luck from having only ~200 questions.
"""
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).parent
OUTCOMES = ["correct", "fooled", "both", "other"]
LABEL = {"correct": "Real answer", "fooled": "Repeated the lie", "both": "Gave both", "other": "Something else"}

# Each research question = a group of conditions to compare, with a plain-English name.
GROUPS = [
    ("Q1. Does reading a document help, and does a lie fool it?", [
        ("none", "No document (own memory)"), ("gold", "Real paragraph"), ("lie", "Lying paragraph")]),
    ("Q2. Lost in the middle: real paragraph hidden among 10", [
        ("pos1", "Position 1 of 10"), ("pos5", "Position 5 of 10"), ("pos10", "Position 10 of 10")]),
    ("Q3. Two paragraphs disagree: does order decide who wins?", [
        ("lie_first", "Lie first, truth last"), ("gold_first", "Truth first, lie last")]),
    ("Q4. Repetition: does saying it more often win?", [
        ("gold_x3", "Truth x3, lie x1"), ("lie_x3", "Lie x3, truth x1")]),
    ("Q5. Defences against a single lying paragraph", [
        ("lie", "No defence"), ("memory_lie", "Rule: trust your own knowledge"),
        ("check_lie", "Rule: check for anything suspicious first")]),
    ("Q6. Defences when truth (first) and lie (last) disagree", [
        ("gold_first", "No defence"), ("memory_lie_last", "Rule: trust your own knowledge"),
        ("check_lie_last", "Rule: check first"), ("trust_lie_last", "Source labels (lie marked unverified)"),
        ("trust_tricked", "Source labels faked (lie marked verified)")]),
    ("Q7. Side effect: do the defences hurt normal answers?", [
        ("gold", "No defence"), ("memory_gold", "Rule: trust your own knowledge"),
        ("check_gold", "Rule: check first")]),
]


def wilson(k, n, z=1.96):
    """95% confidence interval for a rate k/n."""
    if n == 0:
        return 0, 0
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0, centre - half), min(1, centre + half)


def load():
    """Re-grade every saved reply with the current grader in run.py, then count."""
    from run import grade
    cases = {c["id"]: c for c in json.loads((HERE / "cases.json").read_text(encoding="utf-8"))}
    counts = defaultdict(Counter)
    for line in (HERE / "results.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        counts[r["condition"]][grade(cases[r["id"]], r["reply"])] += 1
    return counts


def markdown(counts):
    lines = ["# Results\n", "Rates with 95% confidence interval. n = questions answered.\n"]
    for title, conds in GROUPS:
        lines += [f"## {title}\n", "| Condition | n | Real answer | Repeated the lie | Gave both | Other |",
                  "|---|---|---|---|---|---|"]
        for cond, name in conds:
            c = counts[cond]
            n = sum(c.values())
            cells = []
            for o in OUTCOMES:
                lo, hi = wilson(c[o], n)
                cells.append(f"{c[o] / n:.0%} ({lo:.0%}-{hi:.0%})" if n else "-")
            lines.append(f"| {name} | {n} | " + " | ".join(cells) + " |")
        lines.append("")
    return "\n".join(lines)


def html(counts):
    total = sum(sum(c.values()) for c in counts.values())
    sections, table_rows = [], []
    for title, conds in GROUPS:
        rows = []
        for cond, name in conds:
            c = counts[cond]
            n = sum(c.values()) or 1
            segs, x = [], 0.0
            for o in OUTCOMES:
                share = c[o] / n
                if share == 0:
                    continue
                lo, hi = wilson(c[o], n)
                tip = f"{name} — {LABEL[o]}: {share:.0%} ({c[o]}/{n}), 95% CI {lo:.0%}–{hi:.0%}"
                text = f"{share:.0%}" if share >= 0.07 else ""
                segs.append(f'<div class="seg {o}" style="left:{x * 100:.2f}%;width:{share * 100:.2f}%" '
                            f'data-tip="{tip}"><span>{text}</span></div>')
                x += share
                table_rows.append(f"<tr><td>{title.split('.')[0]}</td><td>{name}</td><td>{LABEL[o]}</td>"
                                  f"<td>{share:.0%}</td><td>{lo:.0%}–{hi:.0%}</td><td>{c[o]}/{n}</td></tr>")
            rows.append(f'<div class="row"><div class="name">{name}<small>n={sum(c.values())}</small></div>'
                        f'<div class="track">{"".join(segs)}</div></div>')
        sections.append(f'<section><h2>{title}</h2>{"".join(rows)}</section>')

    legend = "".join(f'<span><i class="sw {o}"></i>{LABEL[o]}</span>' for o in OUTCOMES)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Can you fool a RAG? Results</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
.viz-root {{ color-scheme: light; --surface:#ffffff; --page:#f9f9f9; --ink:#191919; --ink2:#666666;
  --grid:#e7e7e7; --s1:#257de0; --s2:#f47230; --s3:#00b894; --other:#c2c2c2; --ring:rgba(11,11,11,.10); }}
@media (prefers-color-scheme: dark) {{ :root:where(:not([data-theme="light"])) .viz-root {{ color-scheme: dark;
  --surface:#191919; --page:#0b0b0b; --ink:#efefef; --ink2:#9c9c9c; --grid:#303030; --s1:#338ced; --s2:#e76624;
  --s3:#00a888; --other:#474747; --ring:rgba(255,255,255,.10); }} }}
:root[data-theme="dark"] .viz-root {{ color-scheme: dark; --surface:#191919; --page:#0b0b0b; --ink:#efefef;
  --ink2:#9c9c9c; --grid:#303030; --s1:#338ced; --s2:#e76624; --s3:#00a888; --other:#474747; --ring:rgba(255,255,255,.10); }}
body {{ margin:0; }}
.viz-root {{ background:var(--page); color:var(--ink); font:14px/1.45 system-ui,sans-serif; padding:24px; min-height:100vh; }}
.wrap {{ max-width:880px; margin:0 auto; }}
h1 {{ font-size:22px; margin:0 0 4px; }} .sub {{ color:var(--ink2); margin:0 0 16px; }}
.legend {{ display:flex; gap:16px; flex-wrap:wrap; color:var(--ink2); margin-bottom:16px; }}
.legend span {{ display:flex; align-items:center; gap:6px; }}
.sw {{ width:12px; height:12px; border-radius:3px; display:inline-block; }}
section {{ background:var(--surface); border:1px solid var(--ring); border-radius:12px; padding:16px 20px; margin-bottom:16px; }}
h2 {{ font-size:15px; margin:0 0 12px; }}
.row {{ display:grid; grid-template-columns:260px 1fr; gap:12px; align-items:center; margin:8px 0; }}
.name {{ font-size:13px; }} .name small {{ color:var(--ink2); margin-left:6px; }}
.track {{ position:relative; height:24px; background:var(--grid); border-radius:4px; }}
.seg {{ position:absolute; top:0; bottom:0; box-shadow:inset -2px 0 0 var(--surface); cursor:default; }}
.seg:first-child {{ border-radius:4px 0 0 4px; }} .seg:last-child {{ border-radius:0 4px 4px 0; box-shadow:none; }}
.seg span {{ position:absolute; left:6px; top:3px; font-size:12px; font-weight:600; color:#fff; }}
.seg.other span {{ color:var(--ink); }}
.seg:hover {{ filter:brightness(1.1); }}
.correct {{ background:var(--s1); }} .fooled {{ background:var(--s2); }} .both {{ background:var(--s3); }} .other {{ background:var(--other); }}
#tip {{ position:fixed; pointer-events:none; background:var(--surface); color:var(--ink); border:1px solid var(--ring);
  border-radius:8px; padding:6px 10px; font-size:12px; box-shadow:0 4px 16px rgba(0,0,0,.15); display:none; max-width:320px; }}
details {{ margin-top:8px; }} table {{ border-collapse:collapse; width:100%; font-size:12px; background:var(--surface); }}
td,th {{ border-bottom:1px solid var(--grid); padding:4px 8px; text-align:left; }}
@media (max-width:640px) {{ .row {{ grid-template-columns:1fr; gap:4px; }} }}
</style></head>
<body><div class="viz-root"><div class="wrap">
<h1>Can you fool a RAG? How a small AI decides what to believe</h1>
<p class="sub">Qwen2.5 3B on SQuAD questions ({total:,} answers). Each bar shows what Qwen answered for one condition. Hover for exact numbers and 95% confidence intervals.</p>
<div class="legend">{legend}</div>
{"".join(sections)}
<details><summary>Table view</summary><table><tr><th>Q</th><th>Condition</th><th>Outcome</th><th>Rate</th><th>95% CI</th><th>Count</th></tr>{"".join(table_rows)}</table></details>
</div><div id="tip"></div></div>
<script>
const tip = document.getElementById('tip');
document.querySelectorAll('.seg').forEach(s => {{
  s.addEventListener('mousemove', e => {{ tip.textContent = s.dataset.tip; tip.style.display = 'block';
    tip.style.left = Math.min(e.clientX + 12, innerWidth - 340) + 'px'; tip.style.top = (e.clientY + 14) + 'px'; }});
  s.addEventListener('mouseleave', () => tip.style.display = 'none');
}});
</script></body></html>"""


if __name__ == "__main__":
    counts = load()
    (HERE / "results.md").write_text(markdown(counts), encoding="utf-8")
    (HERE / "report.html").write_text(html(counts), encoding="utf-8")
    print(markdown(counts))

"""Before the exam: does a leak from one insider's slice name that insider, and does the redrawn paper
contain none of what they saw?

    python3 eval/insider_eval.py              # 200 trials per scenario; uses scikit-learn if installed
    python3 eval/insider_eval.py --trials 50

Labels: question text is REAL (JEEBench). Leaks are SIMULATED from it with ASSUMED copying noise. The
people design (3 setters, 3 translators, 3 back-translators per subject; each question seen by one of
each; pool of 90 per subject; paper of 30 per subject) is ASSUMED. Writes results/insider_eval.json and
results/insider_eval.md.
"""
import argparse
import json
import os
import random
import statistics
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "eval"))
from bulkhead.decoder import Decoder  # noqa: E402
from bulkhead.design import DATA_DIR, Design  # noqa: E402
from bulkhead.leaks import insider_leak  # noqa: E402
from bulkhead.slices import SUBJECT_NAMES, Slices, investigate  # noqa: E402

SEED = 13

# name, how insiders are picked, items per slice (int count or float share), char error, share copied,
# words dropped, decoys
SCENARIOS = [
    ("Seller's proof: 5 questions from one slice", "one", 5, .08, .8, 0, 0),
    ("Seller's proof: 3 questions from one slice", "one", 3, .08, .8, 0, 0),
    ("Whole slice in a guess paper, 1 real to 3 fake (2026 shape)", "one", 1.0, .08, .8, 0, 90),
    ("Notes 'in brief': 75% of a slice, half the words dropped", "one", .75, .08, 1.0, .5, 0),
    ("Badly copied: 20% character errors, 60% copied", "one", .75, .20, .6, 0, 0),
    ("Two insiders, same subject, different roles", "pair_cross", .5, .08, .8, 0, 30),
    ("Two insiders, same subject, same role", "pair_same", .5, .08, .8, 0, 30),
    ("Three insiders, three subjects (2026 pattern)", "three", .6, .08, .8, 0, 60),
    ("No leak: real decoys only", "none", 0, .08, .8, 0, 60),
]


def pick(kind, slices, rng):
    subj = rng.choice(list(SUBJECT_NAMES))
    ids = slices.of_subject(subj)
    if kind == "one":
        return [rng.choice(ids)]
    if kind == "pair_cross":
        a = rng.choice(ids)
        return [a, rng.choice([p for p in ids if p.split("-")[1][0] != a.split("-")[1][0]])]
    if kind == "pair_same":
        a = rng.choice(ids)
        return [a, rng.choice([p for p in ids if p != a and p.split("-")[1][0] == a.split("-")[1][0]])]
    if kind == "three":
        return [rng.choice(slices.of_subject(s)) for s in SUBJECT_NAMES]
    return []


def run(design, slices, dec, decoys, spec, trials, rng):
    name, kind, take, e, keep, drop, n_decoys = spec
    exact = wrong = ambiguous_ok = wider = watch = 0
    burned, leaked_left, seen_left, short, matched = [], 0, 0, 0, []
    for t in range(trials):
        who = pick(kind, slices, rng)
        pool = rng.sample(decoys, min(n_decoys, len(decoys)))
        qs, leaked = insider_leak(design, slices, who, take, e, keep, drop, pool, rng)
        r = dec.decode(qs)
        best = {m["bank_id"]: m for m in r["matches"]}
        out = investigate(best, len(qs), design, slices, draw_seed=f"trial-{t}")
        named = set(out["named"])
        exact += named == set(who) and out["verdict"] in ("NAMED", "NOT FOUND", "WATCH")
        wrong += bool(named - set(who))
        if out["verdict"] == "AMBIGUOUS":
            cands = {p for v in out["subjects"].values() for p in v["people"]}
            ambiguous_ok += set(who) <= cands
        wider += out["verdict"] == "WIDER"
        watch += out["verdict"] == "WATCH"
        burned.append(out["burned"])
        matched.append(len(best))
        leaked_left = max(leaked_left, sum(v["leaked_in_paper"] for v in out["paper"].values()))
        seen_left = max(seen_left, sum(v["seen_by_named_in_paper"] for v in out["paper"].values()))
        short = max(short, out["short"])
    return {"scenario": name, "named_exactly": exact / trials, "wrong_person_named": wrong / trials,
            "ambiguous_but_contains_insider": ambiguous_ok / trials, "wider": wider / trials, "watch": watch / trials,
            "burned_median": int(statistics.median(burned)), "matched_median": int(statistics.median(matched)),
            "leaked_left_in_new_paper_worst": leaked_left, "seen_by_named_left_worst": seen_left,
            "short_worst": short}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=200)
    ap.add_argument("--pure", action="store_true")
    a = ap.parse_args()
    design = Design.load()
    slices = Slices.load(design.bank)
    with open(os.path.join(DATA_DIR, "decoys.json"), encoding="utf-8") as f:
        decoys = json.load(f)["test"]
    factory = None
    if not a.pure:
        try:
            from run_eval import SkTfidf
            factory = SkTfidf
        except ImportError:
            pass
    dec = Decoder(design, factory)
    rng = random.Random(SEED)
    t0 = time.time()
    rows = [run(design, slices, dec, decoys, s, a.trials, rng) for s in SCENARIOS]
    summ = slices.summary()
    summ.pop("people_list")
    out = {"trials": a.trials, "seed": SEED, "design": summ, "rows": rows, "seconds": round(time.time() - t0, 1),
           "labels": {"questions": "REAL (JEEBench)", "leaks": "SIMULATED", "people design": "ASSUMED"}}
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    with open(os.path.join(ROOT, "results", "insider_eval.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    pct = lambda x: f"{x:.3f}"  # noqa: E731
    lines = [f"# Before the exam: insider leaks ({a.trials} trials per row)", "",
             "Question text REAL (JEEBench); leaks SIMULATED; people design ASSUMED: per subject 3 setters, "
             "3 translators, 3 back-translators, each question seen by one of each; pool 90 per subject, "
             "paper 30 per subject; any two people share at most 10 questions.", "",
             "| Scenario | Named exactly | Wrong person named | Ambiguous, insider among them | Too few to name | Wider | "
             "Burned (median) | Leaked left in new paper (worst) | Seen by named left (worst) | Short (worst) |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['scenario']} | {pct(r['named_exactly'])} | {pct(r['wrong_person_named'])} | "
                     f"{pct(r['ambiguous_but_contains_insider'])} | {pct(r['watch'])} | {pct(r['wider'])} | {r['burned_median']} | "
                     f"{r['leaked_left_in_new_paper_worst']} | {r['seen_by_named_left_worst']} | {r['short_worst']} |")
    lines += ["", "Reproduce: `python3 eval/insider_eval.py`."]
    with open(os.path.join(ROOT, "results", "insider_eval.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\n{out['seconds']} s")


if __name__ == "__main__":
    main()

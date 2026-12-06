"""After the exam, no leaked paper found: do the results alone name the insider whose slice was used?

    python3 eval/scan_eval.py              # 30 exams per scenario, 10,000 candidates each (needs numpy)

Labels: the pool, slices and the drawn paper are the real design (people.json, JEE questions). Candidate
responses are SIMULATED from an ASSUMED 2PL model (a ~ U(0.8, 1.6), b ~ N(0, 1), ability ~ N(0, 1)), with
candidates spread over 20 cities. Beneficiaries answer the leaked slice's questions in the paper
correctly with probability 0.95. Writes results/scan_eval.json and results/scan_eval.md.
"""
import argparse
import json
import os
import statistics
import sys
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from bulkhead.design import Design  # noqa: E402
from bulkhead.scan import scan, simulate  # noqa: E402
from bulkhead.slices import SUBJECT_NAMES, Slices, draw  # noqa: E402

SEED = 17
N = 10_000
# name, leakers, beneficiaries per leaker, share of slice told, concentrated in one city
SCENARIOS = [
    ("Tuition batch of 25, one city", ["chem-B2"], 25, 1.0, True),
    ("Tuition batch of 10, one city", ["chem-B2"], 10, 1.0, True),
    ("Told only 60% of the slice, batch of 25", ["chem-B2"], 25, 0.6, True),
    ("Sold across the country to 100 (1%)", ["chem-B2"], 100, 1.0, False),
    ("Sold across the country to 50 (0.5%)", ["chem-B2"], 50, 1.0, False),
    ("Two insiders, two subjects, two cities", ["chem-B2", "phy-T1"], 25, 1.0, True),
    ("No leak", [], 0, 1.0, True),
]


def paper_and_slices(slices):
    paper = []
    for subj in SUBJECT_NAMES:
        drawn, _, _ = draw(slices.pool[subj], set(), slices.paper_per_subject, f"exam-morning:{subj}")
        paper += drawn
    return paper, {p: [i for i, q in enumerate(paper) if q in slices.holdings[p]] for p in slices.people}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=30)
    a = ap.parse_args()
    design = Design.load()
    slices = Slices.load(design.bank)
    paper, ps = paper_and_slices(slices)
    rng = np.random.default_rng(SEED)
    rows, t0 = [], time.time()
    for name, leakers, m, share, conc in SCENARIOS:
        right = wrong = city_ok = 0
        recall, honest = [], []
        for _ in range(a.trials):
            X, ia, ib, benef, groups = simulate(paper, slices.holdings, leakers, N, m, rng, share=share,
                                                concentrated=conc)
            r = scan(X, ia, ib, ps, groups)
            got = [x["slice"] for x in r["named"]]
            right += set(got) == set(leakers)
            wrong += bool(set(got) - set(leakers))
            all_b = set().union(*benef.values()) if benef else set()
            flagged = set(f for x in r["named"] for f in x["flagged"])
            if all_b:
                recall.append(len(flagged & all_b) / len(all_b))
            honest.append(len(flagged - all_b))
            if conc and leakers:
                want = {li % 20 for li in range(len(leakers))}
                seen = {g for x in r["named"] for g in x["groups"]}
                city_ok += want <= seen
        rows.append({"scenario": name, "right_insiders_named": right / a.trials,
                     "wrong_insider_named": wrong / a.trials,
                     "city_named": (city_ok / a.trials) if (conc and leakers) else None,
                     "beneficiaries_flagged": round(statistics.mean(recall), 3) if recall else None,
                     "honest_flagged_median": int(statistics.median(honest)),
                     "honest_flagged_worst": max(honest)})
        print(rows[-1], flush=True)
    out = {"trials": a.trials, "candidates": N, "cities": 20, "seed": SEED, "paper": len(paper),
           "slice_items_in_paper": {p: len(v) for p, v in ps.items()}, "rows": rows,
           "seconds": round(time.time() - t0, 1),
           "labels": {"design": "REAL people.json and JEE pool", "responses": "SIMULATED (2PL, ASSUMED)"}}
    with open(os.path.join(ROOT, "results", "scan_eval.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    f3 = lambda x: "n/a" if x is None else f"{x:.3f}"  # noqa: E731
    lines = [f"# After the exam, no leaked paper: the results scan ({a.trials} simulated exams per row, "
             f"{N:,} candidates in 20 cities)", "",
             "Pool, slices and drawn paper: the real design. Responses SIMULATED (2PL, ASSUMED). A slice is "
             "named only below a family-wise error of 1e-6.", "",
             "| Scenario | Right insider(s) named | Wrong insider named | City named | Beneficiaries flagged | "
             "Honest candidates flagged (median / worst) |", "|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['scenario']} | {f3(r['right_insiders_named'])} | {f3(r['wrong_insider_named'])} | "
                     f"{f3(r['city_named'])} | {f3(r['beneficiaries_flagged'])} | "
                     f"{r['honest_flagged_median']} / {r['honest_flagged_worst']} |")
    lines += ["", "Flagged candidates are a list for review and re-test, not a finding of cheating.",
              "Reproduce: `python3 eval/scan_eval.py`."]
    with open(os.path.join(ROOT, "results", "scan_eval.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()

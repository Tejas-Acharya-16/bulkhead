"""Precompute the results-scan demo for the web page: public/samples/scan-demo.json.

The scan needs numpy and runs as an offline batch job on a results file, so the page shows these
SIMULATED exams (10,000 candidates in 20 cities, ASSUMED 2PL responses) rather than running it live.
    python3 scripts/make_scan_demo.py
"""
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "eval"))
from bulkhead.design import Design  # noqa: E402
from bulkhead.scan import scan, simulate  # noqa: E402
from bulkhead.slices import Slices  # noqa: E402
from scan_eval import paper_and_slices  # noqa: E402

N, CITIES = 10_000, 20
DEMOS = [
    ("batch", "A tuition batch of 25 in City 1 was fed one slice", ["chem-B2"], 25, True, 3),
    ("national", "100 buyers across the country", ["chem-B2"], 100, False, 4),
    ("two", "Two insiders, two cities", ["chem-B2", "phy-T1"], 25, True, 5),
    ("none", "No leak at all", [], 0, True, 6),
]


def main():
    design = Design.load()
    slices = Slices.load(design.bank)
    paper, ps = paper_and_slices(slices)
    out = {"candidates": N, "cities": CITIES, "people": [slices.label(p) for p in sorted(slices.people)],
           "ids": sorted(slices.people), "slice_items_in_paper": {p: len(v) for p, v in ps.items()},
           "paper_size": len(paper), "label": "SIMULATED results (2PL, ASSUMED); real pool and slices",
           "demos": []}
    for key, title, leakers, m, conc, seed in DEMOS:
        rng = np.random.default_rng(seed)
        X, a, b, benef, groups = simulate(paper, slices.holdings, leakers, N, m, rng, concentrated=conc,
                                          n_groups=CITIES)
        r = scan(X, a, b, ps, groups)
        grid = {s: [r["table"][s]["groups"][g][0] for g in range(CITIES)] for s in sorted(r["table"])}
        sizes = [int((groups == g).sum()) for g in range(CITIES)]
        all_b = set().union(*benef.values()) if benef else set()
        named = [{"slice": x["slice"], "label": slices.label(x["slice"]), "cities": [g + 1 for g in x["groups"]],
                  "national": x["national"], "flagged": x["count"],
                  "fed_and_flagged": len(set(x["flagged"]) & all_b),
                  "expected_by_chance": x["expected_by_chance"], "p": x["p_bonferroni"]} for x in r["named"]]
        out["demos"].append({"key": key, "title": title, "grid": grid, "city_sizes": sizes, "named": named,
                             "truth": {"insiders": [slices.label(p) for p in leakers] or ["nobody"],
                                       "fed": len(all_b),
                                       "cities": sorted({li % CITIES + 1 for li in range(len(leakers))}) if conc and leakers else []},
                             "p_flag": r["p_flag"], "alpha": r["alpha"], "tests": r["tests"]})
        print(key, [(n["label"], n["cities"], n["flagged"], n["fed_and_flagged"]) for n in named])
    with open(os.path.join(ROOT, "public", "samples", "scan-demo.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"))


if __name__ == "__main__":
    main()

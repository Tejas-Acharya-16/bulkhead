"""Before the exam: the slice design's guarantees and the investigator's verdicts."""
import json
import os
import random
import sys
import unittest
from itertools import combinations

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from bulkhead.decoder import Decoder  # noqa: E402
from bulkhead.design import DATA_DIR, Design  # noqa: E402
from bulkhead.leaks import insider_leak  # noqa: E402
from bulkhead.slices import SUBJECT_NAMES, Slices, build, commitment, investigate  # noqa: E402


class SliceDesign(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.design = Design.load()
        cls.slices = Slices.load(cls.design.bank)

    def test_committed_file_matches_a_fresh_build(self):
        fresh = build(self.design.bank, seed=self.slices.seed)
        self.assertEqual(commitment(fresh["people"]), self.slices.commitment)

    def test_every_question_seen_by_one_of_each_role(self):
        for subj in SUBJECT_NAMES:
            for q in self.slices.pool[subj]:
                holders = [p for p in self.slices.of_subject(subj) if q in self.slices.holdings[p]]
                self.assertEqual(sorted(p.split("-")[1][0] for p in holders), ["B", "S", "T"])

    def test_overlap_bound(self):
        for subj in SUBJECT_NAMES:
            for a, b in combinations(self.slices.of_subject(subj), 2):
                shared = len(self.slices.holdings[a] & self.slices.holdings[b])
                same_role = a.split("-")[1][0] == b.split("-")[1][0]
                self.assertEqual(shared, 0) if same_role else self.assertLessEqual(shared, 10)

    def test_one_insider_never_empties_the_pool(self):
        for p in self.slices.people:
            subj = self.slices.people[p]["subject"]
            left = len(self.slices.pool[subj]) - len(self.slices.holdings[p])
            self.assertGreaterEqual(left, 2 * self.slices.paper_per_subject)

    def test_tampered_assignment_is_refused(self):
        with open(os.path.join(DATA_DIR, "people.json"), encoding="utf-8") as f:
            data = json.load(f)
        a, b = data["people"][0]["items"][0], data["people"][1]["items"][0]
        data["people"][0]["items"][0], data["people"][1]["items"][0] = b, a
        with self.assertRaises(ValueError):
            Slices(data, self.design.bank)


class Investigator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.design = Design.load()
        cls.slices = Slices.load(cls.design.bank)
        cls.dec = Decoder(cls.design)
        with open(os.path.join(DATA_DIR, "decoys.json"), encoding="utf-8") as f:
            cls.decoys = json.load(f)["test"]

    def run_leak(self, who, take, seed, decoys=0):
        rng = random.Random(seed)
        qs, _ = insider_leak(self.design, self.slices, who, take, 0.05, 0.85, 0.0, rng.sample(self.decoys, decoys), rng)
        best = {m["bank_id"]: m for m in self.dec.decode(qs)["matches"]}
        return investigate(best, len(qs), self.design, self.slices)

    def test_five_questions_name_the_holder_and_the_redraw_is_clean(self):
        out = self.run_leak(["chem-B2"], 5, 1)
        self.assertEqual(out["verdict"], "NAMED")
        self.assertEqual(out["named"], ["chem-B2"])
        self.assertEqual(out["paper"]["chem"]["leaked_in_paper"], 0)
        self.assertEqual(out["paper"]["chem"]["seen_by_named_in_paper"], 0)
        self.assertEqual(out["short"], 0)

    def test_three_experts_three_subjects(self):
        out = self.run_leak(["chem-B2", "phy-T1", "math-S3"], 0.6, 2, decoys=30)
        self.assertEqual(sorted(out["named"]), ["chem-B2", "math-S3", "phy-T1"])

    def test_no_leak_names_nobody(self):
        out = self.run_leak([], 0, 3, decoys=40)
        self.assertIn(out["verdict"], ("NOT FOUND", "WATCH"))
        self.assertEqual(out["named"], [])

    def test_one_match_is_only_watched(self):
        out = self.run_leak(["phy-S1"], 1, 4)
        self.assertEqual(out["verdict"], "WATCH")
        self.assertEqual(out["burned"], 1)


class ResultsScan(unittest.TestCase):
    def test_scan_names_the_fed_slice_and_nothing_without_a_leak(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("numpy not installed (the scan is an offline batch tool)")
        from bulkhead.scan import scan, simulate
        from bulkhead.slices import draw
        design = Design.load()
        slices = Slices.load(design.bank)
        paper = []
        for subj in SUBJECT_NAMES:
            paper += draw(slices.pool[subj], set(), slices.paper_per_subject, f"exam-morning:{subj}")[0]
        ps = {p: [i for i, q in enumerate(paper) if q in slices.holdings[p]] for p in slices.people}
        rng = np.random.default_rng(3)
        X, a, b, _, groups = simulate(paper, slices.holdings, ["chem-B2"], 4000, 25, rng)
        self.assertEqual([x["slice"] for x in scan(X, a, b, ps, groups)["named"]], ["chem-B2"])
        X, a, b, _, groups = simulate(paper, slices.holdings, [], 4000, 0, rng)
        self.assertEqual(scan(X, a, b, ps, groups)["named"], [])


if __name__ == "__main__":
    unittest.main()

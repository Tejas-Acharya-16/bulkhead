"""Before the exam: every insider holds a different slice of the question pool.

The 2026 NEET-UG leak came from three subject experts during translation and back-translation, a stage
where, the CBI said, "a single expert can see all four of the final master sets". Bulkhead removes that
stage's all-access view:

1. The pool holds three questions for every slot in the paper. Each question is seen by three people
   (its setter, its translator and its back-translator), chosen by a fixed design so that every person
   sees one third of their subject's pool and any two people share at most a ninth of it.
2. Nobody sees the paper. Software draws it from the pool on the morning of the exam.
3. A leak found before then (a seller's proof sample, a guess paper, a student's report) is matched to
   the pool. The person whose slice explains it is named, and everything they ever saw is burned: struck
   from the draw. By design, what one insider did not see still fills the paper.

Same truth/speed split as decoder.py: the verdict depends only on which pool questions appear and on
the published assignment. Text matching only adds speed.
"""
import hashlib
import json
import os
import random
from collections import Counter
from itertools import combinations

from .decoder import poisson_tail
from .design import DATA_DIR

ROLES = (("S", "setter"), ("T", "translator"), ("B", "back-translator"))
SUBJECT_NAMES = {"phy": "Physics", "chem": "Chemistry", "math": "Maths"}
SEATS = 3                   # people per role per subject (ASSUMED): 3 x 3 roles x 3 subjects = 27 people
PAPER_PER_SUBJECT = 30      # questions per subject in the drawn paper (ASSUMED); the pool holds 3x this
MIN_TO_NAME = 3             # fewer matches in a subject than this: burn only those questions and watch


def assign(item_ids, seed):
    """Give each question a setter i, a translator j and a back-translator k.

    i = t mod 3, j = (t div 3) mod 3, k = (i + j + t div 9) mod 3 over a seeded shuffle of the pool.
    Every person gets a third of the pool, every pair from different roles shares exactly a ninth of it
    (a resolvable design), and two people in the same role share nothing.
    """
    ids = list(item_ids)
    random.Random(seed).shuffle(ids)
    out = {}
    for t, qid in enumerate(ids):
        i, j = t % SEATS, (t // SEATS) % SEATS
        k = (i + j + t // (SEATS * SEATS)) % SEATS
        out[qid] = (i, j, k)
    return out


def build(bank, seed=2027):
    """People, their slices and the commitment, from the bank (the pool)."""
    people = {}
    for subj in SUBJECT_NAMES:
        ids = sorted(b["id"] for b in bank if b["subject"] == subj)
        for qid, seats in assign(ids, f"{seed}:{subj}").items():
            for (code, role), s in zip(ROLES, seats):
                pid = f"{subj}-{code}{s + 1}"
                p = people.setdefault(pid, {"id": pid, "subject": subj, "role": role, "seat": s + 1, "items": []})
                p["items"].append(qid)
    for p in people.values():
        p["items"].sort()
    return {"seed": seed, "paper_per_subject": PAPER_PER_SUBJECT, "people": sorted(people.values(), key=lambda p: p["id"])}


def commitment(people):
    canon = json.dumps([[p["id"], p["items"]] for p in people], separators=(",", ":"), sort_keys=True)
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


class Slices:
    def __init__(self, data, bank):
        self.people = {p["id"]: p for p in data["people"]}
        self.holdings = {pid: set(p["items"]) for pid, p in self.people.items()}
        self.paper_per_subject = data["paper_per_subject"]
        self.seed = data["seed"]
        self.pool = {s: sorted(b["id"] for b in bank if b["subject"] == s) for s in SUBJECT_NAMES}
        self.subject_of = {b["id"]: b["subject"] for b in bank}
        self.commitment = commitment(data["people"])
        if data.get("commitment") and data["commitment"] != self.commitment:
            raise ValueError("The people-slice assignment does not match its published commitment.")

    @classmethod
    def load(cls, bank, data_dir=DATA_DIR):
        with open(os.path.join(data_dir, "people.json"), encoding="utf-8") as f:
            return cls(json.load(f), bank)

    def of_subject(self, subj):
        return [pid for pid, p in self.people.items() if p["subject"] == subj]

    def label(self, pid):
        p = self.people[pid]
        return f"{SUBJECT_NAMES[p['subject']]} {p['role']} {p['seat']}"

    def overlap_table(self):
        """Largest number of questions any two people share, per subject (the design's guarantee)."""
        out = {}
        for s in SUBJECT_NAMES:
            ids = self.of_subject(s)
            out[s] = max(len(self.holdings[a] & self.holdings[b]) for a, b in combinations(ids, 2))
        return out

    def summary(self):
        return {
            "people": len(self.people),
            "per_subject": {s: len(self.of_subject(s)) for s in SUBJECT_NAMES},
            "pool_per_subject": {s: len(v) for s, v in self.pool.items()},
            "slice_size": {s: len(self.holdings[self.of_subject(s)[0]]) for s in SUBJECT_NAMES},
            "paper_per_subject": self.paper_per_subject,
            "max_pair_overlap": self.overlap_table(),
            "roles": [r for _, r in ROLES],
            "seats_per_role": SEATS,
            "commitment": self.commitment,
            "people_list": [{"id": pid, "label": self.label(pid), "subject": p["subject"], "role": p["role"],
                             "seat": p["seat"], "slice": len(p["items"])} for pid, p in sorted(self.people.items())],
        }


def slack_for(n_questions, design, subjects=3):
    """Matches that chance alone could add to one subject, at the decoder's alpha (Poisson bound)."""
    lam = n_questions * design.false_match_upper / subjects
    k = 0
    while poisson_tail(k + 1, lam) > design.alpha:
        k += 1
    return k


def explain_subject(matched, people_ids, holdings, slack):
    """Smallest set of people (1 or 2) whose slices hold every matched question but `slack`.

    Returns (verdict, [people], ranked hits). NAMED: exactly one smallest explanation. AMBIGUOUS: several
    explanations of the same size (all are listed). WIDER: no one or two people explain it, so the
    leak came from three or more insiders or from someone with all-access.
    """
    n = len(matched)
    hits = sorted(((len(matched & holdings[p]), p) for p in people_ids), reverse=True)
    if n < MIN_TO_NAME:
        return "WATCH", [p for h, p in hits if h > 0], hits
    singles = [p for h, p in hits if h >= n - slack and h > 0]
    if singles:
        best = max(len(matched & holdings[p]) for p in singles)
        top = [p for p in singles if len(matched & holdings[p]) == best]
        return ("NAMED" if len(top) == 1 else "AMBIGUOUS"), top, hits
    pairs = []
    for a, b in combinations(people_ids, 2):
        got = len(matched & (holdings[a] | holdings[b]))
        if got >= n - slack:
            pairs.append((got, a, b))
    if pairs:
        best = max(g for g, _, _ in pairs)
        top = [(a, b) for g, a, b in pairs if g == best]
        if len(top) == 1:
            return "NAMED", list(top[0]), hits
        return "AMBIGUOUS", sorted({p for ab in top for p in ab}), hits
    return "WIDER", [], hits


def draw(pool, burned, k, seed):
    """Seeded draw of k questions from the pool minus what is burned. Anyone can re-run it from the
    published seed. Returns (drawn, spare, short)."""
    left = [q for q in pool if q not in burned]
    rng = random.Random(seed)
    drawn = sorted(rng.sample(left, min(k, len(left))))
    return drawn, len(left) - len(drawn), max(0, k - len(left))


def investigate(best_matches, n_questions, design, slices, draw_seed="exam-morning"):
    """From the decoder's matches (bank id -> match) to: who held them, what burns, the new paper."""
    by_subject = {s: set() for s in SUBJECT_NAMES}
    for qid in best_matches:
        by_subject[slices.subject_of[qid]].add(qid)
    slack = slack_for(n_questions, design)
    subjects, named, burned = {}, [], set()
    for s, matched in by_subject.items():
        if not matched:
            continue
        people_ids = slices.of_subject(s)
        verdict, who, hits = explain_subject(matched, people_ids, slices.holdings, slack)
        burn = set(matched)
        for p in (who if verdict != "WATCH" else []):
            burn |= slices.holdings[p]
        if verdict == "WIDER":
            burn |= set(slices.pool[s])          # cannot bound it: the whole subject pool is burned
        burned |= burn
        named += who if verdict == "NAMED" else []
        subjects[s] = {
            "matched": len(matched), "verdict": verdict, "people": who,
            "labels": [slices.label(p) for p in who],
            "hits": {p: h for h, p in hits},
            "burned": len(burn),
        }
    paper, drawn_total, short_total = {}, 0, 0
    for s in SUBJECT_NAMES:
        drawn, spare, short = draw(slices.pool[s], burned, slices.paper_per_subject, f"{draw_seed}:{s}")
        seen = set().union(*(slices.holdings[p] for p in named)) if named else set()
        paper[s] = {"drawn": len(drawn), "spare": spare, "short": short,
                    "leaked_in_paper": len(set(drawn) & by_subject[s]),
                    "seen_by_named_in_paper": len(set(drawn) & seen)}
        drawn_total += len(drawn)
        short_total += short
    any_match = any(by_subject.values())
    if not any_match:
        overall = "NOT FOUND"
    elif any(v["verdict"] == "WIDER" for v in subjects.values()):
        overall = "WIDER"
    elif any(v["verdict"] == "AMBIGUOUS" for v in subjects.values()):
        overall = "AMBIGUOUS"
    elif all(v["verdict"] == "WATCH" for v in subjects.values()):
        overall = "WATCH"
    else:
        overall = "NAMED"
    actions = actions_for(overall, subjects, paper, slices)
    return {"verdict": overall, "subjects": subjects, "named": named,
            "named_labels": [slices.label(p) for p in named],
            "burned": len(burned), "paper": paper, "paper_total": drawn_total, "short": short_total,
            "slack": slack, "actions": actions, "commitment": slices.commitment}


def actions_for(verdict, subjects, paper, slices):
    if verdict == "NOT FOUND":
        return ["No question in this text is in the pool. Nothing is burned; the draw goes ahead as planned.",
                "Reply to whoever reported it the same way as for a real leak, so a seller cannot use the "
                "report line to test whether their paper is real."]
    out = []
    for s, v in subjects.items():
        name = SUBJECT_NAMES[s]
        if v["verdict"] == "NAMED":
            who = " and ".join(v["labels"])
            out.append(f"{name}: {v['matched']} questions found, all from the slice of {who}. "
                       f"Burn everything {'they' if len(v['labels']) > 1 else 'this person'} saw: "
                       f"{v['burned']} questions struck from the draw.")
        elif v["verdict"] == "WATCH":
            out.append(f"{name}: {v['matched']} question{'s' if v['matched'] > 1 else ''} found: too few to name anyone "
                       f"(one question could be chance). Burn {'them' if v['matched'] > 1 else 'it'}, and watch the "
                       f"{len(v['people'])} people who held {'them' if v['matched'] > 1 else 'it'}.")
        elif v["verdict"] == "AMBIGUOUS":
            out.append(f"{name}: {v['matched']} questions found; {len(v['people'])} people's slices explain them "
                       f"equally ({', '.join(v['labels'])}). Burn all their slices ({v['burned']} questions) and wait "
                       "for more of the leak to tell them apart.")
        else:
            out.append(f"{name}: {v['matched']} questions found that no one or two people's slices explain. "
                       "Burn the whole subject pool and re-set it, or move this subject to a reserve pool.")
    short = sum(p["short"] for p in paper.values())
    if short:
        out.append(f"The unburned pool is {short} questions short of a full paper: set {short} new questions "
                   "or use a reserve pool for that subject.")
    else:
        out.append("Draw the paper on the exam morning from what is left: it contains none of the leaked "
                   "questions and nothing the named people saw. The exam goes ahead on time.")
    out.append("Send the matched questions and the names to investigators. A name starts an investigation; "
               "it is not a finding of guilt.")
    return out

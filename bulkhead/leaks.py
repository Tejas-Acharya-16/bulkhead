"""Simulated leak copies for tests and the demo. Every output here is SIMULATED.

Questions are real bank items; decoys are real JEE questions that are not in the bank. Noise models a
hand-copied, OCR'd paper (ASSUMED rates). A real paraphrase or translation is not modelled.
"""
import random

ALPHA = "abcdefghijklmnopqrstuvwxyz "

KINDS = {
    # kind: (source node(s), share of held items leaked, char error rate, share of each question copied, words dropped)
    "line": (["C3"], 0.75, 0.08, 0.8, 0.0),
    "press": (["P2"], 0.75, 0.08, 0.8, 0.0),
    "small": (["C5"], 0.20, 0.08, 0.8, 0.0),
    "heavy": (["C1"], 0.75, 0.20, 0.6, 0.0),
    "rewrite70": (["C2"], 0.75, 0.08, 1.0, 0.7),
    "two": (["C1", "C6"], 0.50, 0.08, 0.8, 0.0),
    "setter": (["SETTER"], 0.75, 0.08, 0.8, 0.0),
    "panel": (["PANEL:chem"], 0.75, 0.08, 0.8, 0.0),
    "shared": (["SHARED"], 0.80, 0.08, 0.8, 0.0),
    "null": ([], 0.0, 0.08, 0.8, 0.0),
}


def noisy(text, e, keep, rng):
    t = text[:max(60, int(len(text) * keep))]
    out = []
    for ch in t:
        r = rng.random()
        if r < e / 3:
            continue
        if r < 2 * e / 3:
            out.append(rng.choice(ALPHA))
            continue
        out.append(ch)
        if r < e:
            out.append(rng.choice(ALPHA))
    return "".join(out)


def rewrite(text, drop, rng):
    words = [w for w in text.split() if rng.random() > drop]
    rng.shuffle(words)
    return " ".join(words)


def leak(design, sources, frac, e, keep, drop, decoys, rng):
    """Return (questions, leaked_items). `sources` are custody nodes, 'SHARED' or nothing (null)."""
    leaked = []
    for node in sources:
        items = design.shared if node == "SHARED" else design.holdings(node)
        leaked += rng.sample(items, max(1, round(frac * len(items))))
    tx = (lambda t: rewrite(t, drop, rng)) if drop else (lambda t: t)
    qs = [noisy(tx(x["text"]), e, keep, rng) for x in leaked]
    qs += [noisy(tx(d["text"]), e, keep, rng) for d in decoys]
    rng.shuffle(qs)
    return qs, leaked


def guess_paper(design, decoys, kind="line", seed=1):
    """A numbered 'guess paper' as plain text, plus the truth for the demo's answer key."""
    sources, frac, e, keep, drop = KINDS[kind]
    rng = random.Random(seed)
    qs, leaked = leak(design, sources, frac, e, keep, drop, decoys, rng)
    text = "\n\n".join(f"Q{i}. {q}" for i, q in enumerate(qs, 1))
    truth = {"kind": kind, "sources": sources or ["none"], "real_questions": len(leaked),
             "decoys": len(decoys), "label": "SIMULATED leak copy built from real JEE questions"}
    return text, truth


# Before the exam: leaks from insiders' slices (people.json). SIMULATED, from real JEE questions.
# kind: (people, items taken from each slice (int = count, float = share), char errors, share copied,
#        words dropped, decoys mixed in)
INSIDER_KINDS = {
    "seller_sample": (["chem-B2"], 5, 0.08, 0.8, 0.0, 0),
    "guess_2026": (["chem-B2"], 1.0, 0.08, 0.8, 0.0, 90),
    "in_brief": (["chem-B2"], 0.75, 0.08, 1.0, 0.5, 0),
    "two_insiders": (["chem-S1", "chem-T3"], 0.5, 0.08, 0.8, 0.0, 30),
    "three_subjects": (["chem-B2", "phy-T1", "math-S3"], 0.6, 0.08, 0.8, 0.0, 60),
    "no_leak": ([], 0, 0.08, 0.8, 0.0, 30),
}


def insider_leak(design, slices, people, take, e, keep, drop, decoys, rng):
    """Return (questions, leaked_ids). Each named person leaks part of their own slice."""
    leaked = []
    for p in people:
        held = sorted(slices.holdings[p])
        n = take if isinstance(take, int) else max(1, round(take * len(held)))
        leaked += rng.sample(held, min(n, len(held)))
    tx = (lambda t: rewrite(t, drop, rng)) if drop else (lambda t: t)
    qs = [noisy(tx(design.by_id[q]["text"]), e, keep, rng) for q in leaked]
    qs += [noisy(tx(d["text"]), e, keep, rng) for d in decoys]
    rng.shuffle(qs)
    return qs, leaked


def insider_paper(design, slices, decoys, kind="seller_sample", seed=1):
    people, take, e, keep, drop, n_decoys = INSIDER_KINDS[kind]
    rng = random.Random(seed)
    pick = rng.sample(decoys, min(n_decoys, len(decoys)))
    qs, leaked = insider_leak(design, slices, people, take, e, keep, drop, pick, rng)
    text = "\n\n".join(f"Q{i}. {q}" for i, q in enumerate(qs, 1))
    truth = {"kind": kind, "people": [slices.label(p) for p in people] or ["nobody"],
             "real_questions": len(leaked), "decoys": len(pick),
             "label": "SIMULATED leak built from real JEE questions"}
    return text, truth

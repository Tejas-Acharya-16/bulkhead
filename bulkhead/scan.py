"""After the exam: find a leak nobody has found, from the results alone.

A leak is used, not just held: an insider dictates their questions to tuition students, who then answer
exactly those questions far better than the rest of their paper predicts. Detecting such "preknowledge"
is hard when the leaked set is unknown (Belov 2016; LSAC RR 14-01: noise in the compromised set is what
hurts detectors most). Bulkhead removes that unknown by design: a leak from one insider can only be one of
the published slices (27 here), so the scan tests 27 hypotheses instead of every subset of the paper.

For each slice s and candidate c: estimate c's ability from the paper's questions outside s, then compare
c's score on the questions of s in the paper with what that ability predicts (a standardised difference,
like the score tests of Sinharay 2017), as an exact tail probability. A slice is named when far more
candidates beat it than chance allows, nationally or inside one city (one-sided binomial tail,
Bonferroni over all slices and cities). Flagged candidates are
a list for review and re-test, never a finding of cheating.

Needs numpy (an offline batch job on the results file, not part of the web API).
"""
import math

import numpy as np

P_FLAG = 1e-3        # candidate flagged on a slice when their score on it is this unlikely
ALPHA = 1e-6         # family-wise level for naming a slice (Bonferroni over slices and groups)


def p_correct(theta, a, b):
    return 1.0 / (1.0 + np.exp(-a[None, :] * (theta[:, None] - b[None, :])))


def ability(X, mask, a, b, iters=12):
    """Maximum-likelihood ability per candidate from the items where mask is True (2PL, Newton steps,
    clipped to [-4, 4] so perfect scores stay finite)."""
    theta = np.zeros(X.shape[0])
    am, bm, Xm = a[mask], b[mask], X[:, mask]
    for _ in range(iters):
        p = 1.0 / (1.0 + np.exp(-am[None, :] * (theta[:, None] - bm[None, :])))
        g = ((Xm - p) * am[None, :]).sum(1)
        h = (p * (1 - p) * am[None, :] ** 2).sum(1) + 1e-6
        theta = np.clip(theta + g / h, -4, 4)
    return theta


def upper_tail(P, observed):
    """Exact P(S >= observed) per row, S a sum of independent Bernoullis with probabilities P (rows)."""
    n, k = P.shape
    dp = np.zeros((n, k + 1))
    dp[:, 0] = 1.0
    for j in range(k):
        pj = P[:, j:j + 1]
        dp[:, 1:] = dp[:, 1:] * (1 - pj) + dp[:, :-1] * pj
        dp[:, 0] *= (1 - P[:, j])
    cum = np.cumsum(dp[:, ::-1], axis=1)[:, ::-1]          # cum[:, x] = P(S >= x)
    return cum[np.arange(n), observed]


def binom_tail(k, n, p):
    """P(X >= k), X ~ Binomial(n, p): Poisson approximation with a geometric bound on the tail."""
    lam = n * p
    if k <= lam:
        return 1.0
    log_term = -lam + k * math.log(lam) - math.lgamma(k + 1)
    ratio = lam / (k + 1)
    return min(1.0, math.exp(log_term) / (1 - ratio))


def tail_probs(X, a, b, paper_slices):
    """Per slice: each candidate's chance of scoring at least what they scored on that slice's
    questions, given the ability shown on the rest of the paper."""
    n_items = X.shape[1]
    out = {}
    for s, items in paper_slices.items():
        idx = np.array(items, dtype=int)
        if idx.size == 0:
            continue
        outside = np.ones(n_items, dtype=bool)
        outside[idx] = False
        theta = ability(X, outside, a, b)
        out[s] = upper_tail(p_correct(theta, a[idx], b[idx]), X[:, idx].sum(1).astype(int))
    return out


def scan(X, a, b, paper_slices, groups=None, alpha=ALPHA, p_flag=P_FLAG, rounds=4):
    """X: candidates x paper items (0/1). paper_slices: {slice id: [paper item indices]}.
    groups: optional array of a group label per candidate (city or centre); the scan then also runs
    inside each group, where a leak fed to one tuition batch stands out far more.

    Returns the named slices in the order found, each with the groups where it shows and the flagged
    candidates. After a slice is named its flagged candidates are set aside and the scan repeats.
    """
    tails = tail_probs(X, a, b, paper_slices)
    flags = {s: t < p_flag for s, t in tails.items()}
    n = X.shape[0]
    groups = np.zeros(n, dtype=int) if groups is None else np.asarray(groups)
    labels = sorted(set(groups.tolist()))
    tests = len(flags) * (len(labels) + 1)
    active = np.ones(n, dtype=bool)
    named, first_table = [], None
    for _ in range(rounds):
        best = None
        table = {}
        for s, f in flags.items():
            k_all, n_all = int((f & active).sum()), int(active.sum())
            row = {"flagged": k_all, "p": binom_tail(k_all, n_all, p_flag), "groups": {}}
            for g in labels:
                m = active & (groups == g)
                k, ng = int((f & m).sum()), int(m.sum())
                pg = binom_tail(k, ng, p_flag)
                row["groups"][g] = (k, ng, pg)
                if best is None or pg < best[0]:
                    best = (pg, s, g)
            if best is None or row["p"] < best[0]:
                best = (row["p"], s, None)
            table[s] = row
        if first_table is None:
            first_table = table
        p, s, g = best
        if p * tests > alpha:
            break
        where = [gg for gg, (k, ng, pg) in table[s]["groups"].items() if pg * tests <= alpha]
        national = table[s]["p"] * tests <= alpha
        scope = active if national else active & np.isin(groups, where)
        flagged = np.where(flags[s] & scope)[0]
        named.append({"slice": s, "groups": where, "national": bool(national), "flagged": flagged.tolist(),
                      "count": int(flagged.size), "expected_by_chance": round(p_flag * int(scope.sum()), 1),
                      "p_bonferroni": min(1.0, p * tests)})
        active[flags[s] & active] = False
    return {"named": named, "table": first_table, "p_flag": p_flag, "alpha": alpha, "tests": tests}


def simulate(paper_items, holdings, leakers, n_candidates, n_beneficiaries, rng, know=0.95, share=1.0,
             n_groups=20, concentrated=True):
    """SIMULATED results for one exam. Item parameters and abilities are ASSUMED (2PL: a ~ U(0.8, 1.6),
    b ~ N(0, 1), ability ~ N(0, 1)). Beneficiaries of each leaker answer that leaker's questions in the
    paper correctly with probability `know` (they were told `share` of them)."""
    m = len(paper_items)
    a = rng.uniform(0.8, 1.6, m)
    b = rng.normal(0, 1, m)
    theta = rng.normal(0, 1, n_candidates)
    P = p_correct(theta, a, b)
    groups = rng.integers(0, n_groups, n_candidates)
    benef = {}
    taken = set()
    for li, who in enumerate(leakers):
        idx = [i for i, q in enumerate(paper_items) if q in holdings[who]]
        told = [i for i in idx if rng.random() < share]
        if concentrated:                      # a tuition batch: all in one city
            pool = [c for c in np.where(groups == li % n_groups)[0].tolist() if c not in taken]
        else:                                 # sold nationally
            pool = [c for c in range(n_candidates) if c not in taken]
        group = rng.choice(pool, size=min(n_beneficiaries, len(pool)), replace=False)
        taken |= set(group.tolist())
        for c in group:
            P[c, told] = np.maximum(P[c, told], know)
        benef[who] = set(group.tolist())
    X = (rng.random(P.shape) < P).astype(np.int8)
    return X, a, b, benef, groups

# Before the exam: insider leaks (200 trials per row)

Question text REAL (JEEBench); leaks SIMULATED; people design ASSUMED: per subject 3 setters, 3 translators, 3 back-translators, each question seen by one of each; pool 90 per subject, paper 30 per subject; any two people share at most 10 questions.

| Scenario | Named exactly | Wrong person named | Ambiguous, insider among them | Too few to name | Wider | Burned (median) | Leaked left in new paper (worst) | Seen by named left (worst) | Short (worst) |
|---|---|---|---|---|---|---|---|---|---|
| Seller's proof: 5 questions from one slice | 0.980 | 0.000 | 0.020 | 0.000 | 0.000 | 30 | 0 | 0 | 0 |
| Seller's proof: 3 questions from one slice | 0.780 | 0.000 | 0.220 | 0.000 | 0.000 | 30 | 0 | 0 | 4 |
| Whole slice in a guess paper, 1 real to 3 fake (2026 shape) | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 | 30 | 0 | 0 | 0 |
| Notes 'in brief': 75% of a slice, half the words dropped | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 | 30 | 0 | 0 | 0 |
| Badly copied: 20% character errors, 60% copied | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 | 30 | 0 | 0 | 0 |
| Two insiders, same subject, different roles | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 | 50 | 0 | 0 | 0 |
| Two insiders, same subject, same role | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 | 60 | 0 | 0 | 0 |
| Three insiders, three subjects (2026 pattern) | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 | 90 | 0 | 0 | 0 |
| No leak: real decoys only | 1.000 | 0.000 | 0.000 | 0.005 | 0.000 | 0 | 0 | 0 | 0 |

Reproduce: `python3 eval/insider_eval.py`.

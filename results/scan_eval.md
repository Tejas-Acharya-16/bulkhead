# After the exam, no leaked paper: the results scan (25 simulated exams per row, 10,000 candidates in 20 cities)

Pool, slices and drawn paper: the real design. Responses SIMULATED (2PL, ASSUMED). A slice is named only below a family-wise error of 1e-6.

| Scenario | Right insider(s) named | Wrong insider named | City named | Beneficiaries flagged | Honest candidates flagged (median / worst) |
|---|---|---|---|---|---|
| Tuition batch of 25, one city | 1.000 | 0.000 | 1.000 | 0.685 | 0 / 18 |
| Tuition batch of 10, one city | 0.000 | 0.000 | 0.000 | 0.000 | 0 / 0 |
| Told only 60% of the slice, batch of 25 | 0.440 | 0.000 | 0.440 | 0.226 | 0 / 2 |
| Sold across the country to 100 (1%) | 1.000 | 0.000 | n/a | 0.652 | 10 / 16 |
| Sold across the country to 50 (0.5%) | 0.960 | 0.000 | n/a | 0.662 | 11 / 16 |
| Two insiders, two subjects, two cities | 0.840 | 0.000 | 0.840 | 0.544 | 0 / 2 |
| No leak | 1.000 | 0.000 | n/a | n/a | 0 / 0 |

Flagged candidates are a list for review and re-test, not a finding of cheating.
Reproduce: `python3 eval/scan_eval.py`.

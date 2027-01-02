# Granger tests by paper (annual panel)

Reproduces the v3 audit's annual Granger test (docs/v3/methods.md §4) and runs it on the data vintage each Ramification Index paper reports, plus a recent-years / COVID-year decomposition.

```bash
pip install numpy pandas statsmodels scipy
python analysis/granger/granger_by_paper.py data/indices-wide-v3.csv
python analysis/granger/covid_dummy.py data/indices-wide-v3.csv
```

Spec: annual `ram_index_R` → `real_gdp_yoy`, up to 3 lags, F-test, Bonferroni α = 0.05/3 = 0.0167, reverse direction reported. The 2026 row is a projection (`row_status = incomplete`); results are shown with and without it.

`granger_results.txt` is the output of both scripts as run on 2026-12-01 against the corrected dataset.

## Replication check
Matches the v3 audit exactly: n = 46, best forward lag 2, F = 4.09, p = 0.0243, reverse p = 0.499, F-ratio 5.78; realised-only p = 0.0330; withholding 2020 onward p = 0.2984.

## Headline findings
- No annual window clears the Bonferroni threshold. The v2 headline (F = 5.83, p = 0.004) is a quarterly VAR(2) on a Chow–Lin-interpolated series that is not in this repository, so it cannot be reproduced here. The closest annual proxy (1985–2024) gives lag 2, F = 4.60, p = 0.017.
- The relationship is carried by 2020. Rolling 20-year windows ending 2002–2019 are not significant; windows ending 2020 or later are (p ≈ .001–.004). Leaving out 2020 moves lag-2 p from .033 to .553; a 2020 dummy gives p = .130; 2020 + 2021 dummies give p = .200.
- 2021–2025 alone shows no usable pattern (corr of R(t-1) with ΔGDP(t) = −0.05, n = 5).
- Recession-signal accuracy under a simple sign rule (R<0), which is an assumption of this analysis and not the papers' stated rule: catches 8 of 9 NBER-flagged years but fires in 26 of 36 non-recession years (precision 24% vs 20% base rate).

## Caveats
- `ram_index_R` for 2020 is exactly 0.000; confirm it is a real reading and not a placeholder.
- Leave-one-year-out in the script drops a row from the series (breaks adjacency); the dummy-variable test in `covid_dummy.py` is the clean version.
- Annual n is small (minimum detectable partial correlation ≈ 0.5 per the v3 audit), so non-rejection is not evidence of no relationship.

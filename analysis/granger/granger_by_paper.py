"""Granger tests of the Ramification Index (annual ram_index_R) against real GDP growth,
run on the data vintage / window each paper reports. Spec follows the v3 audit (docs/v3/methods.md §4):
annual, up to 3 lags, F-test (ssr), Bonferroni alpha = 0.05/3 = 0.0167, reverse direction reported."""
import sys, warnings
import numpy as np, pandas as pd
from statsmodels.tsa.stattools import grangercausalitytests
warnings.filterwarnings("ignore")

d = pd.read_csv(sys.argv[1])
MAXLAG = 3
ALPHA = 0.05 / MAXLAG


def gc(df, cause, effect, maxlag=MAXLAG):
    """Does `cause` Granger-cause `effect`?  returns {lag: (F, p)}"""
    x = df[[effect, cause]].dropna()
    if len(x) < 3 * maxlag + 4:
        return None
    r = grangercausalitytests(x.values, maxlag=maxlag)
    return {k: (r[k][0]["ssr_ftest"][0], r[k][0]["ssr_ftest"][1]) for k in r}


def best(res):
    if res is None:
        return None
    k = min(res, key=lambda k: res[k][1])
    return k, res[k][0], res[k][1]


def row(label, df):
    f = gc(df, "ram_index_R", "real_gdp_yoy")
    r = gc(df, "real_gdp_yoy", "ram_index_R")
    if f is None:
        return dict(window=label, n=len(df), note="too few obs")
    k, F, p = best(f)
    rk, rF, rp = best(r)
    return dict(window=label, n=len(df), best_lag=k, F=round(F, 2), p=round(p, 4),
                passes_bonf=bool(p < ALPHA), rev_F=round(rF, 2), rev_p=round(rp, 3),
                F_ratio=round(F / rF, 2),
                lag1_p=round(f[1][1], 3), lag2_p=round(f[2][1], 3), lag3_p=round(f[3][1], 3))


full = d[d.year >= 1981]  # RI is a log first difference; 1980 has no value
realised = full[full.row_status == "realised"]

print(f"Bonferroni alpha = {ALPHA:.4f}\n")

print("== A. Audit replication (v3 audit §4: n=46, 1981-2026 incl. incomplete 2026 row) ==")
print(" expected from audit: lag 2, F=4.09, p=0.0243; reverse p=0.499; dropping forecast row p=0.0330")
print(pd.DataFrame([row("1981-2026 (audit panel)", full),
                    row("1981-2025 (realised only)", realised)]).to_string(index=False))

print("\n== B. By paper: data vintage each paper had ==")
windows = [
    ("v1 vintage  1981-2023", realised[realised.year <= 2023]),
    ("v2 window   1985-2024 (annual proxy of 1985Q1-2024Q4)", realised[(realised.year >= 1985) & (realised.year <= 2024)]),
    ("v3 / v4     1981-2025 realised", realised),
    ("v3 / v4     1981-2026 incl. 2026 projection", full),
]
print(pd.DataFrame([row(l, w) for l, w in windows]).to_string(index=False))

print("\n== C. Is the result carried by recent years? (v3 audit: withhold 2020-2026) ==")
carry = [
    ("1981-2019 (withhold 2020+)", full[full.year <= 2019]),
    ("1981-2025 (all realised)", realised),
    ("1981-2022", realised[realised.year <= 2022]),
    ("1981-2023", realised[realised.year <= 2023]),
    ("1981-2024", realised[realised.year <= 2024]),
    ("1981-2019 + 2026 only (no 2020-25)", pd.concat([full[full.year <= 2019], full[full.year == 2026]])),
]
print(pd.DataFrame([row(l, w) for l, w in carry]).to_string(index=False))

print("\n== D. Rolling 20-year windows, ending in year (forward p, best lag) ==")
out = []
for end in range(2000, 2026):
    w = realised[(realised.year > end - 20) & (realised.year <= end)]
    f = gc(w, "ram_index_R", "real_gdp_yoy")
    if f:
        k, F, p = best(f)
        out.append((end, k, round(F, 2), round(p, 4)))
print(pd.DataFrame(out, columns=["window_end", "best_lag", "F", "p"]).to_string(index=False))

print("\n== E. Leave-one-year-out of 2020-2025 on the full realised panel (lag-2 forward p) ==")
base = gc(realised, "ram_index_R", "real_gdp_yoy")
print(f" baseline lag2 p = {base[2][1]:.4f}")
lo = []
for y in range(2020, 2026):
    w = realised[realised.year != y]  # drop one obs (breaks adjacency slightly; indicative only)
    f = gc(w, "ram_index_R", "real_gdp_yoy")
    lo.append((y, round(f[2][0], 2), round(f[2][1], 4)))
print(pd.DataFrame(lo, columns=["dropped_year", "F_lag2", "p_lag2"]).to_string(index=False))

print("\n== F. Last six realised years (2020-2025): what the RI said vs what GDP did ==")
t = realised.set_index("year")
tab = pd.DataFrame({
    "R_t": t.ram_index_R,
    "R_t-1": t.ram_index_R.shift(1),
    "R_t-2": t.ram_index_R.shift(2),
    "GDP_t": t.real_gdp_yoy,
    "dGDP_t": t.real_gdp_yoy.diff(),
    "NBER_t": t.nber_recession,
}).loc[2020:2025]
# sign agreement: did last year's R sign match this year's GDP change direction?
tab["sign(R_t-1)==sign(dGDP_t)"] = np.sign(tab["R_t-1"]) == np.sign(tab["dGDP_t"])
tab["sign(R_t-2)==sign(dGDP_t)"] = np.sign(tab["R_t-2"]) == np.sign(tab["dGDP_t"])
print(tab.round(3).to_string())
for lab, sub in [("2020-2025", realised[realised.year >= 2020]), ("1981-2019", realised[realised.year <= 2019])]:
    s = sub.set_index("year")
    for lag in (1, 2):
        x = s.ram_index_R.shift(lag); y = s.real_gdp_yoy.diff()
        m = x.notna() & y.notna()
        hit = (np.sign(x[m]) == np.sign(y[m])).mean()
        c = np.corrcoef(x[m], y[m])[0, 1]
        print(f" {lab}: corr(R_t-{lag}, dGDP_t)={c:+.2f}  directional hit rate={hit:.0%} (n={m.sum()})")

print("\n== G. Recession-signal accuracy (NBER-flagged years) ==")
s = realised.set_index("year")
rec = s.index[s.nber_recession == 1].tolist()
print(" NBER-flagged years in panel:", rec)
for rule_name, rule in [("R_t<0 (same year)", s.ram_index_R < 0),
                        ("R_t-1<0 (prior year)", s.ram_index_R.shift(1) < 0),
                        ("R_t<0 or R_t-1<0", (s.ram_index_R < 0) | (s.ram_index_R.shift(1) < 0)),
                        ("R_t-1 <= -0.25 (prior-year big drop)", s.ram_index_R.shift(1) <= -0.25)]:
    m = rule.notna()
    sig = rule[m]; y = s.nber_recession[m] == 1
    tp = int((sig & y).sum()); fp = int((sig & ~y).sum()); fn = int((~sig & y).sum()); tn = int((~sig & ~y).sum())
    print(f" {rule_name:42s} hits {tp}/{tp+fn} recession yrs; false alarms {fp}/{fp+tn} non-recession yrs; precision {tp/(tp+fp) if tp+fp else float('nan'):.0%}")
rec_tab = s.loc[rec, ["ram_index_R"]].copy()
rec_tab["R_t-1"] = s.ram_index_R.shift(1).loc[rec]
rec_tab["GDP_t"] = s.real_gdp_yoy.loc[rec]
print(rec_tab.round(3).to_string())

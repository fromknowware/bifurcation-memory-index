import sys, warnings, numpy as np, pandas as pd, statsmodels.api as sm
warnings.filterwarnings("ignore")
d = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "../../data/indices-wide-v3.csv"); d = d[d.year >= 1981].set_index("year")
def fit(p, dummies, end):
    s = d.loc[:end]
    X = pd.DataFrame(index=s.index)
    for k in range(1, p+1): X[f"y{k}"] = s.real_gdp_yoy.shift(k)
    Rcols = []
    for k in range(1, p+1): X[f"R{k}"] = s.ram_index_R.shift(k); Rcols.append(f"R{k}")
    for yr in dummies: X[f"D{yr}"] = (s.index == yr).astype(float)
    X = sm.add_constant(X); y = s.real_gdp_yoy
    m = X.notna().all(axis=1); X = X[m]; y = y[m]
    r = sm.OLS(y, X).fit()
    R = np.zeros((p, X.shape[1])); 
    for i, c in enumerate(Rcols): R[i, list(X.columns).index(c)] = 1
    t = r.f_test(R)
    return len(y), float(t.fvalue), float(t.pvalue)
for end in (2025, 2026):
    print(f"-- panel 1981-{end}")
    for lab, dm in [("no dummy", []), ("D2020", [2020]), ("D2020+D2021", [2020, 2021])]:
        out = []
        for p in (1, 2, 3):
            n, F, pv = fit(p, dm, end); out.append(f"lag{p}: F={F:.2f} p={pv:.3f}")
        print(f"  {lab:12s} n~{n}  " + " | ".join(out))

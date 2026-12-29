"""Checks the saved plans with separate code: are the limits respected, and are the headline numbers right?"""
import json, pickle
import numpy as np, pandas as pd
R = pickle.load(open("results.pkl", "rb")); D = json.loads(open("docs/index.html").read().split("const D=")[1].split(",$=i")[0]); ok = []
def t(n, c, x=""): ok.append(bool(c)); print("ok  " if c else "FAIL", n, x)
rd = lambda n: pd.read_csv(f"data/{n}.csv", index_col=0, parse_dates=True); O, M, V = rd("orders_tonnes"), rd("production_tonnes"), rd("deliveries_tonnes"); a, b = pd.Timestamp("2023-04-01"), pd.Timestamp("2023-08-09")
tot = {k: dict(stock=0, starts=0, ton=0, w=0) for k in ("real", "plan", "rule")}
def mean_wait(o, s):  # match cumulative curves tonne by tonne on a fine grid, no queue
    co, cs = o.cumsum().to_numpy(), s.cumsum().to_numpy(); lo, hi = cs[o.index < a][-1], cs[-1]
    if hi - lo < 1e-6: return 0, 0
    g = lo + (np.arange(4000) + .5) / 4000 * (hi - lo); g = g[g < co[-1]]; return hi - lo, np.maximum(np.searchsorted(cs, g - 1e-7) - np.searchsorted(co, g - 1e-7), 0).mean() * (hi - lo)
for f in ("Cooking oil", "Flour and dry food"):
    c = list(R[f, "plan"][0][0]); op = (-(M[c] - V[c]).cumsum().min()).clip(lower=0); day = M[c].sum(axis=1); cap, sh = day.quantile(.9), V[c].sum(axis=1).quantile(.9); closed = day < .15 * day.median()
    for n in ("plan", "rule"):
        X, S, G = R[f, n][0]
        t(f"{f} {n}: stock never under zero", G.min().min() > -1e-6); t(f"{f} {n}: output within the limit", X.sum(axis=1).max() <= cap + 1e-4, round(X.sum(axis=1).max() / cap, 3)); t(f"{f} {n}: shipping within the limit", S.sum(axis=1).max() <= sh + 1e-6)
        t(f"{f} {n}: nothing made on closed days", X[closed].sum().sum() < 1e-6); t(f"{f} {n}: nothing shipped before it was ordered", (O[c].cumsum() - S.cumsum()).min().min() > -1e-6); t(f"{f} {n}: ships only from yesterday's stock", (G.shift().fillna(op) - S).min().min() > -1e-6)
        t(f"{f} {n}: stock adds up", np.abs(op + X.sum() - S.sum() - G.iloc[-1]).max() < 1e-6)
    for n, (X, S, G) in {"real": (M[c], V[c], (M[c] - V[c]).cumsum() + op), "plan": R[f, "plan"][0], "rule": R[f, "rule"][0]}.items():
        y = (X > 1e-9).astype(int); z = tot[n]; z["stock"] += G.loc[a:b].sum(axis=1).mean(); z["starts"] += int(((y.diff().fillna(y) == 1).loc[a:b]).sum().sum())
        for p in c: q, w = mean_wait(O[p], S[p]); z["ton"] += q; z["w"] += w
for n, z in tot.items():
    s = D["sum"][n]; t(f"{n}: stock", abs(z["stock"] / s["stock"] - 1) < 1e-6, round(z["stock"])); t(f"{n}: starts", z["starts"] == s["starts"], z["starts"]); t(f"{n}: wait", abs(z["w"] / z["ton"] - s["wait"]) < .01, (round(z["w"] / z["ton"], 3), round(s["wait"], 3)))
print(f"{sum(ok)} of {len(ok)} checks passed"); assert all(ok)

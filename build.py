"""Collects the results into one page: docs/index.html"""
import json, pickle, re
from planner import *
from run import TUNE, TEST, FAM
R = pickle.load(open("results.pkl", "rb")); T0, T1 = TEST
def both(name, per="test"):
    a = [R[f, name][1][per] for f in FAM]; sh = [x["shipped"] for x in a]; w = lambda k: sum(x[k] * s for x, s in zip(a, sh)) / sum(sh)
    return {"stock": sum(x["stock"] for x in a), "wait": w("wait"), "within_1": w("within_1"), "within_3": w("within_3"), "starts": sum(x["starts"] for x in a), "runs": sum(x["runs"] for x in a), "made": sum(x["made"] for x in a), "shipped": sum(sh)}
def label(p):
    kind = "Oil" if p in OIL else "Flour" if p[:2] in ("AT", "MA") else "Dry food"; t = p.replace(".1", "")
    m = {"SOS008L02P": "8 L", "SOS005L04P": "5 L", "SOS003L04P": "3 L"}.get(t)
    if not m:
        q = re.search(r"(\d{2,3})(L|M|G)\d\dP$|0?(\d+)K\d\dP$|5X5K$|0?(\d+)K$", t); m = "5 kg" if t.endswith("5X5K") else f"{int(q[1])} {dict(L='L', M='ml', G='g')[q[2]]}" if q[1] else f"{int(q[3])} kg" if q[3] else f"{int(q[4])} kg"
    return f"{kind} {re.match('[A-Z]+', t)[0] if p in OIL else re.match('[A-Z]+', t)[0]} {m}" + (" (2)" if p.endswith(".1") else "")
prods = []; allp = OIL + DRY; r2 = lambda a: np.round(a.to_numpy(float), 1).tolist()
for f, c in FAM.items():
    log = R[f, "plan"][2]; cols = {n: R[f, n][0] for n in ("real", "plan")}
    for k, p in enumerate(c):
        prods.append({"code": p, "name": label(p), "family": f, "real": r2(cols["real"][0][p]), "plan": r2(cols["plan"][0][p]), "stock": [round(float(l["stock"][k]), 1) for l in log], "open": [round(float(l["open"][k]), 1) for l in log], "rate": [round(float(l["rate"][k]), 1) for l in log]})
s = {f: stock(PRO[c], DEL[c], OPEN[c]) for f, c in FAM.items()}; b = {f: (ORD[c] - DEL[c]).cumsum().clip(lower=0) for f, c in FAM.items()}
have = sum(np.minimum(s[f], b[f]).sum(axis=1) for f in FAM); wait = sum(b[f].sum(axis=1) for f in FAM); wk = pd.DataFrame({"have": have, "no": wait - have}).resample("W").mean()
act = []                                       # forecast check: next 7 days, products pooled per family
for f, c in FAM.items():
    o = ORD[c].to_numpy(); days = [t for t in range(90, 214, 7)]; F = [forecast(o, t, 7).sum(axis=0) for t in days]; A = [o[t:t + 7].sum(axis=0) for t in days]; N = [o[t - 7:t].sum(axis=0) for t in days]
    act.append({"family": f, "product": float(np.abs(np.array(F) - A).sum() / np.sum(A)), "product_last_week": float(np.abs(np.array(N) - A).sum() / np.sum(A))})
day = lambda x: str(x)[:10]
data = {"dates": [day(d) for d in ORD.index], "test": TEST, "sum": {n: both(n) for n in ("real", "dispatch", "rule", "plan", "capacity", "ship", "setup", "orders", "horizon")}, "tune": {n: both(n, "tune") for n in ("real", "plan")},
        "fam": {f: {n: {k: float(v) for k, v in R[f, n][1]["test"].items()} for n in ("real", "rule", "plan")} for f in FAM}, "have_share": float(have.sum() / wait.sum()), "weeks": [[day(i), round(r.have), round(r.no)] for i, r in wk.iterrows()], "products": prods, "open_days": int((PRO.sum(axis=1).loc[T0:T1] > .15 * PRO.sum(axis=1).median()).sum()), "orders": float(ORD.sum().sum()), "forecast": act}
if __name__ == "__main__":
    page = open("page.html").read().replace("/*DATA*/null", json.dumps(data, separators=(",", ":"), default=float)); open("docs/index.html", "w").write(page); print(len(page))
    print(json.dumps({k: {a: round(float(b), 2) for a, b in v.items()} for k, v in data["sum"].items()}, indent=0)); print(data["have_share"], act, [p["name"] for p in prods])

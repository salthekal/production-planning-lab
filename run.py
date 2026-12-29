"""Runs every plan and stress test on all 221 days and saves the results."""
import pickle, time, copy
from multiprocessing import Pool
from planner import *
TUNE, TEST = ("2023-01-15", "2023-03-31"), ("2023-04-01", "2023-08-09")
W = dict(stock=1, late=8, buffer=3, start=60, run=10, setup_loss=.02)      # chosen on January to March only
CASES = {"dispatch": {}, "rule": {}, "plan": {}, "capacity": dict(make=.9), "ship": dict(ship_delay=1), "setup": dict(setup=.05), "orders": dict(order_factor=1.1), "horizon": dict(blind=True)}
def one(a):
    f, name = a; c = FAM[f]; o = CASES[name]; t = time.time(); lim = Limits(c); lim.make *= o.get("make", 1); log = []
    if name == "dispatch": d = None
    elif name == "rule": d = simple_rule(2, 7)
    else:
        d = solver(c, {**W, "setup_loss": o.get("setup", W["setup_loss"])}, lim)
        if o.get("blind"): g = d; d = lambda net, f, b, ran, op, l: g(net, f, b, ran, np.r_[op[:1], np.ones(HORIZON - 1, bool)], l)   # the planner does not know future closed days
    r = simulate(c, d, 1.0, lim=lim, ship_delay=o.get("ship_delay", 0), order_factor=o.get("order_factor", 1.0), log=log)
    return f, name, r, {k: score(c, *r, *p, o.get("order_factor", 1.0)) for k, p in (("tune", TUNE), ("test", TEST))}, log if name == "plan" else None, time.time() - t
def rescore():
    out = pickle.load(open("results.pkl", "rb"))
    for (f, n), (r, s, log) in list(out.items()): out[f, n] = (r, {k: score(FAM[f], *r, *p, CASES.get(n, {}).get("order_factor", 1.0)) for k, p in (("tune", TUNE), ("test", TEST))}, log)
    pickle.dump(out, open("results.pkl", "wb"))
if __name__ == "__main__":
    out = {(f, "real"): (real(FAM[f]), {k: score(FAM[f], *real(FAM[f]), *p) for k, p in (("tune", TUNE), ("test", TEST))}, None) for f in FAM}
    with Pool(2) as p:
        for f, n, r, s, log, sec in p.imap_unordered(one, [(f, n) for n in ("plan", "dispatch", "rule", "capacity", "ship", "setup", "orders", "horizon") for f in FAM]):
            out[f, n] = (r, s, log); print(f, n, round(sec), {k: round(float(v), 2) for k, v in s["test"].items()}, flush=True); pickle.dump(out, open("results.pkl", "wb"))
    for f in FAM: print(f, "real", {k: round(float(v), 2) for k, v in out[f, "real"][1]["test"].items()})
    print("DONE")

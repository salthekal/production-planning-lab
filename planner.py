"""Plans production day by day, using only what was known that morning, and runs the plan on the real orders.

Same limits as the real factory: closed on the same days, never more output or shipping per day than the
level the factory reached on its best 10% of days, and the same opening stock.
"""
import numpy as np, pandas as pd, gurobipy as gp
from gurobipy import GRB
from common import *
HORIZON = 10

class Limits:
    def __init__(s, c):
        total = PRO[c].sum(axis=1); s.open = (total >= .15 * total.median()).to_numpy()
        s.make = float(total.quantile(.9)); s.ship = float(DEL[c].sum(axis=1).quantile(.9))
        s.product = np.array([PRO[p][PRO[p] > 0].quantile(.95) for p in c]); s.min_run = np.array([PRO[p][PRO[p] > 0].quantile(.25) for p in c])

def forecast(orders, t, h):
    """Average of the same weekday in the last 4 weeks, scaled to the last 2 weeks. Before day 14: average so far."""
    past = orders[:t]
    if t < 14: return np.repeat(past[-7:].mean(axis=0, keepdims=True) if t else np.zeros((1, orders.shape[1])), h, axis=0)
    out = np.zeros((h, orders.shape[1])); level = past[-14:].mean(axis=0)
    share = np.array([past[[d for d in range(t - 28, t) if d >= 0 and d % 7 == k]].sum(axis=0).sum() for k in range(7)]); share = share / share.sum() * 7
    for i in range(h): out[i] = level * share[(t + i) % 7]
    return out

class Model:
    """Which products to run on each of the next 10 days, and how much."""
    def __init__(s, c, lim, w):
        n, H = len(c), HORIZON; s.n, s.lim, s.w = n, lim, w; m = s.m = gp.Model(); m.Params.OutputFlag = 0; m.Params.MIPGap = .02; m.Params.TimeLimit = 4; m.Params.Threads = 1; m.Params.Seed = 1
        K = range(n); D = range(H)
        s.x = m.addVars(D, K); s.y = m.addVars(D, K, vtype=GRB.BINARY); s.z = m.addVars(D, K); inv = m.addVars(D, K, obj=w["stock"]); late = m.addVars(D, K, obj=w["late"]); s.short = m.addVars(D, K, obj=w["buffer"])
        for d in D:
            for k in K: s.z[d, k].Obj = w["start"]; s.y[d, k].Obj = w["run"]
        s.bal, s.buf, s.first = {}, {}, {}
        for d in D:
            for k in K:
                prev = (inv[d - 1, k] - late[d - 1, k]) if d else 0
                s.bal[d, k] = m.addConstr(inv[d, k] - late[d, k] - prev - s.x[d, k] == 0); s.buf[d, k] = m.addConstr(inv[d, k] + s.short[d, k] >= 0)
                m.addConstr(s.x[d, k] <= lim.product[k] * s.y[d, k]); m.addConstr(s.x[d, k] >= lim.min_run[k] * s.y[d, k])
                if d: m.addConstr(s.z[d, k] >= s.y[d, k] - s.y[d - 1, k])
                else: s.first[k] = m.addConstr(s.z[0, k] - s.y[0, k] >= 0)
        s.cap = {d: m.addConstr(gp.quicksum(s.x[d, k] for k in K) + w["setup_loss"] * lim.make * gp.quicksum(s.z[d, k] for k in K) <= lim.make) for d in D}
        m.update()
    def plan(s, net, f, buffer, ran, is_open):
        for d in range(HORIZON):
            for k in range(s.n): s.bal[d, k].RHS = (net[k] if d == 0 else 0) - f[d, k]; s.buf[d, k].RHS = buffer[k]
            for k in range(s.n): s.y[d, k].UB = 1 if is_open[d] else 0
        for k in range(s.n): s.first[k].RHS = -1.0 if ran[k] else 0.0
        s.m.optimize(); return np.array([s.x[0, k].X for k in range(s.n)])

def ship_oldest(stock_now, queue, cap):
    """Ships the oldest open orders first, from stock, up to the daily limit."""
    out = np.zeros(len(stock_now)); left = cap
    for d in sorted({t for q in queue for t, _ in q}):
        for k, q in enumerate(queue):
            for e in q:
                if e[0] == d and left > 0:
                    m = min(e[1], stock_now[k] - out[k], left)
                    if m > 0: e[1] -= m; out[k] += m; left -= m
    for k in range(len(queue)): queue[k] = [e for e in queue[k] if e[1] > 1e-9]
    return out

def simulate(c, decide, buffer_days=1.0, days=None, lim=None, ship_delay=0, order_factor=1.0, log=None):
    """decide(net stock, forecast, buffer, ran yesterday, open days) -> tonnes to make today, or None to replay the real production."""
    lim = lim or Limits(c); orders = ORD[c].to_numpy() * order_factor; T = days or len(orders); st = OPEN[c].to_numpy().copy(); queue = [[] for _ in c]; ran = np.zeros(len(c), bool); X = np.zeros((T, len(c))); S = X.copy(); G = X.copy()
    for t in range(T):
        if decide is None: x = PRO[c].to_numpy()[t]
        else:
            open_orders = np.array([sum(q for _, q in z) for z in queue]); f = forecast(orders, t, HORIZON)
            opened = np.array([lim.open[t + i] if t + i < len(orders) else True for i in range(HORIZON)])
            x = decide(st - open_orders, f, buffer_days * orders[max(0, t - 28):t].mean(axis=0) if t else np.zeros(len(c)), ran, opened, lim) if t and opened[0] else np.zeros(len(c))
        if log is not None and decide is not None: log.append({"stock": st.copy(), "open": np.array([sum(q for _, q in z) for z in queue]), "rate": forecast(orders, t, HORIZON).mean(axis=0), "made": x.copy()})
        for k in range(len(c)):                      # orders of today arrive during the day
            if orders[t, k] > 0: queue[k].append([t, orders[t, k]])
        ready = st if not ship_delay or t < ship_delay else np.maximum(st - X[t - ship_delay:t].sum(axis=0), 0)
        out = ship_oldest(ready, queue, lim.ship)       # ships from yesterday's closing stock: today's output leaves tomorrow at the earliest
        st = st + x - out; X[t], S[t], G[t] = x, out, st; ran = x > 0 if opened_day(lim, t) else ran
    ix = ORD.index[:T]; return [pd.DataFrame(a, index=ix, columns=c) for a in (X, S, G)]
def opened_day(lim, t): return lim.open[t]

def solver(c, w, lim=None):
    M = Model(c, lim or Limits(c), w); return lambda net, f, b, ran, o, lim: M.plan(net, f, b, ran, o)

def simple_rule(cover_low, cover_high):
    """The common spreadsheet rule: when cover falls under a limit, make the product up to a target. Lowest cover first."""
    def decide(net, f, b, ran, o, lim):
        rate = np.maximum(f.mean(axis=0), 1e-6); cover = net / rate; x = np.zeros(len(net)); left = lim.make
        for k in np.argsort(cover):
            if cover[k] < cover_low and left > lim.min_run[k]:
                x[k] = min(max(cover_high * rate[k] - net[k], lim.min_run[k]), lim.product[k], left); left -= x[k]
        return x
    return decide

def score(c, X, S, G, a, b, order_factor=1.0):
    """Results for a period. Waiting time follows each tonne, oldest first."""
    o = ORD[c].iloc[:len(S)] * order_factor; m = (o.index >= a) & (o.index <= b); y = X > 0; starts = y & ~y.shift(fill_value=False)
    w, n, w1, w3 = 0, 0, 0, 0
    for p in c:
        q, h, early = [], 0, []                  # early: goods delivered before their order was recorded, counted as no wait
        for t, (oo, s) in enumerate(zip(o[p].to_numpy(), S[p].to_numpy())):
            while oo > 1e-9 and early:
                k = min(oo, early[0][1]); oo -= k; early[0][1] -= k
                if m[early[0][0]]: n += k; w1 += k; w3 += k
                if early[0][1] <= 1e-9: early.pop(0)
            if oo > 1e-9: q.append([t, oo])
            while s > 1e-9 and h < len(q):
                k = min(s, q[h][1]); d = t - q[h][0]
                if m[t]: w += k * d; n += k; w1 += k * (d <= 1); w3 += k * (d <= 3)
                q[h][1] -= k; s -= k
                if q[h][1] <= 1e-9: h += 1
            if s > 1e-9: early.append([t, s])
    return {"stock": G[m].sum(axis=1).mean(), "wait": w / n, "within_1": w1 / n, "within_3": w3 / n, "starts": int(starts[m].sum().sum()), "runs": int(y[m].sum().sum()), "made": X[m].sum().sum(), "shipped": S[m].sum().sum()}
def real(c): return PRO[c], DEL[c], stock(PRO[c], DEL[c], OPEN[c])

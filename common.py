import numpy as np, pandas as pd
def read(n): return pd.read_csv(f"data/{n}.csv", index_col="Date", parse_dates=True)
ORD, PRO, DEL = read("orders_tonnes"), read("production_tonnes"), read("deliveries_tonnes")
P = [c for c in ORD if PRO[c].sum() > 50 and (PRO[c] > 0).sum() >= 20]      # products made regularly
ORD, PRO, DEL = ORD[P], PRO[P], DEL[P]
OIL = [p for p in P if p[:3] in ("SOS", "SOP", "POV", "POP")]; DRY = [p for p in P if p not in OIL]
FAM = {"Cooking oil": OIL, "Flour and dry food": DRY}
def stock(prod, ship, opening): return (prod - ship).cumsum() + opening
OPEN = -np.minimum((PRO - DEL).cumsum().min(), 0)    # the least stock the factory must have had on day one

# Technical note, for fellow consultants

**Model.** One mixed-integer model per product family (18 oil products, 9 flour and dry food products), 10 daily periods, solved with Gurobi every simulated morning (2% gap, 4 seconds at most). It is a capacitated lot-sizing model with start-up variables.

| Variable | Meaning |
|---|---|
| x[d,k] | tonnes made |
| y[d,k] | product runs, yes or no |
| z[d,k] | product starts (did not run the day before) |
| inv, late, short | stock, late tonnes, tonnes under the buffer |

**Constraints:** stock balance on net stock (stock minus open orders); batch between the 25% and 95% points of the product's real daily output; total output plus 2% of a day per start within daily capacity (the 90% point of real daily output); no production on closed days.

**Weights:** stock 1, late 8, buffer 3 (per tonne and day), start 60, run 10. Chosen on 15 January to 31 March, reported on 1 April to 9 August.

**Simulation (`planner.py`).** The plan for day t sees orders up to day t-1. Orders of day t arrive, then the oldest orders ship from the previous evening's stock, up to the 90% point of real daily deliveries. New output can ship the next day at the earliest.

**Baselines:** real production and deliveries; real production with oldest-first shipping; a cover rule (under 2 days, make up to 7).

**Known weak points:** all sites are added together, there are no lines or changeover times, closed days are known in advance (tested without), and the forecast is no better than repeating last week.

**Checks.** `recheck.py` tests the limits and recomputes the headline numbers with a different method (matching cumulative curves instead of a queue): 37 checks.

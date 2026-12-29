# The stock was there. The orders still waited.

Production planning on 221 real days of a food producer (27 products: cooking oil, flour and dry food).

**Live page:** https://salmanaboud.com/production-planning-lab/

The page is interactive: replay the 221 days, run the factory with your own rule in the browser (same results as the Python code), open any product, and break the plan.

## Results on days the planner had not seen (1 April to 9 August 2023)
| | Average stock | Average wait | Shipped by the next day | Production starts |
|---|---|---|---|---|
| The real factory | 2,400 t | 3.5 days | 21% | 469 |
| Same production, oldest order first | 1,550 t | 1.5 days | 65% | 469 |
| Simple cover rule | 1,240 t | 0.5 days | 88% | 719 |
| **Solver, planning 10 days ahead** | **1,150 t** | **0.5 days** | **90%** | **297** |

72% of the waiting tonnes were already in stock somewhere in the company, so making more would not have solved the problem.

These numbers are the most that could be gained: the data adds up all sites, and has no promised delivery dates, lines or changeover times.

## Files
| File | What it does |
|---|---|
| `planner.py` | The Gurobi model, the baselines and the day-by-day simulation |
| `run.py` | All plans and five stress tests (about 15 minutes) |
| `build.py`, `page.html` | The page |
| `recheck.py` | 37 checks with separate code |
| `FUNCTIONAL_NOTE.md` | For planners and managers |
| `TECHNICAL_NOTE.md` | For fellow consultants |

## Run it
```
pip install -r requirements.txt
python run.py && python build.py && python recheck.py
```
The model is small enough for the free Gurobi licence that comes with `pip install gurobipy`.

## Data
A. T. Wasi, M. S. Islam, A. R. Akib (2024), *SupplyGraph: A Benchmark Dataset for Supply Chain Planning using Graph Neural Networks*, https://github.com/CIOL-SUST/SupplyGraph (LGPL 2.1; paper CC BY-NC-SA 4.0). Four of its files are copied here unchanged under new names. Non-commercial project, not connected to the company.

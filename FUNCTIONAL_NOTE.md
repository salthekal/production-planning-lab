# Functional note, for planners and managers

**What the planner does.** Every morning it suggests which products to make today and how much. It looks 10 days ahead, but only today's plan is carried out. Tomorrow it plans again with the new orders.

**What it needs each morning:** stock per product, open orders, orders of the last 4 weeks, and the days the factory is closed.

**How it decides.** It weighs four things: orders that wait, stock below one day of sales, stock that is higher than needed, and starting a product that did not run yesterday. Waiting orders count most.

**What it never does:** plan more than the daily capacity, plan on closed days, or make less than a sensible batch.

**Which orders ship first:** the oldest open order, from stock that was ready the evening before.

**What you can change:** the buffer in days, the cost of a start, the minimum batch, the daily capacity and the closed days.

**When to overrule it:** a machine is down, a customer has a promised date, or the product is in stock at the wrong site. Write down the reason, so the settings can be improved.

**Weekly check, 10 minutes:** average stock, average wait, number of starts, and the plans that were overruled.

"""Farmer problem with random yields: expected value and CVaR objectives (farmer.jl).

The ten samples of the yields were drawn by InfiniteOpt with seed 1.
"""

import json
from pathlib import Path

import gamspy as gp

SAMPLES = json.loads((Path(__file__).parents[2] / "data" / "farmer.json").read_text())["xi"]
CROPS = {  # land cost, purchase cost, selling price, demand
    "wheat": (150, 238, 170, 200),
    "corn": (230, 210, 150, 240),
    "beets": (260, 0, 36, 0),
}
LAND = 500
MAX_SOLD_BEETS = 6000
MAX_BOUGHT_BEETS = 0
CONFIDENCE = 0.95


def solve():
    m = gp.Container()
    k = gp.Set(m, "k", records=[f"k{n}" for n in range(len(SAMPLES))], description="scenarios")
    c = gp.Set(m, "c", records=list(CROPS), description="crops")
    alpha, beta, price, d = (
        gp.Parameter(m, name, domain=c, records=[(crop, row[n]) for crop, row in CROPS.items()])
        for n, name in enumerate(["alpha", "beta", "price", "d"])
    )
    records = [(f"k{n}", crop, v) for n, row in enumerate(SAMPLES) for crop, v in zip(CROPS, row)]
    xi = gp.Parameter(m, "xi", domain=[k, c], records=records, description="yield")
    x = gp.Variable(m, "x", domain=c, type="positive", description="land")
    y = gp.Variable(m, "y", domain=[k, c], type="positive", description="bought")
    w = gp.Variable(m, "w", domain=[k, c], type="positive", description="sold")
    x.up[c] = LAND
    w.up[k, "beets"] = MAX_SOLD_BEETS
    y.up[k, "beets"] = MAX_BOUGHT_BEETS
    capacity = gp.Equation(m, "capacity", definition=gp.Sum(c, x[c]) <= LAND)
    balance = gp.Equation(m, "balance", domain=[k, c])
    balance[k, c] = xi[k, c] * x[c] + y[k, c] - w[k, c] >= d[c]
    planting = gp.Sum(c, alpha[c] * x[c])
    recourse = gp.Sum(c, beta[c] * y[k, c] - price[c] * w[k, c])
    probability = 1 / len(SAMPLES)

    objective = planting + probability * gp.Sum(k, recourse)
    expectation = gp.Model(
        m, "expectation", equations=[capacity, balance], problem="LP", sense="min", objective=objective
    )

    var = gp.Variable(m, "var", description="value at risk")
    q = gp.Variable(m, "q", domain=k, type="positive", description="loss above the value at risk")
    excess = gp.Equation(m, "excess", domain=k)
    excess[k] = q[k] >= recourse - var
    objective = planting + var + probability / (1 - CONFIDENCE) * gp.Sum(k, q[k])
    equations = [capacity, balance, excess]
    cvar = gp.Model(m, "cvar", equations=equations, problem="LP", sense="min", objective=objective)

    results = {}
    for model in (expectation, cvar):
        model.solve()
        assert model.status == gp.ModelStatus.OptimalGlobal
        land = x.toDict()
        results[model.name] = {"objective": model.objective_value, "land": [land[crop] for crop in CROPS]}
    return results


if __name__ == "__main__":
    print(solve())

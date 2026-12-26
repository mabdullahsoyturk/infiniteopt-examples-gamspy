"""Line and generator capacities of a small power network with maximum flexibility (flexible_design.jl).

The 100 samples of the loads were drawn by InfiniteOpt with the seed of the script. Constraint f4 uses
z1 as upstream; by the pattern of f1 to f3, z2 was probably meant.
"""

import json
import math
from pathlib import Path

import gamspy as gp

SAMPLES = json.loads((Path(__file__).parents[2] / "data" / "flexible_design.json").read_text())["theta"]
MAX_COST = 5
BIG_M = 10000


def solve():
    m = gp.Container()
    k = gp.Set(m, "k", records=[f"k{n}" for n in range(len(SAMPLES))], description="samples")
    i = gp.Set(m, "i", records=["1", "2", "3"])
    records = [(f"k{n}", str(j + 1), v) for n, row in enumerate(SAMPLES) for j, v in enumerate(row)]
    theta = gp.Parameter(m, "theta", domain=[k, i], records=records)
    y = gp.Variable(m, "y", domain=k, type="positive", description="violation indicator (relaxed)")
    y.up[k] = 1
    z = gp.Variable(m, "z", domain=[k, i], description="line flows and generation")
    d = gp.Variable(m, "d", domain=i, type="positive", description="added capacity")
    capacities = {
        "f1": -z[k, "1"] - 35 - d["1"],
        "f2": z[k, "1"] - 35 - d["1"],
        "f3": -z[k, "2"] - 50 - d["2"],
        "f4": z[k, "1"] - 50 - d["2"],
        "f5": -z[k, "3"],
        "f6": z[k, "3"] - 100 - d["3"],
    }
    for name, excess in capacities.items():
        capacity = gp.Equation(m, name, domain=k)
        capacity[k] = excess <= y[k] * BIG_M
    balances = {
        "h1": z[k, "1"] - theta[k, "1"],
        "h2": -z[k, "1"] - z[k, "2"] + z[k, "3"] - theta[k, "2"],
        "h3": z[k, "2"] - theta[k, "3"],
    }
    for name, difference in balances.items():
        balance = gp.Equation(m, name, domain=k)
        balance[k] = difference == 0
    gp.Equation(m, "max_cost", definition=gp.Sum(i, d[i]) / math.sqrt(3) <= MAX_COST)
    objective = gp.Sum(k, 1 - y[k]) / len(SAMPLES)
    model = gp.Model(m, "design", equations=m.getEquations(), problem="LP", sense="max", objective=objective)
    model.solve()
    assert model.status == gp.ModelStatus.OptimalGlobal
    levels = y.toDict().values()
    return {
        "objective": model.objective_value,
        "flexibility": sum(v < 1e-8 for v in levels) / len(SAMPLES),
        "design": list(d.toDict().values()),
    }


if __name__ == "__main__":
    print(solve())

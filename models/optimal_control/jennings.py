"""Minimum time control of a vehicle with limited steering, Jennings problem (Jennings.jl).

Time is scaled to [0, 1] and the final time is a variable. The solution is a local optimum.
"""

import math

import gamspy as gp
from _grid import time_grid


def solve():
    m, t, _, step, _ = time_grid(0, 1, 100)
    x1, x2, x3 = (gp.Variable(m, name, domain=t) for name in ("x1", "x2", "x3"))
    for x, start in ((x1, math.pi / 2), (x2, 4), (x3, 0)):
        x.fx[t].where[t.first] = start
    x2.up[t].where[t.last] = 0
    x3.up[t].where[t.last] = 0.1
    u = gp.Variable(m, "u", domain=t, description="steering")
    u.lo[t], u.up[t] = -2, 2
    final_time = gp.Variable(m, "final_time")
    final_time.lo = 0.1
    turn = gp.Equation(m, "turn", domain=t)
    turn[t].where[~t.first] = x1[t] - x1[t.lag(1)] == step * final_time * u[t]
    along = gp.Equation(m, "along", domain=t)
    along[t].where[~t.first] = x2[t] - x2[t.lag(1)] == step * final_time * gp.math.cos(x1[t])
    across = gp.Equation(m, "across", domain=t)
    across[t].where[~t.first] = x3[t] - x3[t.lag(1)] == step * final_time * gp.math.sin(x1[t])
    equations = [turn, along, across]
    model = gp.Model(m, "jennings", equations=equations, problem="NLP", sense="min", objective=1 * final_time)
    model.solve(solver="IPOPT")
    assert model.status == gp.ModelStatus.OptimalLocal
    return {"objective": model.objective_value, "steering": list(u.toDict().values())}


if __name__ == "__main__":
    print(solve())

"""Hanging chain of length 4 as an optimal control problem (Hanging Chain.jl).

x1 is the height, x2 the potential energy and x3 the length of the chain up to t.
The problem has several local optima that differ in the third decimal. Started from a straight line,
the solver finds the one that upstream reports.
"""

import gamspy as gp
from _grid import time_grid

START, END, LENGTH = 1, 3, 4


def solve():
    m, t, _, step, _ = time_grid(0, 1, 100)
    x1, x2, x3 = (gp.Variable(m, name, domain=t, type="positive") for name in ("x1", "x2", "x3"))
    for x, start in ((x1, START), (x2, 0), (x3, 0)):
        x.up[t] = 10
        x.fx[t].where[t.first] = start
    x1.fx[t].where[t.last] = END
    x3.fx[t].where[t.last] = LENGTH
    u = gp.Variable(m, "u", domain=t, description="slope")
    u.lo[t], u.up[t] = -10, 20
    fraction = (gp.Ord(t) - 1) / (gp.Card(t) - 1)
    x1.l[t] = START + (END - START) * fraction  # start from a straight line
    x3.l[t] = LENGTH * fraction
    u.l[t] = END - START
    arc = gp.math.sqrt(1 + gp.math.sqr(u[t]))
    height = gp.Equation(m, "height", domain=t)
    height[t].where[~t.first] = x1[t] - x1[t.lag(1)] == step * u[t]
    energy = gp.Equation(m, "energy", domain=t)
    energy[t].where[~t.first] = x2[t] - x2[t.lag(1)] == step * x1[t] * arc
    length = gp.Equation(m, "length", domain=t)
    length[t].where[~t.first] = x3[t] - x3[t.lag(1)] == step * arc
    objective = gp.Sum(t.where[t.last], x2[t])
    model = gp.Model(m, "chain", equations=[height, energy, length], problem="NLP", sense="min", objective=objective)
    model.solve(solver="IPOPT")
    assert model.status == gp.ModelStatus.OptimalLocal
    return {"objective": model.objective_value, "height": list(x1.toDict().values())}


if __name__ == "__main__":
    print(solve())

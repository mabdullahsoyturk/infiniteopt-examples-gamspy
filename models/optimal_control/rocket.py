"""Rocket flight over distance 10 in minimum time (Rocket.jl). The solution is a local optimum."""

import gamspy as gp
from _grid import time_grid


def solve():
    m, t, _, step, _ = time_grid(0, 1, 50)
    v = gp.Variable(m, "v", domain=t, type="positive", description="velocity")
    u = gp.Variable(m, "u", domain=t, description="thrust")
    p = gp.Variable(m, "p", domain=t, description="position")
    mass = gp.Variable(m, "mass", domain=t)
    final_time = gp.Variable(m, "final_time")
    v.up[t] = 1.7
    u.lo[t], u.up[t] = -1.1, 1.1
    final_time.lo, final_time.up = 0.1, 100
    mass.l[t] = 1
    v.fx[t].where[t.first | t.last] = 0
    p.fx[t].where[t.first] = 0
    p.fx[t].where[t.last] = 10
    mass.fx[t].where[t.first] = 1
    mass.lo[t].where[t.last] = 0.2
    move = gp.Equation(m, "move", domain=t)
    move[t].where[~t.first] = step * v[t] * final_time == p[t] - p[t.lag(1)]
    accelerate = gp.Equation(m, "accelerate", domain=t)
    force = u[t] - 0.2 * gp.math.sqr(v[t])
    accelerate[t].where[~t.first] = step * force * final_time == (v[t] - v[t.lag(1)]) * mass[t]
    burn = gp.Equation(m, "burn", domain=t)
    burn[t].where[~t.first] = -0.01 * step * gp.math.sqr(u[t]) * final_time == mass[t] - mass[t.lag(1)]
    equations = [move, accelerate, burn]
    model = gp.Model(m, "rocket", equations=equations, problem="NLP", sense="min", objective=1 * final_time)
    model.solve(solver="IPOPT")
    assert model.status == gp.ModelStatus.OptimalLocal
    return {"objective": model.objective_value, "thrust": list(u.toDict().values())}


if __name__ == "__main__":
    print(solve())

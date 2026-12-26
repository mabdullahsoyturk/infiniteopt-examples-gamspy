"""Hovercraft that passes four waypoints with minimum thrust (hovercraft.jl)."""

import gamspy as gp
from _grid import time_grid

WAYPOINTS = {0: (1, 1), 25: (4, 3), 50: (6, 0), 60: (1, 1)}


def solve():
    m, t, _, step, weight = time_grid(0, 60, 61)  # step 1, so t25 is time 25
    i = gp.Set(m, "i", records=["x", "y"], description="coordinates")
    x = gp.Variable(m, "x", domain=[i, t], description="position")
    v = gp.Variable(m, "v", domain=[i, t], description="velocity")
    u = gp.Variable(m, "u", domain=[i, t], description="thrust")
    v.fx[i, t].where[t.first] = 0
    for time, position in WAYPOINTS.items():
        for coordinate, value in zip(("x", "y"), position):
            x.fx[coordinate, f"t{time}"] = value
    move = gp.Equation(m, "move", domain=[i, t])
    move[i, t].where[~t.first] = x[i, t] - x[i, t.lag(1)] == step * v[i, t]
    accelerate = gp.Equation(m, "accelerate", domain=[i, t])
    accelerate[i, t].where[~t.first] = v[i, t] - v[i, t.lag(1)] == step * u[i, t]
    objective = gp.Sum((i, t), weight[t] * gp.math.sqr(u[i, t]))
    model = gp.Model(m, "hovercraft", equations=[move, accelerate], problem="QCP", sense="min", objective=objective)
    model.solve(solver="CONOPT")
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.OptimalLocal)
    positions = x.toDict()
    path = [(positions["x", label], positions["y", label]) for label in t.toList()]
    return {"objective": model.objective_value, "path": path}


if __name__ == "__main__":
    print(solve())

"""Optimal fishing rate with a logistic fish population (Fishing.jl). The solution is a local optimum."""

import gamspy as gp
from _grid import time_grid

X0 = 70
PRICE, COST, GROWTH, CAPACITY, MAX_RATE = 1, 17.5, 0.71, 80.5, 20


def solve():
    m, t, _, step, _ = time_grid(0, 10, 100)
    x = gp.Variable(m, "x", domain=t, description="population")
    u = gp.Variable(m, "u", domain=t, description="fishing rate")
    profit = gp.Variable(m, "profit", domain=t)
    x.lo[t] = 1
    x.l[t] = X0
    u.lo[t], u.up[t] = 0, 1
    x.fx[t].where[t.first] = X0
    profit.fx[t].where[t.first] = 0
    earn = gp.Equation(m, "earn", domain=t)
    earn[t].where[~t.first] = profit[t] - profit[t.lag(1)] == step * (PRICE - COST / x[t]) * u[t] * MAX_RATE
    grow = gp.Equation(m, "grow", domain=t)
    growth = GROWTH * x[t] * (1 - x[t] / CAPACITY) - u[t] * MAX_RATE
    grow[t].where[~t.first] = x[t] - x[t.lag(1)] == step * growth
    objective = gp.Sum(t.where[t.last], profit[t])
    model = gp.Model(m, "fishing", equations=[earn, grow], problem="NLP", sense="max", objective=objective)
    model.solve(solver="IPOPT")
    assert model.status == gp.ModelStatus.OptimalLocal
    return {
        "objective": model.objective_value,
        "population": list(x.toDict().values()),
        "rate": list(u.toDict().values()),
    }


if __name__ == "__main__":
    print(solve())

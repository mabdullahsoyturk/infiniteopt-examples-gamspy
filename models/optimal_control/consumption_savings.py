"""Consumption and savings over a finite life with quadratic utility (consumption_savings.jl)."""

import gamspy as gp
from _grid import time_grid

RHO = 0.025  # discount rate
BLISS = 100  # utility bliss point
LIFE = 10  # life horizon
RATE = 0.05  # interest rate
ENDOWMENT = 100


def solve():
    m, t, time, step, weight = time_grid(0, LIFE, 1000)
    wealth = gp.Variable(m, "wealth", domain=t)
    consumption = gp.Variable(m, "consumption", domain=t)
    wealth.fx[t].where[t.first] = ENDOWMENT
    wealth.fx[t].where[t.last] = 0
    budget = gp.Equation(m, "budget", domain=t)
    budget[t].where[~t.first] = wealth[t] - wealth[t.lag(1)] == step * (RATE * wealth[t] - consumption[t])
    utility = gp.Sum(t, weight[t] * gp.math.exp(-RHO * time[t]) * -gp.math.sqr(consumption[t] - BLISS))
    model = gp.Model(m, "savings", equations=[budget], problem="QCP", sense="max", objective=utility)
    model.solve(solver="CONOPT")
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.OptimalLocal)
    return {
        "objective": model.objective_value,
        "wealth": list(wealth.toDict().values()),
        "consumption": list(consumption.toDict().values()),
    }


if __name__ == "__main__":
    print(solve())

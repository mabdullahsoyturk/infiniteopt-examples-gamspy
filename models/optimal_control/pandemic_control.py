"""Social distancing policy for a pandemic with uncertain incubation rate, SEIR model (pandemic_control.jl).

The grid has 61 points: 51 equidistant ones on [0, 200] and 10 extra ones near 0. As upstream, the
differential equations use orthogonal collocation with three Lobatto nodes per interval, that is with
one additional point in the middle. For an interval of length h with derivatives d_mid and d_end:
x_mid = x_start + h (3 d_mid - d_end) / 4 and x_end = x_start + h d_mid. The control is constant over
each interval, and the integral uses the trapezoid rule on the 61 points. The five samples of the
incubation rate were drawn by InfiniteOpt with seed 1.

The problem has many local optima and solvers end in different ones. Therefore the control found
upstream (stored in data/) is simulated first, which gives values that can be compared, and the
optimization starts from this simulation.
"""

import json
from pathlib import Path

import gamspy as gp

DATA = json.loads((Path(__file__).parents[2] / "data" / "pandemic_control.json").read_text())
SAMPLES = DATA["xi"]
GAMMA, BETA, POPULATION = 0.303, 0.727, 1e5
MAX_INFECTIOUS = 0.02
EXTRA_TIMES = [0.001, 0.002, 0.004, 0.008, 0.02, 0.04, 0.08, 0.2, 0.4, 0.8]
TIMES = sorted([200 * n / 50 for n in range(51)] + EXTRA_TIMES)
INITIAL = {"S": 1 - 1 / POPULATION, "E": 1 / POPULATION, "I": 0, "R": 0}


def solve():
    m = gp.Container()
    t = gp.Set(m, "t", records=[f"t{n}" for n in range(len(TIMES))], description="time points")
    k = gp.Set(m, "k", records=[f"k{n + 1}" for n in range(len(SAMPLES))], description="scenarios")
    state = gp.Set(m, "state", records=list(INITIAL))
    time = gp.Parameter(m, "time", domain=t, records=list(zip(t.toList(), TIMES)))
    h = gp.Parameter(m, "h", domain=t, description="length of the interval that ends in t")
    h[t].where[~t.first] = time[t] - time[t.lag(1)]
    xi = gp.Parameter(m, "xi", domain=k, records=list(zip(k.toList(), SAMPLES)), description="incubation rate")
    x = gp.Variable(m, "x", domain=[state, t, k], type="positive", description="fraction of the population")
    mid = gp.Variable(m, "mid", domain=[state, t, k], type="positive", description="x in the middle of an interval")
    u = gp.Variable(m, "u", domain=t, type="positive", description="distancing")
    x.l["S", t, k] = 1
    mid.l["S", t, k] = 1
    for name, value in INITIAL.items():
        x.fx[name, t, k].where[t.first] = value

    def derivatives(y):
        infection = (1 - u[t]) * BETA * y["S", t, k] * y["I", t, k]
        incubation = xi[k] * y["E", t, k]
        recovery = GAMMA * y["I", t, k]
        return {"S": -infection, "E": infection - incubation, "I": incubation - recovery, "R": recovery}

    d_mid, d_end = derivatives(mid), derivatives(x)
    for s in INITIAL:
        middle = gp.Equation(m, f"middle_{s}", domain=[t, k])
        end = gp.Equation(m, f"end_{s}", domain=[t, k])
        change = h[t] * (3 * d_mid[s] - d_end[s]) / 4
        middle[t, k].where[~t.first] = mid[s, t, k] == x[s, t.lag(1), k] + change
        end[t, k].where[~t.first] = x[s, t, k] == x[s, t.lag(1), k] + h[t] * d_mid[s]
    distancing = gp.Sum(t.where[~t.first], h[t] * (u[t.lag(1)] + u[t]) / 2)
    model = gp.Model(m, "pandemic", equations=m.getEquations(), problem="NLP", sense="min", objective=distancing)

    upstream = gp.Parameter(m, "upstream", domain=t, records=list(zip(t.toList(), DATA["upstream_control"])))
    u.fx[t] = upstream[t]
    model.solve(solver="CONOPT")
    assert model.status in (gp.ModelStatus.OptimalGlobal, gp.ModelStatus.OptimalLocal)
    levels = x.toDict()
    simulation = {
        "objective": model.objective_value,
        "infectious": [[levels["I", point, scenario] for point in t.toList()] for scenario in k.toList()],
    }

    u.lo[t], u.up[t] = 0, 0.8
    x.up["I", t, k] = MAX_INFECTIOUS
    mid.up["I", t, k] = MAX_INFECTIOUS
    model.solve(solver="CONOPT")
    assert model.status == gp.ModelStatus.OptimalLocal
    return {
        "upstream_control": simulation,
        "objective": model.objective_value,
        "not_worse_than_upstream": model.objective_value <= simulation["objective"] + 1e-6,
        "distancing": list(u.toDict().values()),
    }


if __name__ == "__main__":
    print(solve())

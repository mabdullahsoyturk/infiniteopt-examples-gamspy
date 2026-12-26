"""Uniform time grid with the default discretisation of InfiniteOpt.jl.

Derivatives are backward differences, so an equation dx/dt = f(x, u) becomes
x[t] - x[t-1] = step * f(x[t], u[t]) for every point but the first. Integrals use the trapezoid rule.
InfiniteOpt also writes the differential equation at the first point, where the derivative is a
free variable; that equation restricts nothing and is left out.
"""

import gamspy as gp


def time_grid(start, end, points):
    """Container, time set, time values, step and trapezoid weights."""
    m = gp.Container()
    t = gp.Set(m, "t", records=[f"t{n}" for n in range(points)], description="time points")
    step = (end - start) / (points - 1)
    time = gp.Parameter(m, "time", domain=t)
    time[t] = start + (gp.Ord(t) - 1) * step
    weight = gp.Parameter(m, "weight", domain=t, description="trapezoid rule")
    weight[t] = step
    weight[t].where[t.first | t.last] = step / 2
    return m, t, time, step, weight

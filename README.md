# InfiniteOpt.jl examples in GAMSPy

GAMSPy translations of the optimal control and stochastic optimization examples
in the documentation of [InfiniteOpt.jl](https://github.com/infiniteopt/InfiniteOpt.jl).

Translated from `infiniteopt/InfiniteOpt.jl`, folder `docs/src/examples`, at commit
`127d68e7384cced3791371d5c44662a9b806eba8`. This is an independent adaptation,
not affiliated with the InfiniteOpt.jl authors.

## Usage

```sh
uv sync
uv run gamspy install solver ipopt --use-uv
uv run python models/optimal_control/rocket.py   # run one model
uv run pytest -n auto                            # compare every model with its reference value
```

CPLEX and CONOPT come with GAMSPy; the second command adds IPOPT. The larger ones
need a full or academic GAMSPy license.

## Discretization

InfiniteOpt.jl models functions of time or of random parameters and discretizes
them before it calls a solver. Here the discretized problems are written out,
with the same points and rules as upstream:

- Time derivatives are backward differences (implicit Euler), integrals use the
  trapezoid rule. See `models/optimal_control/_grid.py`.
- `pandemic_control` uses orthogonal collocation with three nodes per interval.
- Expectations are averages over the samples that InfiniteOpt.jl drew. The samples
  are stored in `data/`.

## How the translations are checked

Each model defines `solve()`, which returns its results. The test suite compares
them with `oracle/expected.json`, which was recorded by running the original
scripts with Julia. Only the plots were removed, and a seed was set for the two
scripts that draw random numbers without one:

```sh
julia --project=<environment> oracle/run_reference.jl <checkout of infiniteopt/InfiniteOpt.jl>
python oracle/make_expected.py
```

Several problems are nonconvex, so solvers return local optima.

- `hanging_chain` has local optima that differ in the third decimal. The model
  starts from a straight line and reaches the solution reported upstream.
- `pandemic_control` has many local optima. The control found upstream is
  simulated and compared with the upstream trajectories. The optimization then
  starts from it and finds a better local optimum (54.4 instead of 63.1).

In `flexible_design`, constraint `f4` uses `z[1]`; by the pattern of the other
constraints, `z[2]` was probably meant. The model follows the original.

## Models

| Model | Description | Translated from | Reference value |
|---|---|---|---|
| [optimal_control/consumption_savings](models/optimal_control/consumption_savings.py) | Consumption and savings over a finite life with quadratic utility (consumption_savings.jl). | `docs/src/examples/Optimal Control/consumption_savings.jl` | executed |
| [optimal_control/fishing](models/optimal_control/fishing.py) | Optimal fishing rate with a logistic fish population (Fishing.jl). The solution is a local optimum. | `docs/src/examples/Optimal Control/Fishing.jl` | executed |
| [optimal_control/hanging_chain](models/optimal_control/hanging_chain.py) | Hanging chain of length 4 as an optimal control problem (Hanging Chain.jl). | `docs/src/examples/Optimal Control/Hanging Chain.jl` | executed |
| [optimal_control/hovercraft](models/optimal_control/hovercraft.py) | Hovercraft that passes four waypoints with minimum thrust (hovercraft.jl). | `docs/src/examples/Optimal Control/hovercraft.jl` | executed |
| [optimal_control/jennings](models/optimal_control/jennings.py) | Minimum time control of a vehicle with limited steering, Jennings problem (Jennings.jl). | `docs/src/examples/Optimal Control/Jennings.jl` | executed |
| [optimal_control/pandemic_control](models/optimal_control/pandemic_control.py) | Social distancing policy for a pandemic with uncertain incubation rate, SEIR model (pandemic_control.jl). | `docs/src/examples/Optimal Control/pandemic_control.jl` | executed |
| [optimal_control/rocket](models/optimal_control/rocket.py) | Rocket flight over distance 10 in minimum time (Rocket.jl). The solution is a local optimum. | `docs/src/examples/Optimal Control/Rocket.jl` | executed |
| [stochastic_optimization/farmer](models/stochastic_optimization/farmer.py) | Farmer problem with random yields: expected value and CVaR objectives (farmer.jl). | `docs/src/examples/Stochastic Optimization/farmer.jl` | executed |
| [stochastic_optimization/flexible_design](models/stochastic_optimization/flexible_design.py) | Line and generator capacities of a small power network with maximum flexibility (flexible_design.jl). | `docs/src/examples/Stochastic Optimization/flexible_design.jl` | executed |

## Not translated

Nothing. All nine example scripts of the folder are translated. The closed-form
solution and the plots in the scripts are left out.

## License

MIT, as the original. The copyright notice of InfiniteOpt.jl is kept in [LICENSE](LICENSE).

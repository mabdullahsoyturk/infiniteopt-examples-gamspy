"""Select the reference values from oracle/raw_results.json and write oracle/expected.json and data/*.json."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = json.loads((ROOT / "oracle" / "raw_results.json").read_text())
CONTROL, STOCHASTIC = "optimal_control", "stochastic_optimization"
SEEDED = "The script draws samples without a seed. They were drawn with Random.seed!(1) and are stored in data/."


def case(folder, model, source, expected, note=None):
    title = {CONTROL: "Optimal Control", STOCHASTIC: "Stochastic Optimization"}[folder]
    entry = {"source": f"docs/src/examples/{title}/{source}", "kind": "executed"}
    if note:
        entry["note"] = note
    return f"models/{folder}/{model}.py", entry | {"expected": expected}


def objective(name, *keys):
    return {key: RAW[name][key] for key in ("objective", *keys)}


farmer = RAW["farmer"]
assert farmer["samples_cvar"] == farmer["expectation"]["samples"]
expected = dict(
    [
        case(CONTROL, "consumption_savings", "consumption_savings.jl", objective("consumption_savings")),
        case(CONTROL, "fishing", "Fishing.jl", objective("fishing")),
        case(CONTROL, "hanging_chain", "Hanging Chain.jl", objective("hanging_chain")),
        case(CONTROL, "hovercraft", "hovercraft.jl", objective("hovercraft")),
        case(CONTROL, "jennings", "Jennings.jl", objective("jennings")),
        case(
            CONTROL,
            "pandemic_control",
            "pandemic_control.jl",
            {
                "upstream_control": objective("pandemic_control", "infectious"),
                "not_worse_than_upstream": True,
            },
            note=SEEDED
            + " The problem has many local optima. Compared are the objective and the infected fractions for "
            "the control found upstream. The optimization starts there and must not end in a worse point.",
        ),
        case(CONTROL, "rocket", "Rocket.jl", objective("rocket")),
        case(
            STOCHASTIC,
            "farmer",
            "farmer.jl",
            {name: {key: farmer[name][key] for key in ("objective", "land")} for name in ("expectation", "cvar")},
            note=SEEDED,
        ),
        case(STOCHASTIC, "flexible_design", "flexible_design.jl", objective("flexible_design", "flexibility")),
    ]
)
data = {
    "pandemic_control": {
        "seed": 1,
        "xi": RAW["pandemic_control"]["xi"],
        "upstream_control": RAW["pandemic_control"]["u"],
    },
    "farmer": {"seed": 1, "xi": farmer["expectation"]["samples"]},
    "flexible_design": {"seed": 42, "theta": RAW["flexible_design"]["samples"]},
}
(ROOT / "oracle" / "expected.json").write_text(json.dumps(expected, indent=1) + "\n")
for name, content in data.items():
    (ROOT / "data" / f"{name}.json").write_text(json.dumps(content) + "\n")

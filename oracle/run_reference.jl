# Run the original InfiniteOpt.jl examples and record their results.
#
#   julia --project=<environment> oracle/run_reference.jl <checkout of infiniteopt/InfiniteOpt.jl>
#
# The environment needs InfiniteOpt (from the checkout), JuMP, Ipopt, HiGHS, Distributions,
# Interpolations and JSON. The scripts are executed as they are, except that
#   - Plots is not loaded and the plotting calls are replaced by functions that do nothing;
#   - the random number generator is seeded before scripts that draw random numbers without a seed;
#   - `extra` code is appended to read results that the script does not extract.
# The maintenance tests (`@test`) at the end of the scripts are executed as well.
# Random samples are written to data/, the results to oracle/raw_results.json.

using JSON, Random

const ROOT = dirname(@__DIR__)
const EXAMPLES = joinpath(abspath(ARGS[1]), "docs", "src", "examples")

const STUBS = """
plot(args...; kwargs...) = nothing
plot!(args...; kwargs...) = nothing
scatter(args...; kwargs...) = nothing
xlabel!(args...; kwargs...) = nothing
ylabel!(args...; kwargs...) = nothing
layout(args...; kwargs...) = nothing
"""

"Run one example in its own module and return the module."
function run_example(file; seed = nothing, extra = "")
    text = read(joinpath(EXAMPLES, file), String)
    text = replace(text, ", Plots" => "", "using Plots\n" => "\n")
    mod = Module(:Example)
    seed === nothing || Random.seed!(seed)
    Base.include_string(mod, STUBS * text * "\n" * extra, file)
    return mod
end

results = Dict{String, Any}()
record(name, mod) = (results[name] = Base.invokelatest(getglobal, mod, :recorded))

record("consumption_savings", run_example("Optimal Control/consumption_savings.jl"; extra = """
recorded = Dict("objective" => opt_obj, "consumption" => c_opt, "wealth" => B_opt,
                "wealth_closed_form" => BB.(ts), "consumption_closed_form" => cc.(ts))
"""))

record("fishing", run_example("Optimal Control/Fishing.jl"; extra = """
recorded = Dict("objective" => objective_value(m), "population" => x_opt, "profit" => J_opt, "rate" => u_opt)
"""))

record("hanging_chain", run_example("Optimal Control/Hanging Chain.jl"; extra = """
recorded = Dict("objective" => objective_value(m), "x1" => x1_opt, "x2" => x2_opt, "x3" => x3_opt, "u" => u_opt)
"""))

record("hovercraft", run_example("Optimal Control/hovercraft.jl"; extra = """
recorded = Dict("objective" => objective_value(m), "x" => value.(x), "u" => value.(u), "v" => value.(v))
"""))

record("jennings", run_example("Optimal Control/Jennings.jl"; extra = """
recorded = Dict("objective" => objective_value(m), "x1" => x1_opt, "x2" => x2_opt, "x3" => x3_opt, "u" => u_opt)
"""))

record("rocket", run_example("Optimal Control/Rocket.jl"; extra = """
recorded = Dict("objective" => tf_data, "velocity" => v_data, "position" => p_data, "mass" => m_data, "thrust" => u_data)
"""))

pandemic = run_example("Optimal Control/pandemic_control.jl"; seed = 1, extra = """
recorded = Dict("objective" => obj_opt, "u" => u_opt, "infectious" => i_opt ./ 100, "supports" => ts,
                "xi" => supports(ξ), "susceptible" => s_opt ./ 100,
                "stats" => sprint(show, transformation_model(model)))
""")
record("pandemic_control", pandemic)

# The script solves two models in a row, so the results of the first are saved before the second is built.
farmer_file = joinpath(EXAMPLES, "Stochastic Optimization", "farmer.jl")
farmer = let
    text = read(farmer_file, String)
    marker = "# ## CVaR Objective"
    @assert occursin(marker, text)
    text = replace(text, marker => "first_stage = Dict(\"objective\" => objective_value(model), \"land\" => Array(x_opt), " *
                                   "\"samples\" => supports(ξ))\n" * marker)
    mod = Module(:Example)
    Random.seed!(1)
    Base.include_string(mod, text * """
    recorded = Dict("expectation" => first_stage, "cvar" => Dict("objective" => objective_value(model),
                    "land" => Array(x_opt), "profit" => profit), "samples_cvar" => supports(ξ))
    """, "farmer.jl")
    mod
end
record("farmer", farmer)

record("flexible_design", run_example("Stochastic Optimization/flexible_design.jl"; extra = """
recorded = Dict("objective" => opt_obj, "design" => opt_d, "y" => opt_y, "flexibility" => SF, "samples" => supports(θ))
"""))

open(joinpath(ROOT, "oracle", "raw_results.json"), "w") do io
    JSON.print(io, results, 1)
end
for (name, value) in sort(collect(results); by = first)
    println(name, ": ", get(value, "objective", get(value, "expectation", nothing)))
end

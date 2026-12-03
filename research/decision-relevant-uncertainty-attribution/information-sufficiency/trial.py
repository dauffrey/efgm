"""Run the preregistered comparison and retain per-case outcomes and timings."""

import argparse
import json
import platform
from dataclasses import replace
from pathlib import Path
from time import perf_counter_ns

import numpy as np
import scipy

from cases import DIMENSION, REGIMES, make_case
from finite import baseline, evpi, optimize, perfect_signal, realized, realized_sample
from screens import evaluate_queries, loss_ratio, pce_design, recommend, variance_shares


METHODS = ("exact", "pce_shortlist", "margin_shortlist", "margin", "model_variance",
           "policy_variance", "policy_tv", "sobol", "shapley", "random", "none")


def discordance(target, ranking):
    left, right = np.triu_indices(len(target), 1)
    difference = target[left] - target[right]
    ordering = ranking[left] - ranking[right]
    distinct = np.abs(difference) > 1e-10
    if not distinct.any():
        return None
    error = np.where(np.abs(ordering) <= 1e-12, 0.5, (difference * ordering < 0))
    return float(error[distinct].mean())


def run_case(regime, seed):
    problem, changed, logits, policy, value, independent = make_case(regime, seed)
    base = baseline(problem)
    timed = {method: [] for method in METHODS}
    predictions = {}
    # Rotate order between timing repetitions to reduce systematic warm-cache effects.
    for repetition in range(3):
        order = METHODS[repetition:] + METHODS[:repetition]
        for method in order:
            start = perf_counter_ns()
            prediction = recommend(problem, base, method, logits, policy, value, independent, 6021 + seed)
            timed[method].append(perf_counter_ns() - start)
            predictions[method] = prediction

    # Reference vectors and evaluation data computed outside timed method calls.
    indices = range(len(problem.queries))
    exact, _ = evaluate_queries(problem, indices, base.gross_value)
    shifted_problem = replace(problem, prior=changed)
    shifted_base = baseline(shifted_problem)
    exact_shifted, _ = evaluate_queries(shifted_problem, indices, shifted_base.gross_value)
    perfect_value = evpi(problem)
    assert exact.max() <= perfect_value + 1e-10
    if exact_shifted.max() <= 0:
        oracle_shifted = shifted_base.gross_value
    else:
        oracle_shifted = shifted_base.gross_value + exact_shifted.max()
    diagnostic = predictions["pce_shortlist"][2]
    true = variance_shares(problem.states, value[:, None], problem.prior)
    true_shifted = variance_shares(problem.states, value[:, None], changed)
    attr = {
        "status": diagnostic.status,
        "reason": diagnostic.reason,
        "nominal_validation_loss_ratio": diagnostic.validation_error,
        "nominal_singleton_shares": true[:DIMENSION].tolist(),
        "shifted_conditional_singleton_shares": true_shifted[:DIMENSION].tolist(),
        "fit_count": int(diagnostic.coefficients is not None),
        "validation_count": int(diagnostic.validation_error is not None),
    }
    if diagnostic.coefficients is not None:
        train = np.random.default_rng(6021 + seed).choice(len(value), 192, p=problem.prior)
        prediction = pce_design(problem.states, problem.prior @ problem.states) @ diagnostic.coefficients
        attr["shifted_loss_ratio"] = loss_ratio(value, prediction, value[train].mean(), changed)
    if diagnostic.scores is not None:
        error = np.abs(diagnostic.scores[:DIMENSION] - true[:DIMENSION])
        attr["first_order_mae"] = float(error.mean())
        attr["first_order_max_abs_error"] = float(error.max())
        attr["pce_first_order"] = diagnostic.scores[:DIMENSION].tolist()

    rng = np.random.default_rng(4982 + seed)
    state_draws = [rng.choice(len(value), 512, p=law) for law in (problem.prior, changed)]
    uniforms = rng.random(512)
    results = {}
    true_ranking = exact
    for name, (chosen, plan, screen, shortlist, outcomes, margin_outcomes) in predictions.items():
        query = None if chosen is None else problem.queries[chosen]
        likelihood = np.ones((len(value), 1)) if query is None else query.likelihood
        cost = 0 if query is None else query.cost
        nominal, unsafe, risk = realized(problem, likelihood, plan, problem.prior, cost)
        shifted, unsafe_shifted, risk_shifted = realized(problem, likelihood, plan, changed, cost)
        assert max(unsafe, unsafe_shifted) == 0
        regret = base.gross_value + max(0, exact.max()) - nominal
        if exact.max() > 1e-12 and name not in ("none",):
            retained = bool(np.any(np.isclose(exact[shortlist], exact.max(), atol=1e-10, rtol=0)))
        else:
            retained = None
        ranking = screen.scores
        if name == "exact":
            ranking = exact
        results[name] = {
            "chosen_query": None if query is None else query.axes,
            "actions_by_signal": plan.actions.tolist(),
            "median_runtime_ns": int(np.median(timed[name])),
            "shortlist": None if name == "none" else [int(index) for index in shortlist],
            "full_utility_outcomes": outcomes,
            "margin_utility_outcomes": margin_outcomes,
            "status": screen.status,
            "pairwise_ranking_error": None if ranking is None else discordance(true_ranking, ranking),
            "positive_optimum_retained": retained,
            "utility": nominal,
            "shifted_utility": shifted,
            "sampled_utility": realized_sample(problem, likelihood, plan, state_draws[0], uniforms, cost),
            "sampled_shifted_utility": realized_sample(problem, likelihood, plan, state_draws[1], uniforms, cost),
            "regret": max(0, regret),
            "shifted_oracle_regret": max(0, oracle_shifted - shifted),
            "predicted_net_gain": nominal - base.gross_value,
            "shifted_realized_net_gain_vs_nominal_no_query_policy": shifted
                - float(changed @ problem.utility[:, base.actions[0]]),
            "hard_violation_probability": unsafe,
            "shifted_hard_violation_probability": unsafe_shifted,
            "soft_failure_probability": risk,
            "shifted_soft_failure_probability": risk_shifted,
        }
    costs = [query.cost for query in problem.queries]
    reference = {
        "EVPI": perfect_value,
        "query_axes": [query.axes for query in problem.queries],
        "query_costs": costs,
        "gross_EVSI": (exact + costs).tolist(),
        "net_EVSI": exact.tolist(),
        "shifted_net_EVSI": exact_shifted.tolist(),
        "EVPPI": [optimize(problem, perfect_signal(problem.states, query.axes)).gross_value
                  - base.gross_value for query in problem.queries],
    }
    assert np.all(np.asarray(reference["gross_EVSI"]) >= -1e-10)
    assert np.all(np.asarray(reference["gross_EVSI"]) <= np.asarray(reference["EVPPI"]) + 1e-10)
    assert max(reference["EVPPI"]) <= perfect_value + 1e-10
    return {"regime": regime, "seed": seed, "independent": independent,
            "descriptive_model_trace_variance": float(np.sum(problem.prior @
                                                            (logits - problem.prior @ logits)**2)),
            "descriptive_mean_policy_TV": float(problem.prior @
                                                (np.abs(policy - problem.prior @ policy).sum(axis=1) / 2)),
            "reference": reference, "attribution": attr, "methods": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    cases = [run_case(regime, seed) for regime in REGIMES for seed in range(6)]
    payload = {"python": platform.python_version(), "platform": platform.platform(),
               "numpy": np.__version__, "scipy": scipy.__version__,
               "timing_unit": "nanoseconds", "cases": cases}
    args.output.write_text(json.dumps(payload, separators=(",", ":"), allow_nan=False) + "\n")


if __name__ == "__main__":
    main()

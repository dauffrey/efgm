"""Aggregate the retained finite-state trial records without refitting."""

import argparse
import json
from collections import Counter
from pathlib import Path
from statistics import mean, median


def aggregate(cases):
    covered = [case for case in cases if case["attribution"]["status"] == "applicable"]
    statuses = Counter(case["attribution"]["status"] for case in cases)
    independent = sum(case["independent"] for case in cases)

    def stats(fields, key, reduce=mean):
        values = [row[key] for row in fields if row.get(key) is not None]
        return reduce(values) if values else None

    comparators = {}
    for method in cases[0]["methods"]:
        rows = [case["methods"][method] for case in cases]
        comparators[method] = {
            key: stats(rows, key) for key in (
                "regret", "shifted_oracle_regret", "utility", "shifted_utility", "sampled_utility",
                "sampled_shifted_utility", "pairwise_ranking_error", "positive_optimum_retained",
                "full_utility_outcomes", "margin_utility_outcomes", "soft_failure_probability",
                "shifted_soft_failure_probability", "hard_violation_probability",
                "shifted_hard_violation_probability", "predicted_net_gain",
                "shifted_realized_net_gain_vs_nominal_no_query_policy",
            )
        }
        comparators[method].update(
            acquisitions=sum(row["chosen_query"] is not None for row in rows),
            statuses=dict(Counter(row["status"] for row in rows)),
            max_nominal_regret=stats(rows, "regret", max),
            median_runtime_ms=stats(rows, "median_runtime_ns", median) / 1e6,
            shifted_mean_gain_error=mean(abs(row["predicted_net_gain"]
                                             - row["shifted_realized_net_gain_vs_nominal_no_query_policy"])
                                         for row in rows),
            shifted_loss_count=sum(
                row["predicted_net_gain"] > 1e-12
                and row["shifted_realized_net_gain_vs_nominal_no_query_policy"] < -1e-12
                for row in rows),
        )

    pce_covered = [case["methods"]["pce_shortlist"] for case in covered]
    attribution = [case["attribution"] for case in covered]
    return {
        "cases": len(cases),
        "pce_statuses": dict(statuses),
        "pce_coverage": len(covered) / len(cases),
        "pce_independent_coverage": len(covered) / independent if independent else None,
        "pce_fits": sum(case["attribution"]["fit_count"] for case in cases),
        "pce_validations": sum(case["attribution"]["validation_count"] for case in cases),
        "pce_abstention_reasons": dict(Counter(case["attribution"]["reason"] for case in cases
                                              if case["attribution"]["status"] != "applicable")),
        "pce_covered_mae": stats(attribution, "first_order_mae"),
        "pce_covered_max_attribution_error": stats(attribution, "first_order_max_abs_error", max),
        "pce_covered_retention": stats(pce_covered, "positive_optimum_retained"),
        "pce_covered_positive_cases": sum(row["positive_optimum_retained"] is not None for row in pce_covered),
        "pce_covered_nominal_loss_ratio": stats(attribution, "nominal_validation_loss_ratio"),
        "pce_covered_shifted_loss_ratio": stats(attribution, "shifted_loss_ratio"),
        "pce_shifted_fidelity_fails": sum((row.get("shifted_loss_ratio") or 0) > 0.25 for row in attribution),
        "mean_model_trace_variance": mean(case["descriptive_model_trace_variance"] for case in cases),
        "mean_policy_TV": mean(case["descriptive_mean_policy_TV"] for case in cases),
        "methods": comparators,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=Path)
    args = parser.parse_args()
    data = json.loads(args.records.read_text())
    cases = data.pop("cases")
    result = aggregate(cases)
    pce = result["methods"]["pce_shortlist"]
    exact = result["methods"]["exact"]
    margin = result["methods"]["margin_shortlist"]
    gates = {
        "coverage": result["pce_independent_coverage"] >= 0.70 and result["pce_coverage"] >= 0.60,
        "attribution": result["pce_covered_mae"] is not None and result["pce_covered_mae"] <= 0.05,
        "positive_optimum_retention": (result["pce_covered_retention"] is not None
                                      and result["pce_covered_retention"] >= 0.95),
        "nominal_utility": pce["regret"] <= 0.01 and pce["max_nominal_regret"] <= 0.05,
        "shifted_utility": pce["shifted_oracle_regret"] <= 0.02,
        "zero_violations": all(
            row["hard_violation_probability"] == row["shifted_hard_violation_probability"] == 0
            for case in cases for row in case["methods"].values()),
        "runtime": pce["median_runtime_ms"] <= exact["median_runtime_ms"] * 0.80,
        "margin_comparison": pce["utility"] >= margin["utility"] - 0.005,
    }
    regimes = dict.fromkeys(case["regime"] for case in cases)
    result["gates"] = gates
    print(json.dumps({"environment": data, "overall": result,
                      "by_regime": {regime: aggregate([row for row in cases if row["regime"] == regime])
                                    for regime in regimes}}, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

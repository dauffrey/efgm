"""Exploratory controls with synthetic truth. See mathematics.md for estimands."""

import itertools
import json
import math

import numpy as np
from numpy.polynomial.hermite_e import hermevander
from scipy.special import expit, softmax


def uncertainty_fit():
    """Fit value directly and via an additive-log-ratio policy surrogate."""
    train = np.random.default_rng(561).standard_normal((1000, 2))
    test = np.random.default_rng(562).standard_normal((10000, 2))
    shifted = test * [1, 2] + [0, 2]

    def logits(points):
        return points @ [[20, 20], [0.5, -0.5]]

    def design(points, degree):
        indices = [(i, j) for i in range(degree + 1) for j in range(degree + 1 - i)]
        scale = np.sqrt([math.factorial(i) for i in range(degree + 1)])
        left, right = (hermevander(x, degree) / scale for x in points.T)
        return np.column_stack([left[:, i] * right[:, j] for i, j in indices]), indices

    def audit(pred, target, baseline):
        return {
            "relative_mse": float(np.mean((pred - target) ** 2) / np.var(target)),
            "training_mean_baseline_mse": float(np.mean((baseline - target) ** 2)),
            "invalid_probability_fraction": float(np.mean((pred < 0) | (pred > 1))),
        }

    value = expit(train[:, 1])
    test_value, shifted_value = expit(test[:, 1]), expit(shifted[:, 1])
    policy = softmax(logits(test), axis=1)
    offsets = np.linspace(-1000, 1000, len(test))
    shifted_policy = softmax(logits(test) + offsets[:, None], axis=1)
    max_policy_error = float(np.max(np.abs(policy - shifted_policy)))
    assert max_policy_error < 1e-12

    results = {}
    for degree in (1, 3, 5):
        phi, indices = design(train, degree)
        value_coef = np.linalg.lstsq(phi, value, rcond=None)[0]
        log_ratio_coef = np.linalg.lstsq(phi, train[:, 1], rcond=None)[0]
        square = value_coef**2
        nominal_phi, _ = design(test, degree)
        shift_phi, _ = design(shifted, degree)
        first = [sum(w for w, index in zip(square, indices, strict=True)
                     if index[axis] > 0 and index[1 - axis] == 0) / square[1:].sum()
                 for axis in range(2)]
        nominal_log_ratio = audit(expit(nominal_phi @ log_ratio_coef), test_value, value.mean())
        shifted_log_ratio = audit(expit(shift_phi @ log_ratio_coef), shifted_value, value.mean())
        assert nominal_log_ratio["relative_mse"] < 1e-20
        assert shifted_log_ratio["relative_mse"] < 1e-20
        results[degree] = {
            "value_sobol_first": first,
            "value_nominal": audit(nominal_phi @ value_coef, test_value, value.mean()),
            "value_shifted": audit(shift_phi @ value_coef, shifted_value, value.mean()),
            "policy_log_ratio_nominal": nominal_log_ratio,
            "policy_log_ratio_shifted": shifted_log_ratio,
        }

    # Population PCA has variance shares 1600/1601 and 1/1601. Retaining only
    # the first population PC keeps the independent offset, so the exact
    # conditional mean of the value is 0.5 regardless of offset.
    variance_share = 1600 / 1601
    assert results[3]["value_sobol_first"][1] > 0.99
    assert results[5]["value_shifted"]["relative_mse"] > results[5]["value_nominal"]["relative_mse"]
    return {
        "max_shift_policy_error": max_policy_error,
        "argmax_changes_after_offset": int(np.count_nonzero(policy.argmax(1) != shifted_policy.argmax(1))),
        "model_variance_shares_offset_contrast": [variance_share, 1 - variance_share],
        "oracle_value_sobol_offset_contrast": [0, 1],
        "rank_one_population_PCA": audit(0.5, test_value, value.mean()),
        "mean_tv_from_barycenter": float(np.mean(np.abs(policy[:, 0] - policy[:, 0].mean()))),
        "value_variance": float(np.var(test_value)),
        "degree_sweep": results,
    }


def dependence():
    """A predictive proxy can receive attribution without a direct input effect."""
    rng = np.random.default_rng(563)
    n = 100_000
    x, noise = rng.standard_normal((2, n))
    rho = 0.8
    w = rho * x + math.sqrt(1 - rho**2) * noise
    # Y = X. Var(E[Y|X]) = 1; Var(E[Y|W]) = rho²; full coalition = 1.
    conditional = float(np.var(rho * w) / np.var(x))
    assert abs(conditional - rho**2) < 0.02
    return {
        "rho": rho,
        "conditional_variance_shares": [1, rho**2],
        "population_shapley_effects": [1 - rho**2 / 2, rho**2 / 2],
        "simulated_proxy_conditional_share": conditional,
        "product_coefficient_shares_invalid_for_joint_law": [1, 0],
    }


def payoff_after_information(payoffs, signal):
    """Exact posterior reoptimization on equally likely finite states."""
    posterior_maximum_sum = 0.0
    for observation in np.unique(signal):
        in_group = signal == observation
        posterior_maximum_sum += payoffs[in_group].sum(axis=0).max()
    return float(posterior_maximum_sum / len(payoffs))


def explained_variance_shares(target, *signals):
    """First-order conditional-mean variance ratios for equally likely states."""
    return [float(np.var([target[signal == level].mean() for level in signal]) / np.var(target))
            for signal in signals]


def decision_controls():
    states = np.array(list(itertools.product([-1, 1], repeat=2)))
    x, z = states.T
    # The fixed deployed policy uses X. A normative decision-maker needs Z.
    payoffs = np.column_stack([np.zeros(len(states)), z])
    deployed_value = expit(2.0 * x) * z
    base = float(payoffs.mean(axis=0).max())
    evppi = [payoff_after_information(payoffs, signal) - base for signal in (x, z)]
    # Symmetric measurement accuracy 3/4 by using four equally likely errors.
    noisy_payoffs = np.repeat(payoffs, 4, axis=0)
    noisy_signal = (z[:, None] * [1, 1, 1, -1]).ravel()
    evsi = payoff_after_information(noisy_payoffs, noisy_signal) - base
    # A separate utility contrast gives a strict reversed ranking. A and B
    # share X as a payoff offset and X alone carries all value variance for A.
    shared_payoffs = np.column_stack([10 * x, 10 * x + z])
    shared_evppi = [payoff_after_information(shared_payoffs, signal)
                    - shared_payoffs.mean(axis=0).max() for signal in (x, z)]
    # Pure interaction: either single measurement leaves the decision unchanged.
    xor_payoffs = np.column_stack([np.zeros(len(states)), x * z])
    assert evppi == shared_evppi == [0, 0.5]
    assert evsi == 0.25
    xor_evppi = [payoff_after_information(xor_payoffs, signal) for signal in (x, z)]
    xor_first = explained_variance_shares(xor_payoffs[:, 1], x, z)
    xor_total = [1 - share for share in reversed(xor_first)]
    xor_shapley = [(first + total) / 2 for first, total in zip(xor_first, xor_total, strict=True)]
    assert xor_evppi == xor_first == [0, 0]
    assert xor_payoffs.max(axis=1).mean() == 0.5

    # Crossed reward/seed control: probability of A depends only on seed S.
    seed_policy = expit(2.0 * z)
    reward_only_predictor = seed_policy.mean()
    assert np.allclose([seed_policy[x == sign].mean() for sign in [-1, 1]], 0.5)
    return {
        "fixed_A_value_sobol_with_shared_payoff_offset": explained_variance_shares(shared_payoffs[:, 0], x, z),
        "perfect_information_gains_for_X_Z": evppi,
        "noisy_Z_EVSI_at_75_percent_accuracy": evsi,
        "noisy_Z_net_EVSI_cost_0.30": evsi - 0.30,
        "deployed_policy_value_mean": float(deployed_value.mean()),
        "deployed_policy_expected_regret": float(payoffs.max(axis=1).mean() - deployed_value.mean()),
        "pure_interaction_first_total_shapley": [xor_first, xor_total, xor_shapley],
        "pure_interaction_EVPI": float(xor_payoffs.max(axis=1).mean()),
        "pure_interaction_single_mode_EVPPI": xor_evppi,
        "seed_only_control": {
            "reward_conditioned_explained_variance_fraction": 0,
            "seed_conditioned_explained_variance_fraction": 1,
            "reward_only_baseline_relative_mse": float(
                np.mean((seed_policy - reward_only_predictor)**2) / np.var(seed_policy)
            ),
            "mean_tv_from_barycenter": float(np.mean(np.abs(seed_policy - seed_policy.mean()))),
        },
        "constant_policy_constant_gold": {"normalized_sobol": None, "reason": "zero variance"},
        "same_mean_viability_counterexample": {
            "always_zero_vs_symmetric_plus_minus_one": {"expected_utility": [0, 0],
                                                        "probability_below_zero": [0, 0.5]},
        },
    }


if __name__ == "__main__":
    print(json.dumps({
        "shift_and_fidelity": uncertainty_fit(),
        "dependent_inputs": dependence(),
        "decision_controls": decision_controls(),
    }, indent=2, allow_nan=False))

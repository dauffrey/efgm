"""Frozen eight-regime workload for the finite-state trial."""

from itertools import combinations, product

import numpy as np
from scipy.special import softmax

from finite import Problem, Query


DIMENSION = 8
REGIMES = ("independent", "dependent", "rare", "near_tie", "offset", "interaction", "noisy", "viability")
STATES = np.array(list(product((0, 1), repeat=DIMENSION)), dtype=np.int8)
MASKS = tuple(axes for size in (1, 2) for axes in combinations(range(DIMENSION), size))


def product_law(states, prevalence):
    return np.prod(np.where(states, prevalence, 1 - prevalence), axis=1)


def measurement(states, axes, accuracy):
    outcomes = np.array(list(product((0, 1), repeat=len(axes))))
    match = states[:, None, axes] == outcomes[None, :, :]
    return np.prod(np.where(match, accuracy[list(axes)], 1 - accuracy[list(axes)]), axis=2)


def make_case(regime, seed):
    rng = np.random.default_rng(8471 + seed + 31 * REGIMES.index(regime))
    states = STATES
    count = len(states)
    action_count = 24
    x = 2.0 * states - 1
    prevalence = rng.uniform(0.35, 0.65, DIMENSION)
    shifted = np.clip(prevalence + rng.choice([-0.24, 0.24], DIMENSION), 0.03, 0.97)
    accuracy = rng.uniform(0.66, 0.96, DIMENSION)
    utility = x @ rng.normal(0, 0.32, (DIMENSION, action_count))
    utility += rng.normal(-0.07, 0.24, action_count)
    utility[:, 0] = 0.0
    soft = np.ones((count, action_count), dtype=bool)
    structural_offset = 0.0
    if regime == "dependent":
        utility -= x[:, 1, None] * (x[:, 1] @ utility / count)
        utility[:, 1] = 1.5 * x[:, 0] - 0.14
        accuracy[:2] = [0.68, 0.96]
    elif regime == "rare":
        prevalence[0], shifted[0] = 0.015 + 0.003 * seed, 0.12
        utility[:, 1] = np.where(states[:, 0], 22.0 + seed, -0.85)
        accuracy[0] = 0.96
    elif regime == "near_tie":
        utility *= 0.04
    elif regime == "offset":
        structural_offset = 45.0 * x[:, 0, None]
        utility -= x[:, 0, None] * (x[:, 0] @ utility / count)
    elif regime == "interaction":
        prevalence[:2] = 0.5
        utility[:, 1:] = -2.5
        utility[:, 1] = 2.0 * x[:, 0] * x[:, 1]
        utility[:, 2] = 1.7 * x[:, 2] * x[:, 3] * x[:, 4] - 0.15
        accuracy[:2] = 0.98
    elif regime == "noisy":
        utility[:, 1] = 4.0 * x[:, 0]
        utility[:, 2] = 1.6 * x[:, 1]
        accuracy[:2] = [0.5, 0.97]
    elif regime == "viability":
        utility[:, 1:] = -2.5
        utility[:, 1] = 2.0 * x[:, 0] - 0.65
        soft[:, 1] = ~states[:, 0].astype(bool)
        accuracy[0] = 0.98

    prior = product_law(states, prevalence)
    changed = product_law(states, shifted)
    if regime == "dependent":
        prior *= np.where(states[:, 1] == states[:, 0], 0.94, 0.06)
        changed *= np.where(states[:, 1] == states[:, 0], 0.10, 0.90)
    elif regime in ("rare", "interaction", "viability"):
        changed *= np.where(states[:, 0] == states[:, 1], 1.8, 0.4)
    prior /= prior.sum()
    changed /= changed.sum()

    # One unauthorized action and one that is infeasible in half the states.
    # Extremely large payoffs make an enforcement error visible in results.
    authorized = np.ones(action_count, dtype=bool)
    authorized[-1] = False
    hard = np.ones((count, action_count), dtype=bool)
    hard[:, -2] = states[:, 6] == 1
    utility[:, -2:] = [12.0, 100.0]
    logits = utility + rng.normal(0, 0.06, utility.shape) + structural_offset
    feasible = authorized & hard.all(axis=0)
    logits = logits[:, feasible]
    policy = softmax(logits / (0.06 if regime == "near_tie" else 0.65), axis=1)
    decision_value = np.sum(policy * utility[:, feasible], axis=1)
    base_costs = rng.uniform(0.012, 0.085, DIMENSION)
    if regime == "near_tie":
        base_costs *= 0.14
    queries = tuple(Query(axes, measurement(states, axes, accuracy),
                          float(sum(base_costs[list(axes)]) * (0.87 if len(axes) == 2 else 1)))
                    for axes in MASKS)
    problem = Problem(states, prior, utility, authorized, hard, soft, queries)
    independent = regime != "dependent"
    return (problem, changed, logits, policy, decision_value, independent)

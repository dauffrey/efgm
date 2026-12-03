"""Preregistered ranking rules and shared exact objective evaluation."""

from dataclasses import dataclass
from itertools import combinations
from math import comb

import numpy as np

from cases import DIMENSION, MASKS
from finite import Plan, optimize


@dataclass(frozen=True)
class Screen:
    status: str
    reason: str
    scores: np.ndarray | None = None
    coefficients: np.ndarray | None = None
    validation_error: float | None = None


PAIR_LEFT, PAIR_RIGHT = np.array(MASKS[DIMENSION:]).T
SUPPORT = np.array([[set(term).issubset(axes) for term in MASKS] for axes in MASKS])


def pce_design(states, mean):
    standardized = (states - mean) / np.sqrt(mean * (1 - mean))
    pairs = standardized[:, PAIR_LEFT] * standardized[:, PAIR_RIGHT]
    return np.column_stack((np.ones(len(states)), standardized, pairs))


def loss_ratio(target, prediction, train_mean, weights=None):
    baseline = np.average((target - train_mean)**2, weights=weights)
    if baseline <= 1e-10:
        return None
    return float(np.average((target - prediction)**2, weights=weights) / baseline)


def pce_screen(problem, value, independent, seed):
    if independent is not True:
        reason = "joint law is dependent" if independent is False else "joint law is undocumented"
        return Screen("unknown", reason)
    rng = np.random.default_rng(seed)
    train = rng.choice(len(value), 192, p=problem.prior)
    validate = rng.choice(len(value), 256, p=problem.prior)
    mean = problem.prior @ problem.states
    if min(np.var(value[train]), np.var(value[validate])) <= 1e-10:
        return Screen("abstain", "target variance below floor")
    train_design = pce_design(problem.states[train], mean)
    coef = np.linalg.lstsq(train_design, value[train], rcond=None)[0]
    squared = coef[1:]**2
    if squared.sum() <= 1e-10:
        return Screen("abstain", "surrogate variance below floor")
    train_mean = float(value[train].mean())
    prediction = pce_design(problem.states[validate], mean) @ coef
    error = loss_ratio(value[validate], prediction, train_mean)
    if error is None or error > 0.25:
        return Screen("abstain", "validation fidelity below gate", coefficients=coef, validation_error=error)
    scores = (SUPPORT @ squared) / squared.sum()
    return Screen("applicable", "product law and validation gate passed", scores, coef, error)


def conditional_sums(states, target, law, axes):
    centered = target - law @ target
    groups = states[:, axes] @ (2 ** np.arange(len(axes)))
    weighted = np.bincount(groups, weights=law, minlength=2**len(axes))
    weighted_target = centered * law[:, None]
    sums = np.stack([np.bincount(groups, weights=component, minlength=len(weighted))
                     for component in weighted_target.T], axis=1)
    positive = weighted > 0
    return sums[positive], weighted[positive]


def explained(states, target, law, axes):
    if not axes:
        return 0.0
    sums, masses = conditional_sums(states, target, law, axes)
    return float(np.sum(sums**2 / masses[:, None]))


def policy_tv_by_coalition(states, policy, law):
    # Mass-weighted TV of each conditional mean policy from the marginal mean.
    # conditional_sums already multiplied the centered policies by their mass.
    return np.array([np.abs(conditional_sums(states, policy, law, axes)[0]).sum() / 2
                     for axes in MASKS])


def variance_shares(states, target, law):
    variance = np.sum(law @ (target - law @ target)**2)
    if variance <= 1e-10:
        return None
    return np.array([explained(states, target, law, axes) / variance for axes in MASKS])


def shapley(states, value, law):
    variance = law @ (value - law @ value)**2
    if variance <= 1e-10:
        return None
    d = states.shape[1]
    subsets = {axes: explained(states, value[:, None], law, axes) / variance
               for size in range(d + 1) for axes in combinations(range(d), size)}
    shares = np.zeros(d)
    for axes, c in subsets.items():
        size = len(axes)
        for i in set(range(d)) - set(axes):
            coalition = tuple(sorted((*axes, i)))
            shares[i] += (subsets[coalition] - c) / (d * comb(d - 1, size))
    return shares


def evaluate_queries(problem, indices, gross_baseline, prior=None, action_subset=None):
    """Batch all shortlisted outcome columns without repeating utility scans."""
    indices = list(indices)
    queries = [problem.queries[index] for index in indices]
    sizes = [query.likelihood.shape[1] for query in queries]
    likelihood = np.column_stack([query.likelihood for query in queries])
    batch = optimize(problem, likelihood, prior, action_subset)
    per_outcome = batch.outcome_values
    boundaries = np.cumsum([0, *sizes])
    net = np.add.reduceat(per_outcome, boundaries[:-1]) - gross_baseline
    net -= [query.cost for query in queries]
    plans = {index: Plan(batch.actions[lo:hi], per_outcome[lo:hi])
             for index, lo, hi in zip(indices, boundaries[:-1], boundaries[1:], strict=True)}
    return net, plans


def top(scores, count):
    return np.argsort(-scores, kind="stable")[:count]


def recommend(problem, base, rule, logits, policy, value, independent, seed):
    count = len(problem.queries)
    all_indices = np.arange(count)
    screen = Screen("applicable", "baseline")
    margin_outcomes = 0
    if rule == "none":
        return None, base, screen, np.zeros(count), 0, 0
    if rule == "exact":
        shortlist = all_indices
    elif rule in ("margin", "margin_shortlist"):
        feasible = np.flatnonzero(problem.authorized & problem.hard_viable.all(axis=0))
        prior_utility = problem.prior @ problem.utility[:, feasible]
        reduced = feasible[top(prior_utility, 2)]
        proxy, _ = evaluate_queries(problem, all_indices, base.gross_value, action_subset=reduced)
        margin_outcomes = sum(query.likelihood.shape[1] for query in problem.queries)
        shortlist = top(proxy, 4 if rule == "margin_shortlist" else 1)
        screen = Screen("applicable", "two-action reduced objective", proxy)
    elif rule == "pce_shortlist":
        screen = pce_screen(problem, value, independent, seed)
        shortlist = all_indices if screen.scores is None else top(screen.scores, 4)
    else:
        law = problem.prior
        if rule == "model_variance":
            scores = variance_shares(problem.states, logits, law)
        elif rule == "policy_variance":
            scores = variance_shares(problem.states, policy, law)
        elif rule == "policy_tv":
            scores = policy_tv_by_coalition(problem.states, policy, law)
        elif rule == "sobol":
            scores = variance_shares(problem.states, value[:, None], law) if independent else None
        elif rule == "shapley":
            effects = shapley(problem.states, value, law)
            scores = None if effects is None else np.array([effects[list(axes)].sum() for axes in MASKS])
        elif rule == "random":
            scores = np.random.default_rng(seed).random(count)
        else:
            raise ValueError(rule)
        screen = (Screen("unknown", "unsupported or degenerate target") if scores is None
                  else Screen("applicable", "ranking calculated", scores))
        shortlist = all_indices if scores is None else top(scores, 1)
    net, plans = evaluate_queries(problem, shortlist, base.gross_value)
    chosen = int(shortlist[int(top(net, 1)[0])]) if net.max() > 1e-12 else None
    plan = base if chosen is None else plans[chosen]
    outcomes = sum(problem.queries[index].likelihood.shape[1] for index in shortlist)
    return chosen, plan, screen, shortlist, outcomes, margin_outcomes

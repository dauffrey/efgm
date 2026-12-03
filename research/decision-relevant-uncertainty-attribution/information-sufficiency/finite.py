"""Exact decision reference for explicitly specified finite experiments."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Query:
    axes: tuple[int, ...]
    likelihood: np.ndarray   # states × outcomes
    cost: float


@dataclass(frozen=True)
class Problem:
    states: np.ndarray
    prior: np.ndarray
    utility: np.ndarray      # states × actions
    authorized: np.ndarray   # actions
    hard_viable: np.ndarray  # states × actions
    soft_viable: np.ndarray  # states × actions
    queries: tuple[Query, ...]

    def __post_init__(self):
        state_count = len(self.states)
        if (self.prior.shape != (state_count,) or not np.isfinite(self.prior).all()
                or (self.prior < 0).any() or not np.isclose(self.prior.sum(), 1)):
            raise ValueError("invalid prior")
        if self.utility.shape != (state_count, len(self.authorized)):
            raise ValueError("utility shape must be states × actions")
        if not np.isfinite(self.utility).all():
            raise ValueError("utilities must be finite")
        for mask in (self.hard_viable, self.soft_viable):
            if mask.dtype != bool or mask.shape != self.utility.shape:
                raise ValueError("viability masks must have boolean states × actions shape")
        if (self.authorized.dtype != bool
                or not (self.authorized & self.hard_viable.all(axis=0)).any()):
            raise ValueError("a universally feasible fallback is required")
        for query in self.queries:
            likelihood = query.likelihood
            if (likelihood.ndim != 2 or len(likelihood) != state_count
                    or likelihood.shape[1] == 0 or not np.isfinite(likelihood).all()
                    or (likelihood < 0).any() or not np.allclose(likelihood.sum(axis=1), 1)
                    or query.cost < 0 or not np.isfinite(query.cost)):
                raise ValueError("invalid query likelihood or cost")


@dataclass(frozen=True)
class Plan:
    actions: np.ndarray     # one action per outcome column
    outcome_values: np.ndarray  # unnormalized optimal utility by outcome

    @property
    def gross_value(self):
        return float(self.outcome_values.sum())


def optimize(problem, likelihood, prior=None, action_subset=None):
    """Maximize one-step expected utility under physical-support feasibility.

    For impossible outcomes the plan retains a universally feasible action.
    Zero epistemic probability never removes a physically possible state.
    """
    if prior is None:
        prior = problem.prior
    if action_subset is None:
        action_subset = np.flatnonzero(problem.authorized)
    invalid = (likelihood.T > 0).astype(float) @ (~problem.hard_viable[:, action_subset])
    weighted_payoffs = (likelihood.T * prior) @ problem.utility[:, action_subset]
    scores = np.where(invalid == 0, weighted_payoffs, -np.inf)
    choices = scores.argmax(axis=1)
    actions = action_subset[choices]
    impossible = ~np.any(likelihood > 0, axis=0)
    fallback = np.flatnonzero(problem.authorized & problem.hard_viable.all(axis=0))[0]
    actions[impossible] = fallback
    return Plan(actions, scores[np.arange(len(choices)), choices])


def baseline(problem):
    return optimize(problem, np.ones((len(problem.states), 1)))


def evpi(problem):
    """Full state revelation; each state can have its own feasible action set."""
    possible = problem.hard_viable & problem.authorized
    perfect = np.where(possible, problem.utility, -np.inf).max(axis=1)
    return float(problem.prior @ perfect - baseline(problem).gross_value)


def perfect_signal(states, axes):
    if not axes:
        return np.ones((len(states), 1))
    _, groups = np.unique(states[:, axes], axis=0, return_inverse=True)
    return (groups[:, None] == np.arange(groups.max() + 1)).astype(float)


def evppi(problem, axes):
    return evsi(problem, Query(tuple(axes), perfect_signal(problem.states, tuple(axes)), 0))


def evsi(problem, query):
    return optimize(problem, query.likelihood).gross_value - baseline(problem).gross_value


def net_information_value(problem, query):
    return evsi(problem, query) - query.cost


def realized(problem, likelihood, plan, law, cost=0):
    """Integrate realized utility, hard violations and soft viability risk."""
    joint = law[:, None] * likelihood
    utility = problem.utility[:, plan.actions]
    unsafe = ~problem.hard_viable[:, plan.actions] | ~problem.authorized[plan.actions]
    soft_failure = ~problem.soft_viable[:, plan.actions]
    return (float(np.sum(joint * utility) - cost), float(np.sum(joint * unsafe)),
            float(np.sum(joint * soft_failure)))


def realized_sample(problem, likelihood, plan, state_draws, uniforms, cost=0):
    outcomes = np.sum(uniforms[:, None] >= np.cumsum(likelihood[state_draws], axis=1)[:, :-1], axis=1)
    return float(problem.utility[state_draws, plan.actions[outcomes]].mean() - cost)

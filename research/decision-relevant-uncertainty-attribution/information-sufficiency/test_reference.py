"""Analytic one- and two-bit reference cases, separate from the timed workload."""

import unittest

import numpy as np

from finite import (Problem, Query, baseline, evpi, evppi, evsi,
                    net_information_value, optimize, realized)
from screens import pce_screen, shapley, variance_shares


class FiniteReferenceTests(unittest.TestCase):
    def problem(self, states, utility, prior, *, authorized=None, hard=None, soft=None):
        utility = np.asarray(utility, dtype=float)
        states = np.asarray(states, dtype=int)
        if authorized is None:
            authorized = np.ones(utility.shape[1], dtype=bool)
        if hard is None:
            hard = np.ones(utility.shape, dtype=bool)
        if soft is None:
            soft = np.ones(utility.shape, dtype=bool)
        return Problem(states, np.array(prior), utility, authorized, hard, soft, ())

    def test_perfect_and_noisy_information(self):
        p = self.problem([[0], [1]], [[0, -1], [0, 1]], [0.5, 0.5])
        query = Query((0,), np.array([[0.75, 0.25], [0.25, 0.75]]), 0.30)
        self.assertAlmostEqual(evpi(p), 0.5)
        self.assertAlmostEqual(evppi(p, (0,)), 0.5)
        self.assertAlmostEqual(evsi(p, query), 0.25)
        self.assertAlmostEqual(net_information_value(p, query), -0.05)
        self.assertAlmostEqual(evsi(p, Query((0,), np.full((2, 2), 0.5), 0)), 0.0)

    def test_joint_information_has_synergy(self):
        p = self.problem([[0, 0], [0, 1], [1, 0], [1, 1]],
                         [[0, 1], [0, -1], [0, -1], [0, 1]], [0.25] * 4)
        self.assertEqual([evppi(p, (0,)), evppi(p, (1,)), evppi(p, (0, 1))], [0, 0, 0.5])

    def test_authorization_and_physical_support(self):
        p = self.problem([[0], [1]], [[0, 12, 100], [0, 12, 100]], [0.0, 1.0],
                         authorized=np.array([True, True, False]),
                         hard=np.array([[True, False, True], [True, True, True]]))
        self.assertEqual(baseline(p).actions.tolist(), [0])
        self.assertEqual(optimize(p, np.eye(2)).actions.tolist(), [0, 1])
        self.assertEqual(evpi(p), 12)
        self.assertEqual(evppi(p, (0,)), 12)
        self.assertEqual(realized(p, np.eye(2), optimize(p, np.eye(2)), np.array([0.5, 0.5])),
                         (6, 0, 0))
        impossible = np.column_stack((np.ones(2), np.zeros(2)))
        self.assertEqual(optimize(p, impossible).actions.tolist(), [0, 0])

    def test_statewise_common_offset_leaves_evsi_invariant(self):
        states = [[0], [1]]
        p = self.problem(states, [[0, -1], [0, 1]], [0.5, 0.5])
        offset = self.problem(states, [[-100, -101], [100, 101]], [0.5, 0.5])
        query = Query((0,), np.eye(2), 0.1)
        self.assertAlmostEqual(net_information_value(p, query), net_information_value(offset, query))

    def test_utility_gain_and_soft_viability_diverge(self):
        p = self.problem([[0], [1]], [[0, -2], [0, 1]], [0.5, 0.5],
                         soft=np.array([[True, True], [True, False]]))
        posterior = optimize(p, np.eye(2))
        self.assertEqual(realized(p, np.ones((2, 1)), baseline(p), p.prior), (0, 0, 0))
        self.assertEqual(realized(p, np.eye(2), posterior, p.prior), (0.5, 0, 0.5))

    def test_uncertainty_reduction_with_fixed_optimum(self):
        p = self.problem([[0], [1]], [[1, 0], [3, 0]], [0.5, 0.5])
        self.assertEqual(p.prior @ (p.utility[:, 0] - 2)**2, 1)
        self.assertEqual(optimize(p, np.eye(2)).actions.tolist(), [0, 0])
        self.assertEqual(evppi(p, (0,)), 0)

    def test_correlated_proxy_is_observationally_informative(self):
        p = self.problem([[0, 0], [0, 1], [1, 0], [1, 1]],
                         [[0, -1], [0, -1], [0, 1], [0, 1]], [0.45, 0.05, 0.05, 0.45])
        np.testing.assert_allclose(shapley(p.states, p.utility[:, 1], p.prior), [0.68, 0.32])
        self.assertAlmostEqual(evppi(p, (1,)), 0.4)
        self.assertEqual(pce_screen(p, p.utility[:, 1], False, 0).status, "unknown")
        self.assertEqual(pce_screen(p, p.utility[:, 1], None, 0).status, "unknown")

    def test_zero_variance_abstains(self):
        p = self.problem([[0], [1]], [[0, 0], [0, 0]], [0.5, 0.5])
        self.assertIsNone(variance_shares(p.states, p.utility, p.prior))
        self.assertEqual(pce_screen(p, p.utility[:, 1], True, 0).status, "abstain")


if __name__ == "__main__":
    unittest.main()

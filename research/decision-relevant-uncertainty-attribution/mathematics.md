# Mathematical specification and guarantees

This note reconstructs the estimands from the tagged author code. The publisher supplement was inaccessible during this study. The theorem numbering below follows the Lean source and repository manifest.

## Quantities and their units

| Quantity | Operational definition for this study |
|---|---|
| Model uncertainty | A joint law for uncertain parameters or scores, with epistemic, aleatoric and training variability identified separately where the design permits. The PCA/KL eigenvalue spectrum measures score-space variance under a chosen scaling and candidate set. |
| Policy uncertainty | Variation in the conditional action distribution across model draws, seeds or both. Within-policy entropy measures a different object, randomness in an action sampled from one policy. |
| Decision-value uncertainty | Variation in the scalar value of a specified policy under an explicit evaluation utility, context and input law. Its variance has squared utility units. |
| Decision regret | Utility lost relative to an explicit feasible comparator, stated per state or averaged over a law. Comparator knowledge and available actions matter. |
| Operational viability | Chance or margin of remaining within a specified constraint set over a horizon, measured separately from expected utility. |
| Governance-relevant uncertainty | Uncertainty about evidence, constraints or outcomes that could affect a specified review, abstention or escalation decision under independently defined rules. This requires a decision context and evidence provenance. |

## Model to policy to value

Let Z have a specified joint law, with model scores r(Z) on a finite action set A. Use repeated policy training seeds S where training is stochastic. Write p(a | Z,S) for the conditional policy and g(a) for a fixed reference utility, with `V(Z,S) = Σ_a p(a | Z,S) g(a)`. In a state-dependent utility problem, write g(a,θ) and specify how θ, Z and S are coupled. If score models are derived from a posterior or a bootstrap ensemble, document what ensemble variability represents, what was held fixed and what is unidentified.

The classical covariance spectrum assigns relative variance λ_i/Σ_j λ_j to model directions. Disclose the denominator, since the author spectra normalize over the retained modes and separately report retained mass in some domains. A Gaussian KL representation yields independent standard normals on its positive-eigenvalue coordinates. PCA yields uncorrelated coordinates. Independence requires more, such as joint Gaussianity, and sample decorrelation does not validate a product law. An empirical arbitrary PCE can orthogonalize each marginal and still fail to orthogonalize their products under a dependent joint law.

For repeated seeds and independent crossed model/seed assignments, use `Var(Y) = Var_Z(E[Y|Z]) + E_Z Var(Y|Z)` per scalar output or with a declared multivariate aggregation. The second term can include model-by-seed effects. With one seed per model draw or information leakage between fits, the decomposition may be unidentified. A low coupling estimate or poor prediction against a constant or seed-only baseline calls for abstention and a reason.

## PCE, Sobol’ and Shapley

Fit a surrogate for each additive log ratio `log(p_a/p_ref)` for a policy, or directly for scalar value V. The author policy surrogate clips probabilities before the ratio and inverts with softmax. Record the reference action, clipping and any change to that reference. For positive probabilities the policy map is recovered by inversion. Coordinate-level variance and averaged Sobol’ summaries can depend on the chosen reference and weighting. Total variation operates directly on probabilities and is invariant to action relabelling.

With independent Z_i and orthonormal marginal polynomials, tensor products Ψ_α form an orthonormal family under the joint product law. For a finite approximation `f̂ = Σ_α c_α Ψ_α`, write `D = Σ_{α≠0} c_α²`. At D > 0:

- First-order Sobol’: sum c_α²/D for support exactly {i}.
- Total-order Sobol’: sum c_α²/D for supports containing i.
- Interaction share: 1 − Σ_i first-order. In general, Σ_i total-order − 1 counts each interaction of order k with weight k − 1.
- Near-zero output variance requires an absolute scale and a declared numerical floor. The normalized index at zero variance is undefined.

These are exact for the specified surrogate under the orthonormality assumptions. Estimation accuracy for the original mapping also depends on retained modes, basis choice, design and out-of-sample fidelity. Clipping, pooling, finite N and selection of degree or sparsity can affect apparent fidelity. Compare ALR and policy-space errors separately and evaluate actual conditional expected utility. A fitted scalar polynomial can violate its output bounds and extrapolate poorly even when its nominal MSE is small.

For dependent inputs use the observational variance game `c(B)=Var(E[Y|Z_B])`. The normalized Shapley effect is the mean marginal increment of c along all input permutations divided by Var(Y). For deterministic Y=f(Z), square integrability and positive variance give c(empty)=0, c(all)=Var(Y), and population effects sum to one. For residual outcome noise, define the explainer and normalization explicitly. The author estimator forces the full coalition to sample variance. This is natural for deterministic surrogate outputs but can allocate conditional residual noise if fed noisy labels directly. Conditional prediction can allocate variance to a proxy with no direct effect. It carries no causal intervention or purchase interpretation by itself. In finite data, kNN coalition estimates need uncertainty and conditioning checks, including out-of-sample and correlated reference cases.

## Fragility, shift invariance and information acquisition

Set `p̄=E[p]`. Barycentre fragility is `E[TV(p,p̄)]`, where `TV(p,q)=Σ_a |p_a−q_a|/2`. Pairwise fragility averages TV over independent member pairs. The generalized Jensen–Shannon spread is `H(p̄)−E[H(p)]`. These are policy-disagreement summaries. Context, feasible action sets and visitation weights govern cross-context comparisons even when the metric ranges coincide.

With a fixed positive β and reference logits, adding c(Z) uniformly across actions cancels in softmax by a common factor exp(c(Z)/β). It also preserves argmax, including ties, given fixed tie-breaking. A fixed evaluation vector g then gives the same V, fragility and benchmark regret under the same law and comparator. If the evaluation utility itself shifts, raw decision value shifts. If a common score level enters an absolute threshold, stopping rule, feasibility test, adaptive temperature or a variable-horizon discounted return, the rank-invariance proof alone does not imply policy invariance. A shift mode correlated with contrast modes can be observationally informative even if intervening on the shift alone leaves the policy fixed.

For fixed g with |g(a)| ≤ R, `|V(p)−V(q)| ≤ 2R TV(p,q)`. For probabilities, centring g sharpens the constant to max(g)−min(g). Averaging the bound against p̄ bounds mean absolute value deviation for that fixed g. Equal g across actions yields zero value variation at any fragility. When g changes with θ, add the contribution from variation in g or evaluate policies at the same θ. For fixed g as drawn here, regret against max_a g(a) is a separate scalar with the same variance as V, and a constant low-performing policy can have high regret and zero uncertainty.

For a risk-neutral normative decision with feasible options A and posterior P(θ), the value of experiment signal H is

```text
EVSI(H) = E_H[max_a E[u(a,θ)|H]] − max_a E[u(a,θ)].
```

EVPPI substitutes a perfectly observed subset of θ. EVPI uses the full θ. These assume feasible posterior reoptimization under the stated action and utility model. Compare net value after measurement cost and delay. Real constraints may also change the feasible set after information arrives. A first-order value Sobol’ index estimates dimensionless reduction in squared prediction error about a fixed target under exact observation and the correct law. It is not expected utility gained by changing actions. The author's residual-variance acquisition script zeros fitted terms outside each revealed coalition and scores held-out squared error. Under a product law this is orthogonal projection for the fitted function. It does not simulate signal likelihoods, reoptimization or costs, and it need not estimate conditioning under dependence.

## Lean source audit

| ID | Observed theorem and boundary |
|---|---|
| T1 | `pce_error_tendsto_zero` uses a supplied inverse-power upper bound on nonnegative errors, with integer exponent ≥1. It squeezes the error to zero. The approximation-rate premise is outside the proof. |
| T2 | `sobol_convergence_from_L2` assumes a common finite support, coefficient convergence on it and strictly positive limit variance. It proves a first-order ratio limit. It does not establish sparse recovery or estimating indices from dependent observations. |
| T3a/b | Strict positivity and normalization of real finite softmax on a nonempty set. |
| T4 | `uncertainty_propagation` is a scalar real inequality conditional on a supplied nonnegative Lipschitz constant and input bound. A trained policy or distribution shift need not satisfy those premises. |
| T5 | `softmax_lipschitz` proves the ℓ∞-to-ℓ¹ bound with constant 2. For reward units and fixed β, substitute the logit difference Δr/β. |
| T6 | `softmax_shift_invariant` factors out exp(c) from a finite softmax. It establishes exact common-logit invariance, independently reproduced algebraically and numerically here. |
| T7 | `value_diff_le_l1` uses absolute boundedness of one fixed reward vector and the triangle inequality. It does not bound policy regret against an optimal comparator or assess safety. |

The source contains no active `sorry` or local axiom declaration in the inspected proof files. `AxiomCheck.lean` prints dependencies for eight results and one auxiliary lemma. The authors report `propext`, `Classical.choice` and `Quot.sound`. We did not rerun the kernel or validate transitive axioms, because the listed Mathlib cache paths were denied and the toolchain was absent. The pinned Git tag and static inspection do not certify equivalence to Supplementary Table S1. The release also discusses recovery conditions such as restricted design geometry. An empirical coherence statistic is a diagnostic, and the eight reviewed declarations do not prove sparse fitting or model-selection accuracy.

## References for terminology

- Sobol’, *Global sensitivity indices for nonlinear mathematical models and their Monte Carlo estimates*. https://doi.org/10.1016/S0378-4754(00)00270-6
- Song, Nelson and Staum, *Shapley Effects for Global Sensitivity Analysis*. https://doi.org/10.1137/15M1048070
- Strong, Oakley and Brennan, *Estimating multiparameter partial expected value of perfect information from a probabilistic sensitivity analysis sample*. https://doi.org/10.1177/0272989X13505910
- Tagged source for the formal statements and estimators. https://github.com/supermanG/pce-uncertainty-attribution/tree/b7a410dc04d3e5d898198c70098c3f5534fa68d6

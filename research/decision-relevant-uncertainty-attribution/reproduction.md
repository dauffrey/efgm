# Published-method reproduction and comparative experiments

## Scope and evidence

The GitHub tag identifies itself as the paper implementation. This report compares local runs with tagged author results. Publisher-level verification and archive/capsule equivalence remain open. [Source qualification](provenance.md)

| Check | Local outcome and tagged comparison |
|---|---|
| GitHub capsule entry point | Three PCE tests passed, then six valid main-text PDFs were generated from committed JSONs. The tests cover marginal aPC Gram accuracy, sparse recovery with 60 observations and 126 candidate terms, and a nonlinear-dependence diagnostic. The last diagnostic prints a result without a numeric assertion. Figure generation is a cache replay. All six regenerated PDFs passed PDF signature and checksum checks. They were byte-stable across two local runs and differ bytewise from the checked-in PDFs. [Local figure checksums](capsule-figures.sha256) |
| Synthetic BO/OED reference | Test relMSE 0.03547, TV fragility 0.15477, first-order mean mode 4 dominant (0.40065). Retaining 3 versus 12 modes gave relMSE 0.14291 versus 0.00566. Maximum absolute numeric delta against tagged JSON 7.55e−14. |
| Synthetic RLHF reference | Strong and weak coupling produced TV fragility 0.44554 and 0.10791 and relMSE 0.21348 and 0.06109, respectively. Reducing β from 2 to 0.1 increased fragility from 0.18797 to 0.59172. Maximum absolute numeric delta 1.61e−15. The strong fixture samples Student-t weights with 2 degrees of freedom, so population variance is infinite. Its variance fractions describe a finite ensemble, and finite-moment asymptotic guarantees require separate assumptions. |
| Figure 4 Real BO/OED, five seeds | Mean loss 0.384 versus tagged 0.377, seed SD approximately 0.048 versus 0.050, and TV ≈0.410. Loss across retained dimensions 3, 5, 8, 12 was 0.721, 0.571, 0.384, 0.143. Max absolute delta over numeric leaves 0.0332 at one seed's relMSE. The direction of the dimension sweep reproduced. These are seed SDs, and relMSE normalizes by the variance of the flattened held-out probability array, which includes between-action variation. |
| Figure 3 Measured-yield closed loop, documented default | With 25 proxies and 150 epochs, TV ranked additive (0.125) > aryl halide (0.080) > catalyst (0.053) > base (0.013), the cached fragility ordering. The yield-uncertainty ordering differed. Tagged cache records 200 epochs. At the documented default, mean total TV reductions for additive, base and random acquisition were ≈0.002, 0.005 and 0.005 (each SD ≈0.010, four repeats). The tagged cache itself records ≈0.012, 0.013 and 0.012. Neither set establishes superiority of additive-targeted acquisition. |
| Figure 3 Measured-yield closed loop, cache-matched configuration | With 200 epochs, the fragility and reward-uncertainty orderings both matched the tagged cache. The maximum numeric delta was 6.7e-06 across all compared fields. Additive, base and random acquisition reduced total TV by 0.012, 0.013 and 0.012, respectively, with standard deviations ≈0.008–0.009. |
| Figure 6 BH scalar value spectrum | Mode 1 carried 0.232 of retained model variance and 0.722 first-order value sensitivity. Maximum numeric delta versus cache 2.15e−6. The reported scalar relative MSE ≈0.227 is in-sample in `scalar_sobol`, despite its “LOO-style split” docstring. |
| Figure 6 BO scalar value spectrum | Mode 1 carried 0.286 retained model variance but only 0.118 value sensitivity. Locally modes 4 and 5 were nearly tied and reversed the cached ordering. Maximum numeric delta 0.00677. The reported value fit error ≈0.220 is in-sample. |
| Figure 6 BH residual-value prediction | After revealing one mode, held-out relMSE was 0.500 for value ranking and variance ranking, versus 1.104 for the one seeded random order. Residual-curve means were 0.483, 0.484 and 0.727, respectively. Maximum numeric delta 2.11e−6. This supports a contrast with this random draw while showing negligible separation between the informed orderings. |
| Author Shapley estimator on linear Gaussian target | Closed-form effects [0.569, 0.361, 0.070]. Mean replicate max absolute error at N = 50, 200, 1000, 5000 was 0.046, 0.052, 0.021, 0.010, respectively, using the author's five replicates per size. This is a small conditional-prediction test. The tagged manifest discloses that the original BH Shapley cache-producing driver is missing. |
| Real preference model uniform-offset statistics and RLHF acquisition | The tagged cache reports offset share 0.8785, PC1 alignment with the all-ones vector 0.9982 and PC1 variance share 0.8811, averaged across 48 prompts and three seeds. These values were read from the tagged cache. The GPU/dataset-dependent training and candidate-generation run was not repeated. Tagged RLHF scalar value mode 1 had first-order 0.0817, compared with 0.9339 retained model variance share, so “near zero” describes an empirical attenuation distinct from exact T6 invariance. |
| Author Sachs and molecular-design negative controls | Their reported seed-dominated abstentions are described in the tagged manifest. They require training assets or fresh ensembles beyond the selected runs. The independent crossed seed control below tests the abstention logic; it does not recreate those datasets or fits. |

[Author rerun numbers and numeric comparison fields](author-reruns.json). The comparisons report absolute differences and nonnumeric discrepancies, rather than silently casting approximate results as identical.

## Independent synthetic tests

All outcomes below are analytic controls or unblinded seeded development experiments. They do not estimate real prevalence, accuracy or calibration for EFGM. The exact seeds and experiment generator are versioned. For continuous fixtures, use 1,000 standard-normal training points and 10,000 independent test points; shift the test contrast to a normal with mean 2 and SD 2 using the same base draws. Reusing test draws pairs the nominal/shifted comparison, with no refit. Finite decision-theory controls enumerate all states.

- **Reward-shift invariance and model-variance ranking reversal.** Two model logits are `20X + Z/2` and `20X − Z/2`, with standard independent normals. A fixed evaluation utility [1, 0] makes V the first policy probability, sigmoid(Z). The common mode X carries 1600/1601 = 99.9375% of raw score variance, while its exact V first-order index is 0. Adding uniform shifts through ±1000 changed no argmax and at most 3.67e−14 in any probability. Retaining only population PCA mode 1 gave relative MSE ≈1.000, equivalent to a constant predictor. The full nominal policy had mean TV 0.174 and value variance 0.0429. This is an independent reproduction of T6's mechanism.
- **Surrogate qualification and distribution shift.** Direct Hermite value fits at degrees 1, 3, 5 gave nominal relMSE 0.01577, 0.00070, 0.000051 and shifted relMSE 1.081, 3.343, 25.864. The degree-5 fit put 23.09% of shifted values outside [0,1]. The direct degree-1 fit put 43.35% outside its range under shift. Its policy log-ratio counterpart, trained with the same data, achieved numerical-zero error in both regimes because the true log-ratio is linear. This is a fixture-specific mechanism, with no general out-of-distribution claim. Shifted residuals use the shifted target variance as denominator while nominal Sobol' values use the nominal input law.
- **Dependence and attribution semantics.** With (X,W) jointly Gaussian at correlation 0.8 and Y=X, the conditional explained shares are 1 and 0.64. Observational Shapley effects are [0.68, 0.32], although W has no direct functional effect. A 100,000-row simulation gave 0.6377 for W's conditional share. Product-law coefficients would return [1,0], an invalid dependent-input allocation. The true population conditional scores sum to 1.64 because the variables share predictive information.
- **Training noise and degenerate output.** With a crossed two-state reward and two-state seed, policy depends on seed alone. It exhibits TV 0.3808, zero variance explained by reward and reward-only relMSE 1. The result calls for withholding reward attribution even though fragility is substantial. A constant value has zero variance and no normalized Sobol’ result.
- **Information acquisition counterexample.** Two equally likely independent signs X,Z give utilities A=10X, B=10X+Z. For fixed action A, first-order value Sobol’ is [1,0]. Perfectly observing X gives utility gain 0 and observing Z gives gain 0.5 under optimal redecision. A signal revealing the sign of Z with 75% accuracy gives EVSI 0.25, so cost 0.30 makes its net value negative. The squared-error problem and the action-selection problem strictly reverse the feature ranking. An exploratory policy driven only by X in the separate payoff [0,Z] fixture has expected regret 0.5 against the fully informed feasible oracle.
- **Interaction and viability counterexamples.** With alternative payoffs [0,XZ], the first-order indices of XZ are [0,0], total-orders [1,1] and Shapley effects [0.5,0.5]. Each single observation has zero EVPPI, and observing both has EVPI 0.5. With a viability boundary at zero, an outcome always equal to zero and a symmetric ±1 outcome both have expected utility zero, yet their probabilities below the boundary are 0 and 0.5. Neither mean utility nor one-dimensional model variance can substitute for a declared viability constraint.

[Independent machine-readable results](controls-results.json)

## Reproduction commands

Shell commands below are for the isolated Linux x86_64 research environment. Review the pinned third-party files before invoking them. Perform package installation with network access first, then run in a fresh minimal environment without service credentials. The author checkout is disposable because the figure generator rewrites its figures. These commands use the bundled data and CPU.

```bash
research_dir=/workspace/efgm/research/decision-relevant-uncertainty-attribution
scratch=$(mktemp -d /tmp/efgm-uncertainty.XXXXXX)
git clone --branch v1.0.0 --single-branch \
  https://github.com/supermanG/pce-uncertainty-attribution.git "$scratch/author"
cd "$scratch/author"
test "$(git rev-parse HEAD)" = b7a410dc04d3e5d898198c70098c3f5534fa68d6 || exit 1
python3.12 -m venv "$scratch/venv"
"$scratch/venv/bin/python" -m pip install --only-binary=:all: \
  -r "$research_dir/reproduction-requirements.txt"
"$scratch/venv/bin/python" -m pip check
mkdir -p "$scratch/home"
env -i HOME="$scratch/home" PATH="$scratch/venv/bin:/usr/bin:/bin" \
  MPLCONFIGDIR="$scratch/home/mpl" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  MKL_NUM_THREADS=1 PYTHONNOUSERSITE=1 bash -ec '
  bash run
  python decision_studies/bayesian_optimization/bo_oed_demo.py --out ../recomputed/bo
  python decision_studies/rlhf/rlhf_demo.py --out ../recomputed/rlhf
  python decision_studies/buchwald_hartwig/shapley_effects.py
  python decision_studies/bayesian_optimization/bo_oed_real_v2.py --out ../recomputed/bo-real
  python decision_studies/buchwald_hartwig/bh_closed_loop.py --out ../recomputed/bh
  python decision_studies/buchwald_hartwig/bh_closed_loop.py --epochs 200 --out ../recomputed/bh-cache-config
  python decision_studies/value_of_information/value_of_information.py --domains bo --out ../recomputed/voi-bo
  python decision_studies/value_of_information/value_of_information.py --domains bh --out ../recomputed/voi-bh
  python decision_studies/value_of_information/voi_acquisition.py --domains bh --out ../recomputed/voi-acquisition-bh
'
cd "$research_dir"
OPENBLAS_NUM_THREADS=1 "$scratch/venv/bin/python" controls.py > "$scratch/controls.json"
cmp controls-results.json "$scratch/controls.json"
sha256sum -c checksums.sha256
```

A fresh environment installed all recorded versions with the listed one-command recipe, passed dependency checks and reproduced the local synthetic JSON byte-for-byte. With other platforms/BLAS versions, compare finite numeric tolerances alongside exact controls. A full EFGM test suite on the research workspace passed 194 tests. The branch adds research files only.

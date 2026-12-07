# Independent EFGM mathematical verification

**Verdict: mathematical foundation strengthened.** The kernel accepts scoped statements about the v2 score and about explicit evidence, resource and transition models. The strongest negative result is that neither provenance completeness nor unlimited repeated observation can resolve observationally identical worlds with opposite truth. The study also verifies a scale-dependent failure of singleton-only information acquisition and an inductive invariant for a protected sequential gate. Canonical EFGM remains an experimental assessment framework.

- [Protocol and frozen source](research-protocol.md)
- [Canonical mathematics](canonical-mathematics.md) and [formalization map](formalization-map.md)
- [Machine-readable theorem register](theorem-register.json), [assumptions](assumptions-register.md), and [counterexamples](counterexample-register.md)
- [Verification results](verification-results.md) and [axiom output](axiom-audit.txt)
- [Complexity](computational-complexity.md), [independent review](independent-review.md), [limitations](scientific-limitations.md), and [breakthrough assessment](breakthrough-assessment.md)

## Reproduce

Use Lean/Lake 4.30.0-rc1 via a toolchain manager or the pinned official release. Mathlib and all transitive revisions are fixed in `lean/lake-manifest.json`. Run from this directory, using a Lean toolchain on PATH:

```sh
cd lean
MATHLIB_NO_CACHE_ON_UPDATE=1 sh verify.sh
```

A fresh build fetches pinned source dependencies through GitHub and compiles the required modules. Keep the manifest. `verify.sh` checks for proof escapes, builds the Lean library and runs a separate axiom audit. For the Python comparison, use an environment with editable EFGM installed and run `python research/formal-verification/check_finite.py` from the repository root. Run the frozen regression suite with `python -m pytest -q`.

The [formalization map](formalization-map.md) distinguishes canonical terms, derived results, research models and open obligations. The upstream author Lean proof remains a separate blocked audit.

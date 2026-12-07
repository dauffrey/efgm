"""Reproduce finite arithmetic witnesses in the executable baseline."""

import itertools
import json
from fractions import Fraction
from pathlib import Path

from efgm.schemas_v2 import EFGMDecisionInput
from efgm.scoring_v2 import classify_decision, load_scoring_config, score_decision_efgm


ROOT = Path(__file__).resolve().parents[2]


def expected_label(d, g, eo):
    rules = (
        (g < 40, "Weakly grounded - verification required"),
        (d >= 80 and g >= 70 and eo <= 20, "Coherent and grounded"),
        (d >= 70 and g < 70, "Coherent but weakly grounded"),
        (d >= 60, "Stable with watch items"),
        (d >= 40, "Degraded but usable"),
        (d >= 20, "High entropy"),
    )
    return next((text for condition, text in rules if condition), "Misaligned")


def main():
    config = load_scoring_config()
    grid = sorted(set(range(0, 101, 10)) | {19, 21, 39, 41, 59, 61, 69, 71, 79, 81})
    cases = 0
    for d, g, eo in itertools.product(grid, repeat=3):
        assert classify_decision(d / 100, g / 100, eo / 100, config["classification"]) == expected_label(d, g, eo)
        cases += 1

    raw = json.loads((ROOT / "examples/decision_integrity_demo/input.json").read_text())

    def set_all(fields, value):
        for observation in fields.values():
            observation.update(value=value)

    for family, value in [
        ("flow_quality", .9), ("grounding", .9), ("input_entropy", .225),
        ("output_entropy", .1), ("behavioral_entropy", 0), ("operational_entropy", 0),
    ]:
        set_all(raw[family], value)
    raw["input_entropy"]["hidden_information_load"]["value"] = .1
    for key in ("T", "C", "uncertainty_calibration"):
        raw[key]["value"] = .9
    data = EFGMDecisionInput.model_validate(raw)
    score = score_decision_efgm(data, require_provenance=True)
    assert (score.CRC, score.DQ) == (.5, round(float(Fraction(9, 11)), 4))
    raw["grounding"]["evidence_validity"]["value"] = 0
    for key, obs in raw["grounding"].items():
        if key != "evidence_validity":
            obs["value"] = 1
    counterexample = score_decision_efgm(EFGMDecisionInput.model_validate(raw), require_provenance=True)
    assert counterexample.G == .75
    assert counterexample.classification in (
        "Stable with watch items", "Coherent and grounded"
    )
    print(json.dumps({
        "classifier_grid_cases": cases,
        "strict_nontrivial_witness": {"DQ": score.DQ, "CRC": score.CRC, "classification": score.classification},
        "strict_zero_evidence_validity": {"grounding": counterexample.G, "DQ": counterexample.DQ,
                                           "classification": counterexample.classification},
    }, indent=2))


if __name__ == "__main__":
    main()

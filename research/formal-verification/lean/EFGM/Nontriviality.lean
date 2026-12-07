import EFGM.Governance
namespace EFGM

theorem usefulAuthorizedAct :
    ∃ s t : State, ∃ cost : Nat,
      compliant s ∧ Run s [cost] t ∧ compliant t ∧ s.spent < t.spent := by
  refine ⟨⟨0, 2⟩, ⟨1, 2⟩, 1, by decide +kernel, ?_, by decide +kernel, by decide +kernel⟩
  exact Run.cons ⟨0, 2⟩ ⟨1, 2⟩ 1 [] (by decide +kernel) (Run.nil ⟨1, 2⟩)

-- Independent synthetic service valuation, in integral payoff units.
def serviceNet (completed : Bool) (cost : Int) : Int :=
  (if completed then 3 else 0) - cost

theorem nontrivialUtilityWitness :
    allowed ⟨0, 2⟩ 1 ∧ compliant (step ⟨0, 2⟩ 1) ∧
    serviceNet true 1 > serviceNet false 0 := by decide +kernel

end EFGM

import EFGM.Governance
namespace EFGM

def included (old new : Nat → Prop) : Prop := ∀ a, old a → new a

theorem expansionPreservesWithGate (proposal : Nat → Prop) (s : State) (cost : Nat)
    (ok : compliant s) (_proposed : proposal cost) (gate : allowed s cost) :
    compliant (step s cost) := stepPreserves s cost ok gate

theorem unfilteredExpansionFails :
    included (fun a => a = 0) (fun a => a ≤ 2) ∧
    compliant ⟨0, 1⟩ ∧ 2 ≤ (2 : Nat) ∧ ¬ compliant (step ⟨0, 1⟩ 2) := by
  refine ⟨?_, by decide +kernel⟩
  intro a h
  omega

end EFGM

import EFGM.Consistency
import EFGM.InformationValue
import EFGM.Evidence
namespace EFGM

def compensatedWitness : Factors :=
  ⟨3/4, 3/4, 3/4, 3/4, 3/4, 0, 0, 0, 0, 0⟩

-- Zero evidence validity with other canonical grounding dimensions at one.
theorem compensatedEvidenceFailure :
    weighted false [(1/4, .observed 1), (1/4, .observed 0),
      (1/5, .observed 1), (1/5, .observed 1), (1/10, .observed 1)] = some (3/4) ∧
    normalized compensatedWitness ∧ rootSpec compensatedWitness (3/4) ∧
    classify (dq compensatedWitness (3/4)) compensatedWitness.g compensatedWitness.eo = .stable := by
  decide +kernel

def maximalWitness : Factors := ⟨1, 1, 1, 1, 1, 0, 0, 0, 0, 0⟩

theorem maximalDQWithZeroOutcome :
    normalized maximalWitness ∧ rootSpec maximalWitness 1 ∧
    dq maximalWitness 1 = 1 ∧ outcomeDivergence maximalWitness 1 0 = -1 := by
  decide +kernel

end EFGM

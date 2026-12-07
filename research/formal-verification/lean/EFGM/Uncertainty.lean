import EFGM.Definitions
namespace EFGM

def posterior (prior likelihoodTrue likelihoodFalse : Rat) : Rat :=
  (prior * likelihoodTrue) / (prior * likelihoodTrue + (1-prior) * likelihoodFalse)

theorem duplicateEvidenceInflates :
    posterior (1/2) (3/4) (1/4) = 3/4 ∧
    posterior (3/4) (3/4) (1/4) = 9/10 ∧
    (3/4 : Rat) < 9/10 := by decide +kernel

end EFGM

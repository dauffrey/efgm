import EFGM.Definitions
namespace EFGM

def evsi (post prior : Rat) : Rat := post - prior
def netValue (post prior cost : Rat) : Rat := evsi post prior - cost

-- Four equiprobable states. Action B pays ±scale according to sign parity;
-- action A pays zero. Observing either bit leaves the two conditional means zero.
def payoff (scale : Rat) (x y : Bool) : Rat := if x = y then scale else -scale

def xorPrior (scale : Rat) : Rat :=
  max 0 ((payoff scale false false + payoff scale false true +
          payoff scale true false + payoff scale true true) / 4)

def rowValue (scale : Rat) : Rat :=
  (max 0 ((payoff scale false false + payoff scale false true) / 2) +
   max 0 ((payoff scale true false + payoff scale true true) / 2)) / 2

def columnValue (scale : Rat) : Rat :=
  (max 0 ((payoff scale false false + payoff scale true false) / 2) +
   max 0 ((payoff scale false true + payoff scale true true) / 2)) / 2

def jointValue (scale : Rat) : Rat :=
  (max 0 (payoff scale false false) + max 0 (payoff scale false true) +
   max 0 (payoff scale true false) + max 0 (payoff scale true true)) / 4

theorem interactionGap :
    evsi (rowValue 20) (xorPrior 20) = 0 ∧
    evsi (columnValue 20) (xorPrior 20) = 0 ∧
    netValue (jointValue 20) (xorPrior 20) 1 = 9 := by decide +kernel

-- Four times expected utility avoids fractions in this parametric model.
def singletonOnlyNet (scale : Int) : Int :=
  max 0 (max 0 (scale + -scale) + max 0 (-scale + scale) - 4)

def jointNet (scale : Int) : Int :=
  max 0 scale + max 0 (-scale) + max 0 (-scale) + max 0 scale - 4

theorem noUniformSingletonRegretBound :
    ∀ bound : Int, ∃ scale : Int, 0 ≤ scale ∧ bound < jointNet scale - singletonOnlyNet scale := by
  intro bound
  refine ⟨max bound 0 + 3, ?_, ?_⟩
  · omega
  · unfold jointNet singletonOnlyNet
    omega

end EFGM

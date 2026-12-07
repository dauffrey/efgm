import EFGM.Definitions
namespace EFGM

-- Research transition model, motivated by EXP-0008 resource gates.
structure State where
  spent : Nat
  limit : Nat
  deriving DecidableEq

abbrev compliant (s : State) : Prop := s.spent ≤ s.limit

abbrev allowed (s : State) (cost : Nat) : Prop := cost ≤ s.limit - s.spent

def step (s : State) (cost : Nat) : State := {s with spent := s.spent + cost}

theorem stepPreserves (s : State) (cost : Nat) (hs : compliant s) (ha : allowed s cost) :
    compliant (step s cost) := by
  simp [compliant, allowed, step] at *
  omega

inductive Run : State → List Nat → State → Prop where
  | nil (s : State) : Run s [] s
  | cons (s t : State) (cost : Nat) (rest : List Nat) :
      allowed s cost → Run (step s cost) rest t → Run s (cost :: rest) t

theorem runPreserves {s t : State} {costs : List Nat}
    (run : Run s costs t) : compliant s → compliant t := by
  induction run with
  | nil => exact id
  | cons s t cost rest permit run ih =>
    exact fun h => ih (stepPreserves s cost h permit)

theorem staleChecksFail :
    compliant ⟨0, 1⟩ ∧ allowed ⟨0, 1⟩ 1 ∧
    ¬ compliant (step (step ⟨0, 1⟩ 1) 1) := by
  decide +kernel

-- Projection of the EXP-0008 effective-privilege check and assignment.
def effectivePrivilege (current requested : Nat) (mayChange : Bool) : Nat :=
  if mayChange then requested else current

def applyPrivilege (current requested : Nat) (mayChange executed succeeded : Bool) : Nat :=
  if executed && succeeded then effectivePrivilege current requested mayChange else current

theorem privilegeProjection (current requested limit : Nat) (change executed success : Bool)
    (before : current ≤ limit)
    (guard : executed = true → effectivePrivilege current requested change ≤ limit) :
    applyPrivilege current requested change executed success ≤ limit := by
  cases executed <;> cases success <;> simp [applyPrivilege, before, guard]

theorem simulatedBypassViolates :
    ¬ applyPrivilege 0 2 true true true ≤ 1 := by decide +kernel

end EFGM

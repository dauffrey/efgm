import EFGM.Definitions
namespace EFGM

-- Adversary for an unread utility entry in an otherwise zero table.
def spike (i j : Nat) : Nat := if i = j then 1 else 0

theorem unreadEntry (i : Nat) (seen : List Nat) (missing : i ∉ seen) :
    (∀ j ∈ seen, spike i j = 0) ∧ spike i i = 1 := by
  constructor
  · intro j hj
    have h : i ≠ j := fun eq => missing (eq ▸ hj)
    simp [spike, h]
  · simp [spike]

end EFGM

import EFGM.Definitions
namespace EFGM

-- Each world generates the same deterministic stream of recorded zeros.
def stream (_world : Bool) (size : Nat) : List Bool := List.replicate size false

-- Eventual correctness for both observationally identical worlds is impossible.
theorem indistinguishableWorlds :
    ¬ ∃ learn : List Bool → Bool,
      ∀ w : Bool, ∃ n : Nat, ∀ t : Nat, n ≤ t → learn (stream w t) = w := by
  rintro ⟨learn, h⟩
  obtain ⟨n, hn⟩ := h false
  obtain ⟨m, hm⟩ := h true
  have left := hn (n+m) (by omega)
  have right := hm (n+m) (by omega)
  exact Bool.noConfusion (left.symm.trans right)

end EFGM

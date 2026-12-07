import EFGM.Definitions
namespace EFGM

-- Integer units provide exact, order-preserving scaled utilities.
theorem approximationBound {A : Type} (utility surrogate : A → Int)
    (chosen optimum : A) (error : Int)
    (low : utility optimum - error ≤ surrogate optimum)
    (high : surrogate chosen ≤ utility chosen + error)
    (best : surrogate optimum ≤ surrogate chosen) :
    utility optimum - utility chosen ≤ 2 * error := by omega

theorem boundIsSharp :
    ∃ truthChosen truthOpt proxyChosen proxyOpt : Int,
      truthOpt - 1 ≤ proxyOpt ∧ proxyChosen ≤ truthChosen + 1 ∧
      proxyOpt ≤ proxyChosen ∧ truthOpt - truthChosen = 2 := by
  exact ⟨0, 2, 1, 1, by decide +kernel⟩

end EFGM

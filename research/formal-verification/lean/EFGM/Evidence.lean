import EFGM.Definitions
namespace EFGM

def completeFields : Metadata := ⟨true, true, true, true, true⟩

-- Two external truth values with identical structural inputs.
theorem metadataCannotIdentifyTruth :
    ¬ ∃ judge : Metadata → Bool,
      ∀ truth : Bool, judge completeFields = truth := by
  rintro ⟨judge, sound⟩
  exact Bool.noConfusion ((sound false).symm.trans (sound true))

theorem metadataInsufficiency :
    ∃ metadata : Metadata, ∃ truth : Bool,
      strictFields metadata = true ∧ truth = false := by
  exact ⟨completeFields, false, rfl, rfl⟩

theorem truthWithoutMetadata :
    ∃ metadata : Metadata, ∃ truth : Bool,
      strictFields metadata = false ∧ truth = true := by
  exact ⟨⟨false, false, false, false, false⟩, true, rfl, rfl⟩

-- A fixed evidence observation supports a truth value across compatible worlds
-- exactly when those worlds agree with the actual world's value.
theorem identifiableConclusion {World Evidence : Type}
    (observe : World → Evidence) (truth : World → Bool) (actual : World) :
    (∃ claim : Bool, ∀ w, observe w = observe actual → truth w = claim) ↔
    (∀ w, observe w = observe actual → truth w = truth actual) := by
  constructor
  · rintro ⟨claim, valid⟩ w same
    exact (valid w same).trans (valid actual rfl).symm
  · intro agree
    exact ⟨truth actual, agree⟩

end EFGM

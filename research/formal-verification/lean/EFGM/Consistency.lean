import EFGM.Definitions
namespace EFGM

def witness : Factors :=
  ⟨9/10, 9/10, 9/10, 9/10, 9/10, 1/5, 1/10, 0, 0, 1/10⟩

theorem nontrivialScore :
    normalized witness ∧ rootSpec witness (9/10) ∧
    crc witness = 1/2 ∧ dq witness (9/10) = 9/11 ∧
    outcomeConfidence witness (9/10) = 81/110 ∧
    classify (dq witness (9/10)) witness.g witness.eo = .coherent := by
  decide +kernel

theorem missingRules :
    weighted true [(1, .unknown)] = none ∧
    weighted false [(1, .notApplicable)] = none ∧
    weighted true [(1, .notApplicable)] = some 0 ∧
    weighted false [(3, .notApplicable), (1, .observed (1/2))] = some (1/2) ∧
    weighted false [(0, .observed 1), (1, .notApplicable)] = none := by
  decide +kernel

theorem criticalOverrides (d g eo : Rat) (h : g < 40/100) :
    classify d g eo = .critical := by
  simp [classify, h]

theorem caseCRC : crc { witness with ei := 0, eo := 1 } = -100 := by decide +kernel

def witnessPacket : V2Packet :=
  ⟨.observed (9/10), .observed (9/10), .observed (9/10), .observed (1/10),
    List.replicate 4 (.observed (9/40)), List.replicate 5 (.observed (1/10)),
    List.replicate 4 (.observed (9/10)), List.replicate 5 (.observed (9/10)),
    List.replicate 5 (.observed 0), List.replicate 5 (.observed 0)⟩

theorem assembledWitness : assemble witnessPacket = some witness := by decide +kernel

end EFGM

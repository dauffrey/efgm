import Mathlib.Data.Nat.Notation
import Init.Data.Rat
import Lean.Elab.Tactic

namespace EFGM

inductive Observation where
  | observed (value : Rat)
  | inferred (value : Rat)
  | unknown
  | notApplicable
  deriving DecidableEq, Repr

def scalar : Observation → Option Rat
  | .observed x | .inferred x => some x
  | _ => none

def weightedAux : List (Rat × Observation) → Option (Rat × Rat)
  | [] => some (0, 0)
  | (w, o) :: rest => do
    let (total, mass) ← weightedAux rest
    match o with
    | .unknown => none
    | .notApplicable => some (total, mass)
    | .observed x | .inferred x => some (total + w*x, mass + w)

def weighted (allowAllNA : Bool) (xs : List (Rat × Observation)) : Option Rat := do
  let (total, mass) ← weightedAux xs
  if mass > 0 then some (total / mass)
  else if allowAllNA && xs.all (fun item => item.2 == .notApplicable) then some 0
  else none

structure Factors where
  t : Rat
  c : Rat
  fq : Rat
  g : Rat
  u : Rat
  ei : Rat
  eo : Rat
  be : Rat
  oe : Rat
  h : Rat
  deriving Repr, DecidableEq

def unit (x : Rat) : Prop := 0 ≤ x ∧ x ≤ 1
instance (x : Rat) : Decidable (unit x) := inferInstanceAs (Decidable (0 ≤ x ∧ x ≤ 1))

abbrev normalized (f : Factors) : Prop :=
  unit f.t ∧ unit f.c ∧ unit f.fq ∧ unit f.g ∧ unit f.u ∧
  unit f.ei ∧ unit f.eo ∧ unit f.be ∧ unit f.oe ∧ unit f.h

abbrev rootSpec (f : Factors) (q : Rat) : Prop :=
  0 ≤ q ∧ q*q*q*q*q = f.t*f.c*f.fq*f.g*f.u

def crc (f : Factors) : Rat := (f.ei - f.eo) / max f.ei (1/100)
def dq (f : Factors) (q : Rat) : Rat := q / (1 + f.eo + f.be + f.oe)
def outcomeConfidence (f : Factors) (q : Rat) : Rat := dq f q * (1 - f.h)
def outcomeDivergence (f : Factors) (q oq : Rat) : Rat := oq - dq f q

inductive Label where
  | critical | coherent | weak | stable | degraded | highEntropy | misaligned
  deriving DecidableEq, Repr

def classify (d g eo : Rat) : Label :=
  if g < 40/100 then .critical
  else if d ≥ 80/100 ∧ g ≥ 70/100 ∧ eo ≤ 20/100 then .coherent
  else if d ≥ 70/100 ∧ g < 70/100 then .weak
  else if d ≥ 60/100 then .stable
  else if d ≥ 40/100 then .degraded
  else if d ≥ 20/100 then .highEntropy
  else .misaligned

structure Metadata where
  rationale : Bool
  reference : Bool
  scorerId : Bool
  scorerType : Bool
  positiveConfidence : Bool

def strictFields (metadata : Metadata) : Bool :=
  metadata.rationale && metadata.reference && metadata.scorerId &&
    metadata.scorerType && metadata.positiveConfidence

-- Metric orders follow the versioned v2 config. The hidden-information field
-- is shared by the input-entropy aggregate and outcome confidence.
structure V2Packet where
  t : Observation
  c : Observation
  u : Observation
  hidden : Observation
  input : List Observation
  output : List Observation
  flow : List Observation
  grounding : List Observation
  behavioral : List Observation
  operational : List Observation

def fixedFamily (allowAllNA : Bool) (weights : List Rat) (values : List Observation) :
    Option Rat :=
  if weights.length = values.length then weighted allowAllNA (weights.zip values) else none

def assemble (p : V2Packet) : Option Factors := do
  let t ← scalar p.t
  let c ← scalar p.c
  let u ← scalar p.u
  let h ← scalar p.hidden
  let ei ← fixedFamily false [1/5, 1/5, 1/5, 1/5, 1/5] (p.input ++ [p.hidden])
  let eo ← fixedFamily false [1/4, 1/4, 1/5, 3/20, 3/20] p.output
  let fq ← fixedFamily false [3/10, 1/4, 1/4, 1/5] p.flow
  let g ← fixedFamily false [1/4, 1/4, 1/5, 1/5, 1/10] p.grounding
  let be ← fixedFamily true [1/4, 1/5, 1/5, 1/5, 3/20] p.behavioral
  let oe ← fixedFamily true [1/4, 1/5, 1/4, 3/20, 3/20] p.operational
  pure ⟨t, c, fq, g, u, ei, eo, be, oe, h⟩

end EFGM

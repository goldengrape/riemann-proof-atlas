(* Riemann Proof Atlas: grh-extension *)

Module[{qBase = 18480, qs = {1, 4, 7, 13, 25}},
 Table[
  If[!IntegerQ[q] || q < 1, "Use positive integers.",
   Module[{qLift = LCM[qBase, q]},
    {q, qLift, EulerPhi[qLift], FactorInteger[qLift]}
   ]
  ],
  {q, qs}
 ]
]

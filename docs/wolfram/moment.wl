(* Riemann Proof Atlas: moment *)

Module[{t = DiagonalMatrix[{2, 1, 0}], bound},
 If[Tr[t.t] == 0, "Requires a nonzero positive semidefinite matrix.",
  bound = Tr[t]^2/Tr[t.t];
  {bound, Ceiling[bound], MatrixRank[t]}
 ]
]

(* Riemann Proof Atlas: number-fields *)

Module[{a = 2, b = 1, d = -1, ps = {2, 3, 5, 7, 11, 13}, normK, splitType},
 If[!IntegerQ[d] || d == 0 || d == 1 || SquareFreeQ[d] === False,
  "Choose a squarefree integer d != 0, 1.",
  normK = a^2 - d b^2;
  splitType[p_] := If[p == 2,
   If[Mod[d, 4] == 1, Mod[(d - 1)/4, 2] /. {0 -> 1, _ -> -1}, 0],
   JacobiSymbol[d, p]];
  {normK, Table[{p, splitType[p]}, {p, ps}]}
 ]
]

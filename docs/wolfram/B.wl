(* Riemann Proof Atlas: B *)

Module[{v = {1, 1, 0, 0}, orbit},
 orbit = Table[RotateRight[v, k], {k, 0, 3}];
 Table[MatrixRank[Take[orbit, k]], {k, 1, 4}]
]

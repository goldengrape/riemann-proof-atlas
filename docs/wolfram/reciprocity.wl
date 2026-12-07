(* Riemann Proof Atlas: reciprocity *)

Module[{p = 3, q = 7, squares},
 squares[r_] := Union[Table[Mod[k^2, r], {k, 1, r - 1}]];
 {squares[q], squares[p], KroneckerSymbol[p, q], KroneckerSymbol[q, p], (-1)^((p - 1) (q - 1)/4)}
]

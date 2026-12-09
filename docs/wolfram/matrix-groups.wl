(* Riemann Proof Atlas: matrix-groups *)

Module[{j = DiagonalMatrix[{1, -1}], a = {{5/3, 4/3}, {4/3, 5/3}}},
 Transpose[a].j.a]

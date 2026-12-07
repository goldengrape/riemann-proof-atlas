(* Riemann Proof Atlas: euler *)

Module[{exponent = 2, primeCounts = {1, 2, 4, 8}, finite},
 finite[count_] := Times @@ Table[1/(1 - Prime[k]^(-exponent)), {k, 1, count}];
 Grid[Prepend[Table[{count, N[finite[count], 8],
    N[Zeta[exponent] - finite[count], 8]}, {count, primeCounts}],
   {"Prime count", "Partial product", "Gap to Zeta"}], Frame -> All]
]

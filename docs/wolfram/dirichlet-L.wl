(* Riemann Proof Atlas: dirichlet-L *)

Module[{chi4, s = 2, nMax = 100, pMax = 100, dirSum, eulerProd, ps},
 chi4[n_] := Mod[n, 4] /. {1 -> 1, 3 -> -1, _ -> 0};
 dirSum = Sum[chi4[n]/n^s, {n, 1, nMax}];
 ps = Select[Range[2, pMax], PrimeQ];
 eulerProd = Product[1/(1 - chi4[p]/p^s), {p, ps}];
 {N[dirSum, 8], N[eulerProd, 8], N[Catalan, 8]}
]

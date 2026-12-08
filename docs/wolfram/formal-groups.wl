(* Riemann Proof Atlas: formal-groups *)

Module[{p = 3, nMax = 9, tNorm = 1/3, vLog, vExp, termNorm},
 If[!PrimeQ[p] || tNorm <= 0, "Require prime p and positive tNorm.",
  vLog = Table[IntegerExponent[n, p], {n, 1, nMax}];
  vExp = Table[IntegerExponent[n!, p], {n, 1, nMax}];
  termNorm = Table[N[tNorm^n p^IntegerExponent[n!, p], 6], {n, 1, nMax}];
  {vLog, vExp, termNorm, N[p^(-1/(p - 1)), 6]}
 ]
]

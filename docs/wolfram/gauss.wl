(* Riemann Proof Atlas: gauss *)

Module[{frequency = 1, q = 4, chi, terms},
 chi[n_] := If[EvenQ[n], 0, If[Mod[n, q] == 1, 1, -1]];
 terms = Table[FullSimplify[chi[n] Exp[2 Pi I frequency n/q]], {n, 0, q - 1}];
 {terms, Total[terms], Abs[Total[terms]]}
]

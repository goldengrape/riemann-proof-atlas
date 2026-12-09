(* Riemann Proof Atlas: zero-counting *)

Module[{result},
 result = NIntegrate[Log[Abs[Exp[I t] - 1/2]], {t, 0, 2 Pi}]/(2 Pi);
 result
]

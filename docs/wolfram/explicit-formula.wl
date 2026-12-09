(* Riemann Proof Atlas: explicit-formula *)

Module[{result},
 result = Total[MangoldtLambda /@ Range[10]] // FullSimplify;
 result
]

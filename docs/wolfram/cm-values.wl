(* Riemann Proof Atlas: cm-values *)

Module[{result},
 result = Expand[q D[q D[1 + 2 q + 2 q^4 + 2 q^9, q], q]];
 result
]

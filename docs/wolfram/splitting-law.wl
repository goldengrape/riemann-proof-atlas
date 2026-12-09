(* Riemann Proof Atlas: splitting-law *)

Module[{result},
 result = Table[{p, Factor[x^2 + 1, Modulus -> p]}, {p, {2, 3, 5}}];
 result
]

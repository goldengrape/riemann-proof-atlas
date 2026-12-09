(* Riemann Proof Atlas: uniform-convergence *)

Module[{result},
 result = Table[{n, Sum[2^-k, {k, n + 1, Infinity}]}, {n, 1, 5}];
 result
]

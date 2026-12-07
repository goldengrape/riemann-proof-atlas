(* Riemann Proof Atlas: C *)

Module[{u = {{2, 1}, {0, 3}}, d},
 d = Det[u];
 {
  d,
  Det[Transpose[u].u],
  IntegerExponent[d, 2],
  Abs[d] 2^(-IntegerExponent[d, 2])
 }
]

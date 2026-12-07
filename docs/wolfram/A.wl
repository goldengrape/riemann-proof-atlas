(* Riemann Proof Atlas: A *)

Module[{a = 2^13, m = 5, factor = 4},
 {
  a/factor^m,
  IntegerExponent[a, 2],
  IntegerExponent[a/factor^m, 2],
  m IntegerExponent[factor, 2]
 }
]

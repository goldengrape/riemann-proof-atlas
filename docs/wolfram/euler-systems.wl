(* Riemann Proof Atlas: euler-systems *)

Module[{a = 72, p2 = 2, p3 = 3, u2 = 9, u3 = 8},
 {
  a == p2^3 u2, a == p3^2 u3,
  {Mod[u2, p2], Mod[u3, p3]},
  {IntegerExponent[a, p2], IntegerExponent[a, p3]}
 }
]

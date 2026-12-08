(* Riemann Proof Atlas: mobius-weights *)

Module[{n = 12, ds, weights},
 ds = Divisors[n];
 weights = MoebiusMu /@ ds;
 {Transpose[{ds, weights}], Total[weights]}
]

(* Riemann Proof Atlas: landau *)

Module[{edge = 1/2, offsets = {1/2, 1/4, 1/8, 1/16}, h, y, integral},
 integral = Integrate[y^(-1 - h), {y, 1, Infinity}, Assumptions -> h > 0];
 {FullSimplify[h integral, Assumptions -> h > 0], ({edge + #, integral /. h -> #} & /@ offsets)}
]

(* Riemann Proof Atlas: period *)

Module[{r},
 Table[Integrate[2 r^(2 k + 1) Exp[-r^2], {r, 0, Infinity}], {k, 0, 4}]
]

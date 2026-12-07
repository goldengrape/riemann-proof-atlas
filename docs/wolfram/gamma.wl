(* Riemann Proof Atlas: gamma *)

Module[{power = 3, scales = {1, 2}, u, scale},
 Table[{scale,
   Integrate[Exp[-scale u] u^(power - 1), {u, 0, Infinity}],
   Gamma[power]/scale^power}, {scale, scales}]
]

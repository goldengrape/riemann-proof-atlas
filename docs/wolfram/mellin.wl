(* Riemann Proof Atlas: mellin *)

Module[{n = 4, powers = {2, 3}, s, y},
 Table[{s,
   Integrate[(1/n - 1/y) y^-s, {y, n, Infinity}],
   n^-s/(s (s - 1))}, {s, powers}]
]

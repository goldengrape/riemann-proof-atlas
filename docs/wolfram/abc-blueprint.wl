(* Riemann Proof Atlas: abc-blueprint *)

Module[{n = 9, d = 10, err = 2, delta = 1, m = 3, hs = {10, 1000, 10^12}},
 Table[
  {h, ((n - d) h + (3 d + n) err + 2 delta)/(n m), ((3 d + n) err + 2 delta)/(n m)},
  {h, hs}
 ]
]

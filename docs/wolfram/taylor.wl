(* Riemann Proof Atlas: taylor *)

Module[{sample = 1, x, orders = {1, 3, 5}},
 Grid[Prepend[Table[With[{value = (Normal[Series[Exp[x], {x, 0, degree}]] /. x -> sample)},
    {degree, value, N[Abs[Exp[sample] - value]]}], {degree, orders}],
   {"Degree", "Exact approximation", "Absolute error"}], Frame -> All]
]

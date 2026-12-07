(* Riemann Proof Atlas: balance *)

Module[{budget = 100, candidates, lowest},
 candidates = Table[{m, m + budget/m}, {m, 1, 30}];
 lowest = Min[candidates[[All, 2]]];
 <|"Best integer rows {m, cost}" -> Select[candidates, Last[#] == lowest &],
   "Best real {m, cost}" -> {Sqrt[budget], 2 Sqrt[budget]}|>
]

(* Riemann Proof Atlas: balance *)

Module[{budget = 100, candidates, lowest, maxM},
 If[!NumericQ[budget] || budget <= 0, "Requires budget > 0.",
  maxM = Max[30, Ceiling[2 Sqrt[budget]]];
  candidates = Table[{m, m + budget/m}, {m, 1, maxM}];
  lowest = Min[candidates[[All, 2]]];
  <|"Best integer rows {m, cost}" -> Select[candidates, Last[#] == lowest &],
    "Best real {m, cost}" -> {Sqrt[budget], 2 Sqrt[budget]}|>
 ]
]

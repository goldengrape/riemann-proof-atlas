(* Riemann Proof Atlas: theta *)

Module[{scale = 4, cutoff = 12, theta},
 theta[t_] := Total[Table[Exp[-Pi t n^2], {n, -cutoff, cutoff}]];
 <|"Theta(t)" -> N[theta[scale], 12],
   "Theta(1/t)" -> N[theta[1/scale], 12],
   "Theta(1/t) divided by sqrt(t)" -> N[theta[1/scale]/Sqrt[scale], 12],
   "Multiplier sqrt(t)" -> Sqrt[scale]|>
]

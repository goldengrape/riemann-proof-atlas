(* Riemann Proof Atlas: calculus *)

Module[{upper = 3, weight, direct, endpoint, pieces},
 weight[t_] := 1/t;
 direct = Total[Table[weight[k], {k, 1, upper}]];
 endpoint = upper weight[upper];
 pieces = Table[k (weight[k] - weight[k + 1]), {k, 1, upper - 1}];
 <|"Direct" -> direct, "Endpoint" -> endpoint,
   "Integral contributions" -> pieces, "By parts" -> endpoint + Total[pieces]|>
]

(* Riemann Proof Atlas: perron *)

Module[{c = 1/2, tMax = 40, ys = {1/2, 1, 2, 4}, kernel},
 kernel[y_] := If[y <= 0, 0,
  (1/(2 Pi)) NIntegrate[y^(c + I t)/((c + I t) (c + I t + 1)), {t, -tMax, tMax}, MaxRecursion -> 12]
 ];
 Table[{y, Chop[kernel[y]], Max[0, 1 - 1/y] // N}, {y, ys}]
]

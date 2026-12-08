(* Riemann Proof Atlas: dirichlet-series *)

Module[{eta},
 eta[s_, nMax_] := Sum[(-1)^(n - 1) n^(-s), {n, 1, nMax}];
 If[!NumericQ[eta[1, 10]], "Unexpected input.",
  {{
    1, N[eta[1, 50], 8], N[eta[1, 500], 8], N[Log[2], 8]},
   {2, N[eta[2, 50], 8], N[eta[2, 500], 8], N[Pi^2/12, 8]
  }}
 ]
]

(* Riemann Proof Atlas: twist-averaging *)

Module[{ns = {1, 3, 5, 7, 9, 11}, vals, sums, pairs},
 vals = Table[JacobiSymbol[-v, n], {v, 1, 6}, {n, ns}];
 sums = Total /@ vals;
 pairs = Transpose[vals].vals;
 {sums, Total[sums^2], Total[Flatten[pairs]]}
]

(* Riemann Proof Atlas: prime-rem *)

Module[{cutoff = 30, modulus = 3, disc = -4, rows, n, pp},
 rows = Reap[
    Do[
     If[Mod[n, modulus] == 1 && n < cutoff,
      pp = FactorInteger[n];
      If[Length[pp] == 1 && KroneckerSymbol[disc, n] != 1,
       Sow[{n, pp[[1, 1]], 1 - KroneckerSymbol[disc, n], 1/n - 1/cutoff}]]
      ], {n, 2, cutoff}]][[2]];
 rows = If[rows == {}, {}, First[rows]];
 {rows, Total[(#[[3]] #[[4]] Log[#[[2]]] &) /@ rows]}
]

(* Riemann Proof Atlas: p-adic *)

Module[{p = 5, vp, absP, lift},
 If[!PrimeQ[p] || Mod[p, 4] != 1, "Choose a prime p == 1 (mod 4).",
  vp[n_Integer] := If[n == 0, Infinity, IntegerExponent[n, p]];
  absP[n_Integer] := If[n == 0, 0, p^(-vp[n])];
  lift = FoldList[
   Mod[#1 - (#1^2 + 1) PowerMod[2 #1, -1, p^#2], p^#2] &,
   Mod[2, p], {2, 3, 4}];
  {{
    {50, vp[50], N[absP[50], 6]},
    {75, vp[75], N[absP[75], 6]},
    {125, vp[125], N[absP[125], 6]}
   },
   MapIndexed[{p^#2[[1]], #1, Divisible[#1^2 + 1, p^#2[[1]]]} &, lift]
  }
 ]
]

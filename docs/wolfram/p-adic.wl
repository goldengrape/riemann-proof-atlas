(* Riemann Proof Atlas: p-adic *)

Module[{p = 5, vp, absP, lift},
 vp[n_Integer] := If[n == 0, Infinity, IntegerExponent[n, p]];
 absP[n_Integer] := p^(-vp[n]);
 lift = NestList[Mod[# - (#^2 + 1) PowerMod[2 #, -1, p^4], p^4] &, 2, 3];
 If[!PrimeQ[p], "Choose a prime p.",
  {{
    {50, vp[50], N[absP[50], 6]},
    {75, vp[75], N[absP[75], 6]},
    {125, vp[125], N[absP[125], 6]}
   },
   MapIndexed[{5^#2[[1]], #1, Divisible[#1^2 + 1, 5^#2[[1]]]} &, lift]
  }
 ]
]

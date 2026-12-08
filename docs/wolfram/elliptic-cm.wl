(* Riemann Proof Atlas: elliptic-cm *)

Module[{ps = {3, 5, 7, 11, 13, 17, 19}, ptsCount, ap},
 ptsCount[p_] := 1 + Total[Table[
  Count[Range[0, p - 1], y_ /; Mod[y^2 - (x^3 - x), p] == 0], {x, 0, p - 1}]];
 ap[p_] := p + 1 - ptsCount[p];
 If[AnyTrue[ps, # <= 2 || !PrimeQ[#] &], "Use odd primes > 2.",
  Table[{p, Mod[p, 4], ptsCount[p], ap[p]}, {p, ps}]
 ]
]

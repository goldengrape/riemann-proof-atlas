(* Riemann Proof Atlas: product *)

Module[{a=12/5, q, num, den, factors, local},
 If[!MatchQ[a, _Integer | _Rational] || a == 0, "Use a nonzero exact rational number.",
 q = Abs[a];
 num = Select[FactorInteger[Numerator[q]], First[#] > 1 &];
 den = Select[FactorInteger[Denominator[q]], First[#] > 1 &];
 factors = SortBy[Join[num, ({#[[1]], -#[[2]]} & /@ den)], First];
 local = (#[[1]]^(-#[[2]]) & /@ factors);
 {factors, local, q (Times @@ local)}
 ]
]
